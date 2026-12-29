#!/usr/bin/env python3
"""asr_context_audit.py — S1：语境级 ASR 误听审查（候选挖掘 → LLM 判定 → 双证据门槛）。

三段式：
1. 候选挖掘（确定性，脚本）
   - known_rule       命中已知错词表（内置 + 项目级 asr_corrections.yaml）
   - near_term        与术语表 / AI 笔记高频词编辑距离 ≤1 的近形候选
   - low_freq_numeric 低频（≤3 次）且出现在含数字/结论词的句子里的未知词
   - cooccur_anomaly  同一 H2 内与已确认术语共享 ≥2 字的异常词（打标）
2. 语境判定（LLM，逐候选）
   - 只依据语境窗口 + 术语表 + AI 笔记摘录；输出
     {"from","to","confidence":"high|medium|low","evidence","reason"}
   - 失败重试 3 次；仍失败 → confidence=low、to=null，进待回听
3. 应用门槛（脚本）
   - confidence=high 且 满足 ≥2 源硬证据（已知规则 / 术语表命中 / AI 笔记逐字出现 /
     同音近邻+语境自洽 / 正文同音词对齐，同音判定用 pypinyin 模糊音归一）→ 自动替换
   - 替换覆盖正文与标题行（不碰代码块，不动 # 数量/编号）；数值 token 集合变化 → 回退该条
   - 高置信但仅 1 源证据 → 待确认；高置信 0 源 → 待确认（缺硬证据）；
     高置信但被数值守恒/词边界/标题保护拦下 → 必须修；低/中置信 → 待回听
   - 标题行参与替换；替换后由构建侧 verify_html 复验锚点
   - keep: true 的项目级词条 = 人工放行出口（直接豁免，带审计可见性）
   - 正文不改原文件，输出 `*_fixed.md`

用法：
    python scripts/asr_context_audit.py --src in.md --dst out_fixed.md \
        --report tmp/asr_fix_report.md --todo tmp/asr_todo_listen.md \
        --candidates-out tmp/asr_candidates.json --note tmp/ai_note/frame_text.txt \
        --terms-file tmp/terms.txt --project-corrections tmp/asr_corrections.yaml \
        --limit 20 --workers 4

    # v5.16 · P1-2 只读单源候选模式（不调 LLM、不写 dst、不改正文）：
    python scripts/asr_context_audit.py --src in.md --candidates \
        --report tmp/asr_single_source.md --lexicon-lock tmp/lexicon_lock.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _llm_vision import call_vision  # noqa: E402

try:
    from refine_stage import DEFAULT_TERMS  # type: ignore
except Exception:  # pragma: no cover
    DEFAULT_TERMS = []

NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
STOP_CHARS = set(
    "的了是在和与有也就都很不这那个一上中下里说会要能对把被给让到为或而但等我你他她它们吗呢吧啊着过之其与及以于将已所"
)
CONCL_WORDS = [
    "转化", "增长", "下滑", "归因", "占比", "结论", "指标", "投产", "成交",
    "退款", "成本", "利润", "客单", "流量", "点击率", "ROI", "GMV", "覆盖",
    "需求", "价格", "人群", "动作", "策略", "诊断",
]


def num_tokens(text: str) -> set[str]:
    return {m.group(0).replace(",", "") for m in NUM_RE.finditer(text)}


# ---------------------------------------------------------------------------
# 输入加载
# ---------------------------------------------------------------------------

def load_corrections(paths: list[str | Path]) -> list[dict]:
    import yaml
    merged: dict[str, dict] = {}
    builtin = SKILL_ROOT / "references" / "asr_corrections.yaml"
    all_paths = [builtin] + [Path(p) for p in paths]
    for p in all_paths:
        if not p or not Path(p).exists():
            continue
        try:
            data = yaml.safe_load(Path(p).read_text(encoding="utf-8")) or {}
        except Exception:
            continue
        for r in data.get("rules", []) if isinstance(data, dict) else []:
            if isinstance(r, dict) and r.get("from"):
                merged[str(r["from"])] = {
                    "from": str(r["from"]),
                    "to": str(r.get("to", "") or ""),
                    "context": str(r.get("context", "") or ""),
                    "keep": bool(r.get("keep")),
                    "reason": str(r.get("reason", "") or ""),
                }
    return list(merged.values())


def load_terms(terms_files: list[str | Path] | None = None) -> list[str]:
    terms: list[str] = list(DEFAULT_TERMS)
    for tf in terms_files or []:
        p = Path(tf)
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            terms.append(s)
    return list(dict.fromkeys(t for t in terms if t))


def extract_note_terms(note_text: str, cap: int = 400) -> list[str]:
    """从 AI 笔记里提取重复出现的中文词（2–6 字），作为近形候选的词典。"""
    if not note_text:
        return []
    counter: Counter[str] = Counter()
    for m in CJK_RUN_RE.finditer(note_text):
        run = m.group(0)
        for L in range(2, 7):
            for i in range(len(run) - L + 1):
                g = run[i:i + L]
                if any(ch in STOP_CHARS for ch in g):
                    continue
                counter[g] += 1
    # 碎片过滤：若某个 n-gram 的全部出现都包含在更长的 n-gram 里
    # （counter[扩展] == counter[自己]，例如「市场份」来自「市场份额」），丢弃该碎片。
    fragments: set[str] = set()
    for h, ch in counter.items():
        if len(h) < 3:
            continue
        for sub in (h[:-1], h[1:]):
            if len(sub) >= 2 and counter.get(sub, 0) <= ch:
                fragments.add(sub)
    # 只留重复出现 ≥2 的完整词；长词优先
    items = [(g, c) for g, c in counter.items()
             if c >= 2 and g not in fragments]
    items.sort(key=lambda x: (-x[1] * len(x[0]), -len(x[0]), x[0]))
    return [g for g, _ in items[:cap]]


# ---------------------------------------------------------------------------
# 候选挖掘（确定性）
# ---------------------------------------------------------------------------

def _new_cand(surface: str) -> dict:
    return {
        "from": surface,
        "count": 0,
        "lines": [],
        "contexts": [],
        "triggers": [],
        "suggestions": [],
        "rule_to": "",
        "rule_context": "",
    }


def _add_trigger(cand: dict, t: str) -> None:
    if t not in cand["triggers"]:
        cand["triggers"].append(t)


def _add_suggestion(cand: dict, s: str) -> None:
    if s and s != cand["from"] and s not in cand["suggestions"]:
        cand["suggestions"].append(s)


def _line_no(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


def _context(text: str, idx: int, word: str, radius: int = 200) -> str:
    return text[max(0, idx - radius): min(len(text), idx + len(word) + radius)]


def _touch(cand: dict, text: str, idx: int) -> None:
    cand["count"] += 1
    ln = _line_no(text, idx)
    if ln not in cand["lines"]:
        cand["lines"].append(ln)
    if len(cand["contexts"]) < 5:
        cand["contexts"].append(_context(text, idx, cand["from"]))


def _context_match(ctx: str, win: str) -> bool:
    """context 与 _post_terms_fix 同约定：pipe 分隔的任一关键词命中即算匹配。"""
    opts = [c.strip() for c in (ctx or "").split("|") if c.strip()]
    return (not opts) or any(o in win for o in opts)


def _fuzzy_syllable(syl: str) -> str:
    """拼音模糊音归一：zh/z ch/c sh/s n/l in/ing en/eng ang/an。"""
    s = (syl or "").strip().lower()
    if not s:
        return s
    for a, b in (("zh", "z"), ("ch", "c"), ("sh", "s")):
        if s.startswith(a):
            s = b + s[len(a):]
            break
    if s.startswith("n"):
        s = "l" + s[1:]
    for a, b in (("ing", "in"), ("eng", "en"), ("ang", "an")):
        if s.endswith(a):
            s = s[:-len(a)] + b
            break
    return s


def pinyin_syllables(s: str) -> list[str] | None:
    """无声调 + 模糊音归一的拼音音节串；pypinyin 不可用时返回 None。"""
    try:
        from pypinyin import lazy_pinyin  # type: ignore
    except Exception:
        return None
    try:
        return [_fuzzy_syllable(x) for x in lazy_pinyin(s)]
    except Exception:
        return None


def _lev1(x: str, y: str) -> bool:
    """拼接拼音串的编辑距离 ≤1（覆盖 w/l、zh/z、n/l、in/ing 等近音）。"""
    if x == y:
        return True
    lx, ly = len(x), len(y)
    if abs(lx - ly) > 1:
        return False
    if lx == ly:
        return sum(1 for i in range(lx) if x[i] != y[i]) == 1
    if lx > ly:
        x, y, lx, ly = y, x, ly, lx
    i = j = 0
    skipped = False
    while i < lx and j < ly:
        if x[i] == y[j]:
            i += 1
            j += 1
        elif skipped:
            return False
        else:
            skipped = True
            j += 1
    return True


def pinyin_match(a: str, b: str) -> bool:
    """同音/模糊近音判定（拼音拼接串编辑距离 ≤1）；缺 pypinyin 时退化为字面相等。"""
    if not a or not b:
        return False
    pa, pb = pinyin_syllables(a), pinyin_syllables(b)
    if pa is None or pb is None:
        return a == b
    if len(pa) != len(pb) or not pa:
        return False
    return _lev1("".join(pa), "".join(pb))


def mine_known_rule(text: str, rules: list[dict]) -> dict[str, dict]:
    found: dict[str, dict] = {}
    for r in rules:
        frm, to, ctx = r["from"], r.get("to", ""), r.get("context", "")
        if not frm:
            continue
        # 自映射规则（from == to，如 phonetic 兜底条）不构成错词候选
        if to and to == frm:
            continue
        # keep: true = 人工/项目放行出口，不再作为错词候选
        if r.get("keep"):
            continue
        for m in re.finditer(re.escape(frm), text):
            if ctx:
                win = text[max(0, m.start() - 50): m.end() + 50]
                if not _context_match(ctx, win):
                    continue
            cand = found.setdefault(frm, _new_cand(frm))
            _touch(cand, text, m.start())
            _add_trigger(cand, "known_rule")
            if to:
                _add_suggestion(cand, to)
                cand["rule_to"] = to
                cand["rule_context"] = ctx
    return found


def _deletion_variants(w: str) -> set[str]:
    out = {w}
    for i in range(len(w)):
        out.add(w[:i] + w[i + 1:])
    return out


def mine_near_terms(text: str, lexicon: list[str],
                    max_freq: int = 8) -> dict[str, dict]:
    """与词典词编辑距离 ≤1 的近形候选。"""
    found: dict[str, dict] = {}
    term_set: set[str] = set()
    term_substrings: set[str] = set()
    del_index: dict[str, set[str]] = {}       # 术语删一字 -> 术语（候选少一字）
    pos_index: dict[tuple[int, str], set[str]] = {}  # (位置, 删该字后的串) -> 术语（同长替换）
    length_set: set[int] = set()
    for t in lexicon:
        if len(t) < 3 or any(ch in STOP_CHARS for ch in t):
            continue
        term_set.add(t)
        length_set.add(len(t))
        for a in range(len(t)):
            for b in range(a + 2, len(t) + 1):
                term_substrings.add(t[a:b])
        for i in range(len(t)):
            v = t[:i] + t[i + 1:]
            del_index.setdefault(v, set()).add(t)
            pos_index.setdefault((i, v), set()).add(t)
    if not term_set:
        return {}
    lens = sorted(length_set | {n - 1 for n in length_set} | {n + 1 for n in length_set})
    lens = [n for n in lens if n >= 3]
    text_len = len(text)

    for L in lens:
        for p in range(0, text_len - L + 1):
            w = text[p:p + L]
            if not CJK_RUN_RE.fullmatch(w):
                continue
            if any(ch in STOP_CHARS for ch in w):
                continue
            if w in term_set or w in term_substrings:
                continue
            sugg: set[str] = set()
            # 候选 = 术语删一字（长度 L-1）
            if w in del_index:
                sugg |= del_index[w]
            # 候选与术语同长、仅一字之差（同位置替换）
            if L in length_set:
                for i in range(L):
                    v = w[:i] + w[i + 1:]
                    if (i, v) in pos_index:
                        sugg |= pos_index[(i, v)]
            # 候选 = 术语多一字（长度 L+1）
            for i in range(L):
                v = w[:i] + w[i + 1:]
                if v in term_set:
                    sugg.add(v)
            if not sugg:
                continue
            if w not in found:
                # 控制噪声：候选本身的全文出现次数必须 ≤ max_freq
                cnt = text.count(w)
                if cnt > max_freq:
                    continue
                cand = _new_cand(w)
                _add_trigger(cand, "near_term")
                for s in sorted(sugg):
                    _add_suggestion(cand, s)
                m = re.search(re.escape(w), text)
                if m:
                    _touch(cand, text, m.start())
                found[w] = cand
                if cand["count"] < cnt:
                    cand["count"] = cnt
            else:
                cand = found[w]
                for s in sorted(sugg):
                    _add_suggestion(cand, s)
    # 补齐行号/语境（每个候选最多 5 个窗口）
    for cand in found.values():
        w = cand["from"]
        cand["lines"] = []
        cand["contexts"] = []
        cand["count"] = 0
        for m in re.finditer(re.escape(w), text):
            _touch(cand, text, m.start())
            if len(cand["lines"]) >= 10 and len(cand["contexts"]) >= 5:
                break
        cand["count"] = text.count(w)
    return found


def mine_low_freq_numeric(text: str, known: set[str],
                          max_freq: int = 3) -> dict[str, dict]:
    """低频（≤3 次）且出现在含数字/结论词句子里的未知中文 n-gram。"""
    sentences = [s for s in re.split(r"[。！？!?\n]+", text) if s.strip()]
    hot = [s for s in sentences
           if NUM_RE.search(s) or any(w in s for w in CONCL_WORDS)]
    counter: Counter[str] = Counter()
    for s in hot:
        for m in CJK_RUN_RE.finditer(s):
            run = m.group(0)
            for L in (3, 4):
                for i in range(len(run) - L + 1):
                    g = run[i:i + L]
                    if any(ch in STOP_CHARS for ch in g):
                        continue
                    if g in known:
                        continue
                    counter[g] += 1
    found: dict[str, dict] = {}
    for g, c in counter.most_common():
        if c < 2:
            continue
        total = text.count(g)
        if total > max_freq:
            continue
        cand = _new_cand(g)
        _add_trigger(cand, "low_freq_numeric")
        m = re.search(re.escape(g), text)
        if m:
            _touch(cand, text, m.start())
        cand["count"] = total
        found[g] = cand
    return found


def tag_cooccur_anomaly(text: str, candidates: dict[str, dict],
                        terms: list[str]) -> None:
    """同一 H2 内与已确认术语共享 ≥2 字的候选，打 cooccur_anomaly 标。"""
    sections = re.split(r"(?m)^##\s+", text)
    lex = [t for t in terms if len(t) >= 3]
    for sec in sections:
        if not sec.strip():
            continue
        present = [t for t in lex if t in sec]
        if not present:
            continue
        for cand in candidates.values():
            w = cand["from"]
            if w not in sec:
                continue
            for t in present:
                if w == t:
                    continue
                if len(set(w) & set(t)) >= 2:
                    _add_trigger(cand, "cooccur_anomaly")
                    _add_suggestion(cand, t)
                    break


def mark_keep_candidates(text: str, rules: list[dict], cands: dict[str, dict]) -> None:
    """项目 keep 词条 = 人工放行出口：命中候选标记 keep 直接豁免。

    此前 keep 仅在 mine_known_rule 里被跳过，候选若同时被 near_term/numeric
    触发仍会进入待确认 todo 并让 G20b 永久失败（2026-12-28 老草实测修复）。
    """
    for r in rules:
        if not r.get("keep"):
            continue
        frm = r.get("from", "")
        if not frm or frm not in cands:
            continue
        ctx = r.get("context", "")
        if ctx:
            hit = False
            for m in re.finditer(re.escape(frm), text):
                win = text[max(0, m.start() - 50): m.end() + 50]
                if _context_match(ctx, win):
                    hit = True
                    break
            if not hit:
                continue
        cands[frm]["keep"] = True
        cands[frm]["keep_reason"] = r.get("reason") or "项目词条保留"


def mine_candidates(text: str, rules: list[dict], terms: list[str],
                    note_text: str = "", max_candidates: int = 200) -> list[dict]:
    known_rule = mine_known_rule(text, rules)
    note_terms = extract_note_terms(note_text)
    lexicon = list(dict.fromkeys(list(terms) + note_terms))
    near = mine_near_terms(text, lexicon)
    low = mine_low_freq_numeric(text, set(lexicon))
    merged: dict[str, dict] = {}
    for group in (known_rule, near, low):
        for w, c in group.items():
            if w in merged:
                dst = merged[w]
                for trig in c["triggers"]:
                    _add_trigger(dst, trig)
                for s in c["suggestions"]:
                    _add_suggestion(dst, s)
                dst["count"] = max(dst["count"], c["count"])
                for ln in c["lines"]:
                    if ln not in dst["lines"]:
                        dst["lines"].append(ln)
                for cx in c["contexts"]:
                    if len(dst["contexts"]) < 5 and cx not in dst["contexts"]:
                        dst["contexts"].append(cx)
                if c.get("rule_to") and not dst.get("rule_to"):
                    dst["rule_to"] = c["rule_to"]
                    dst["rule_context"] = c.get("rule_context", "")
            else:
                merged[w] = c
    tag_cooccur_anomaly(text, merged, terms)

    mark_keep_candidates(text, rules, merged)

    def rank(c: dict) -> tuple:
        if "known_rule" in c["triggers"]:
            tier = 0
        elif "near_term" in c["triggers"]:
            tier = 1
        elif "cooccur_anomaly" in c["triggers"]:
            tier = 2
        else:
            tier = 3
        return (tier, -c["count"], c["from"])

    cands = sorted(merged.values(), key=rank)
    if max_candidates > 0:
        cands = cands[:max_candidates]
    for c in cands:
        c["lines"] = sorted(c["lines"])[:10]
    return cands


# ---------------------------------------------------------------------------
# LLM 判定
# ---------------------------------------------------------------------------

JUDGE_PROMPT = """你是中文电商课程的 ASR 误听审查员。下面给出一个候选词在文稿中的所有可疑出现位置。
请只依据给定语境判断：这个词是不是语音识别（ASR）听错/听写的错误写法。

【候选词】{from}
【出现次数】{count}
【触发规则】{triggers}
【候选近形/建议词】{suggestions}
【行号】{lines}
【语境窗口】
{contexts}

【术语表（节选）】
{terms}

【AI 笔记摘录（节选，供交叉核对，可能与转写用词不同）】
{note}

【判断规则】
1. 只有语境明确支持「应为另一个词」时才给 to；不得凭空猜测、不得凭想象补全未出现的术语。
2. confidence 只能是 high / medium / low：
   - high：语境本身已能确定是误听（搭配、语义、数字/指标名称均可佐证）；
   - medium：语境倾向于是误听，但仍存疑；
   - low：证据不足或无法判断（此时 to 必须为 null）。
3. 若原词在语境中是正确的普通词，to 设为 null，confidence 设为 high，reason 说明原因。
4. 若候选只是从更长词语中截出的片段（例如「场份额」来自「市场份额」），不是独立词本身：to 设为 null，confidence 设为 high，reason 注明「片段，非独立词」。
5. evidence 必须逐字引用上面语境窗口中的一句原话（不得改写）。
6. 只输出一个 JSON 对象，不要输出其它文字、不要代码块围栏：
{{"from": "{from}", "to": "<正确词或 null>", "confidence": "high|medium|low", "evidence": "<语境原句>", "reason": "<简短理由>"}}
"""


def build_prompt(cand: dict, terms: list[str], note_text: str = "") -> str:
    term_txt = "、".join(terms[:160])
    note_excerpt = note_text[:3000] if note_text else "（未提供）"
    contexts = "\n---\n".join(cand.get("contexts", [])[:5]) or "（无）"
    return JUDGE_PROMPT.format(
        **{"from": cand["from"]},
        count=cand.get("count", 0),
        triggers="、".join(cand.get("triggers", [])),
        suggestions="、".join(cand.get("suggestions", [])) or "（无）",
        lines="、".join(str(x) for x in cand.get("lines", [])[:10]) or "（无）",
        contexts=contexts,
        terms=term_txt or "（无）",
        note=note_excerpt,
    )


def parse_judgment(raw: str) -> dict:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("LLM 返回为空")
    t = raw.strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t).strip()
    if not t.startswith("{"):
        start, end = t.find("{"), t.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("响应里没有 JSON 对象")
        t = t[start:end + 1]
    try:
        data = json.loads(t)
    except Exception as e:
        raise ValueError(f"JSON 解析失败: {e}") from e
    if not isinstance(data, dict):
        raise ValueError("JSON 顶层不是对象")
    conf = str(data.get("confidence", "")).strip().lower()
    if conf not in ("high", "medium", "low"):
        conf = "low"
    frm = str(data.get("from") or "").strip()
    to = data.get("to")
    if to is not None:
        to = str(to).strip()
        if to.lower() in ("", "null", "none", "无", "正常"):
            to = None
    return {
        "from": frm,
        "to": to,
        "confidence": conf,
        "evidence": str(data.get("evidence") or "").strip(),
        "reason": str(data.get("reason") or "").strip(),
    }


def judge_candidate(cand: dict, terms: list[str], note_text: str,
                    llm_fn=None, model: str | None = None) -> tuple[dict, str]:
    fn = llm_fn or call_vision
    prompt = build_prompt(cand, terms, note_text)
    last_err = ""
    for _ in range(3):
        try:
            out = fn(prompt, [], model=model)
            j = parse_judgment(out)
            if not j["from"]:
                j["from"] = cand["from"]
            return j, ""
        except Exception as e:
            last_err = str(e)[:200]
            time.sleep(0.2)
    return {
        "from": cand["from"], "to": None, "confidence": "low",
        "evidence": "", "reason": f"LLM 调用/解析失败: {last_err}",
    }, last_err


# ---------------------------------------------------------------------------
# 证据门槛 & 应用
# ---------------------------------------------------------------------------

def evidence_sources(cand: dict, judg: dict, terms: list[str],
                     note_text: str = "", doc_text: str = "") -> list[str]:
    """列出该判定命中的硬证据源（≥2 源才自动替换）。"""
    to = judg.get("to")
    if not to:
        return []
    if new_digits(to):
        return []
    frm = cand.get("from", "")
    sources: list[str] = []
    if cand.get("rule_to") and to == cand["rule_to"]:
        sources.append("已知错词规则")
    if to in terms:
        sources.append("术语表命中")
    if note_text and to in note_text:
        sources.append("AI 笔记逐字出现")
    contexts = cand.get("contexts", []) or []
    ev = (judg.get("evidence") or "").strip().strip("“”\"'「」")
    near = to in cand.get("suggestions", []) or pinyin_match(frm, to)
    ctx_ok = bool(ev and any(ev in ctx for ctx in contexts))
    if not ctx_ok:
        ctx_ok = any(to in ctx for ctx in contexts)
    if near and ctx_ok:
        sources.append("同音近邻+语境自洽")
    if doc_text and to in doc_text and to != frm and pinyin_match(frm, to):
        sources.append("同音词正文对齐")
    return sources


def has_hard_evidence(cand: dict, judg: dict, terms: list[str],
                      note_text: str = "") -> tuple[bool, str]:
    """兼容旧调用：只要命中 ≥1 源即 True，返回用「；」连接的源名。"""
    src = evidence_sources(cand, judg, terms, note_text)
    return (bool(src), "；".join(src))


def new_digits(s: str) -> bool:
    """修正词不得引入数字（数值守恒的前置闸门）。"""
    return bool(re.search(r"\d", s or ""))


def _is_boundary_char(ch: str) -> bool:
    """词边界字符：仅非汉字（标点/数字/英文/空白/行界）。

    不能用 STOP_CHARS 或结构虚词（有/或/了…）：「推广没有」「转化出了问题」
    「消费率或购买率」里的候选都会因此被误判为完整词而改坏正文。
    实词中段（如「双法论至少」）的纠正应由内置/项目词条（known_rule）承担。
    """
    if not ch:
        return True
    if "\u4e00" <= ch <= "\u9fff":
        return False
    # 紧贴数字/百分号/小数点的候选多为「15元成交」「98元成交」式数额片段，
    # 不算独立词边界（2026-12-28 老草实测：元成交→净成交 改坏两处正文）
    if ch.isdigit() or ch in "%％.．":
        return False
    return True


def all_occurrences_bounded(text: str, frm: str) -> bool:
    """全文每次出现 frm 都两侧为词边界（仅排除代码块；标题行同样校验）。

    用于非规则命中的候选：避免把「推广负责」里的片段「推广负」、
    普通词「覆盖率」、标题里「羽绒服案例」的片段「羽绒服案」当作错词。
    """
    in_fence = False
    for line in text.splitlines():
        st = line.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in re.finditer(re.escape(frm), line):
            left = line[m.start() - 1] if m.start() > 0 else ""
            right = line[m.end()] if m.end() < len(line) else ""
            if not (_is_boundary_char(left) and _is_boundary_char(right)):
                return False
    return True


def _replace_in_line(line: str, frm: str, to: str, context: str) -> tuple[str, int]:
    if frm not in line:
        return line, 0
    if context:
        res: list[str] = []
        pos = 0
        n = 0
        for m in re.finditer(re.escape(frm), line):
            win = line[max(0, m.start() - 50): m.end() + 50]
            if _context_match(context, win):
                res.append(line[pos:m.start()])
                res.append(to)
                pos = m.end()
                n += 1
        if n:
            res.append(line[pos:])
            line = "".join(res)
        return line, n
    return line.replace(frm, to), line.count(frm)


def replace_in_body(text: str, frm: str, to: str, context: str = "") -> tuple[str, int, int]:
    """替换正文与标题行（跳过代码块，不动 # 数量/编号）。

    返回 (new_text, 替换总数, 其中位于标题行的替换数)。标题替换后锚点由
    构建侧 verify_html / add_fig_index 复验。
    """
    out: list[str] = []
    in_fence = False
    replaced = 0
    heading_hits = 0
    for line in text.splitlines(keepends=True):
        st = line.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        is_heading = st.startswith("#")
        new_line, n = _replace_in_line(line, frm, to, context)
        if is_heading:
            heading_hits += n
        replaced += n
        out.append(new_line)
    return "".join(out), replaced, heading_hits


def classify_and_apply(text: str, cands: list[dict], judgments: dict[str, dict],
                       terms: list[str], note_text: str) -> tuple[str, list[dict]]:
    items: list[dict] = []
    cur_text = text
    for cand in cands:
        frm = cand["from"]
        j = judgments.get(frm) or {
            "from": frm, "to": None, "confidence": "low",
            "evidence": "", "reason": "未判定",
        }
        to = j.get("to")
        conf = j.get("confidence", "low")
        item = {
            "from": frm,
            "to": to or "",
            "confidence": conf,
            "evidence": j.get("evidence", ""),
            "reason": j.get("reason", ""),
            "count": cand.get("count", 0),
            "lines": cand.get("lines", []),
            "triggers": cand.get("triggers", []),
            "suggestions": cand.get("suggestions", []),
            "line_text": _line_excerpt(text, cand.get("lines", [])),
            "category": "",
            "status": "",
            "applied_count": 0,
            "hard_evidence": "",
            "note": "",
        }
        if not to or to == frm:
            if conf == "high":
                item["category"], item["status"] = "normal", "判定正常"
            else:
                item["category"], item["status"] = "todo_listen", "待回听"
            items.append(item)
            continue

        if cand.get("keep"):
            item["category"], item["status"] = "normal", "豁免保留"
            item["note"] = f"项目 keep 豁免：{cand.get('keep_reason', '')}".strip()
            items.append(item)
            continue

        # 正文切片/普通词（非完整词边界）不属于人工裁决对象：降级为「待回听」。
        # 2026-12-28 老草实测：近音候选在无空格中文里会产出大量跨词片段
        # （成成交 / 点击成 / 产表现……），一律升「待确认」会让 G20b 永久 FAIL，
        # 且每补一批 keep 规则又从长尾冒出新片段 —— 片段应只留在回听清单里。
        if "known_rule" not in cand.get("triggers", []) and not all_occurrences_bounded(cur_text, frm):
            item["category"], item["status"] = "todo_listen", "待回听"
            item["note"] = "候选在正文中未处于完整词边界（疑似正文切片/普通词），不进入人工裁决队列"
            items.append(item)
            continue

        sources = evidence_sources(cand, j, terms, note_text, doc_text=cur_text)
        item["hard_evidence"] = "；".join(sources)
        item["evidence_sources"] = sources
        if conf != "high":
            item["category"], item["status"] = "todo_listen", "待回听"
            items.append(item)
            continue
        if not sources:
            item["category"], item["status"] = "todo_listen", "待确认"
            item["note"] = "高置信但缺少硬证据，未自动改（待确认）"
            items.append(item)
            continue

        if len(sources) < 2:
            item["category"], item["status"] = "todo_listen", "待确认"
            item["note"] = f"高置信但仅 1 源证据（{sources[0]}），未自动改，待确认"
            items.append(item)
            continue

        # 修正词必须可在正文/术语表/AI 笔记中找到依据，防止模型臆造新词
        if not ((to and to in cur_text) or to in terms or (note_text and to in note_text)):
            item["category"], item["status"] = "todo_listen", "待确认"
            item["note"] = f"修正词「{to}」未在正文/术语表出现（疑似臆造），未自动改"
            items.append(item)
            continue

        # 自动修正候选：数值守恒；标题行一并替换
        new_text, replaced, heading_hits = replace_in_body(
            cur_text, frm, to, context=cand.get("rule_context", ""))
        if replaced == 0:
            item["category"], item["status"] = "todo_listen", "必须修"
            item["note"] = "命中位置均在代码块，未自动改"
            items.append(item)
            continue
        if num_tokens(new_text) != num_tokens(cur_text):
            item["category"], item["status"] = "todo_listen", "必须修"
            item["note"] = "数值 token 集合变化，已回退该条，需人工核对"
            items.append(item)
            continue
        cur_text = new_text
        item["category"], item["status"] = "fixed", "已改"
        item["applied_count"] = replaced
        if heading_hits:
            item["note"] = f"含 {heading_hits} 处标题行替换（锚点需构建侧复验）"
        items.append(item)
    return cur_text, items


def _line_excerpt(text: str, lines: list[int]) -> str:
    if not lines:
        return ""
    arr = text.splitlines()
    idx = lines[0] - 1
    if 0 <= idx < len(arr):
        return arr[idx].strip()[:120]
    return ""


# ---------------------------------------------------------------------------
# 报告
# ---------------------------------------------------------------------------

def summarize(items: list[dict], candidate_total: int) -> dict:
    return {
        "candidates": candidate_total,
        "judged": len(items),
        "fixed": sum(1 for i in items if i["category"] == "fixed"),
        "todo": sum(1 for i in items if i["category"] == "todo_listen"),
        "normal": sum(1 for i in items if i["category"] == "normal"),
        "must_fix": sum(1 for i in items if i["status"] == "必须修"),
    }


def _md_escape(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def render_reports(result: dict, date_str: str) -> tuple[str, str]:
    s = result["summary"]
    items = result["items"]
    rep: list[str] = [
        "# ASR 语境级误听审查报告",
        "",
        f"- 生成时间：{date_str}",
        f"- 候选总数：{s['candidates']}（本轮判定 {s['judged']}）",
        f"- 已改：{s['fixed']} 条",
        f"- 待回听：{s['todo']} 条（其中必须修 {s.get('must_fix', 0)} 条）",
        f"- 判定正常：{s['normal']} 条",
        "",
    ]
    sections = [
        ("已改", "fixed"),
        ("待回听", "todo_listen"),
        ("判定正常", "normal"),
    ]
    for title, cat in sections:
        rep.append(f"## {title}")
        rep.append("")
        rows = [i for i in items if i["category"] == cat]
        if not rows:
            rep.append("- 无")
            rep.append("")
            continue
        rep.append("| 原文词 | 修正为 | 状态 | 出现次数 | 行号 | 证据 | 置信度 | 说明 |")
        rep.append("|---|---|---|---|---|---|---|---|")
        for i in rows:
            rep.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
                _md_escape(i["from"]), _md_escape(i["to"] or "-"),
                _md_escape(i["status"]), i["count"],
                ",".join(str(x) for x in i["lines"]),
                _md_escape((i["evidence"] or i["reason"])[:80]),
                i["confidence"], _md_escape(i.get("note", "")),
            ))
        rep.append("")

    todo: list[str] = [
        "# ASR 待回听清单",
        "",
        f"- 生成时间：{date_str}",
        "- 说明：正文保持原样；状态「必须修」= 高置信且 ≥2 源证据，但因数值守恒/词边界/代码块未自动改；「待确认」= 高置信但仅 1 源或 0 源证据，需人工裁决；「待回听」= 低/中置信。",
        "",
        "| 状态 | 原文词 | 建议词 | 出现次数 | 行号 | 原句 | 证据 | 置信度 | 说明 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    todo_rows = [i for i in items if i["category"] == "todo_listen"]
    if not todo_rows:
        todo.append("| 待回听 | - | - | 0 | - | - | - | - | 无 |")
    for i in todo_rows:
        todo.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            _md_escape(i["status"]), _md_escape(i["from"]),
            _md_escape(i["to"] or "-"), i["count"],
            ",".join(str(x) for x in i["lines"]),
            _md_escape(i.get("line_text", "")[:80]),
            _md_escape((i["evidence"] or "")[:60]),
            i["confidence"], _md_escape((i["reason"] or i.get("note", ""))[:80]),
        ))
    todo.append("")
    return "\n".join(rep), "\n".join(todo)


def update_project_corrections(path: Path, items: list[dict]) -> int:
    """把已改条目回写项目级 asr_corrections.yaml，返回新增条数。"""
    import yaml
    path = Path(path)
    data = {"rules": []}
    if path.exists():
        try:
            loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            if isinstance(loaded, dict) and isinstance(loaded.get("rules"), list):
                data = loaded
        except Exception:
            pass
    rules = data.setdefault("rules", [])
    have = {str(r.get("from")) for r in rules if isinstance(r, dict)}
    added = 0
    for i in items:
        if i["category"] != "fixed" or not i.get("to") or i["from"] in have:
            continue
        rules.append({"from": i["from"], "to": i["to"], "context": ""})
        have.add(i["from"])
        added += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                    encoding="utf-8")
    return added


# ---------------------------------------------------------------------------
# 编排
# ---------------------------------------------------------------------------

def audit_document(md_text: str, *, rules: list[dict] | None = None,
                   terms: list[str] | None = None, note_text: str = "",
                   llm_fn=None, model: str | None = None, limit: int = 0,
                   workers: int = 4, max_candidates: int = 200) -> dict:
    rules = rules if rules is not None else load_corrections([])
    terms = terms if terms is not None else load_terms([])
    cands = mine_candidates(md_text, rules, terms, note_text, max_candidates)
    selected = cands[:limit] if limit and limit > 0 else cands
    judgments: dict[str, dict] = {}
    errors: dict[str, str] = {}
    if selected:
        with ThreadPoolExecutor(max_workers=max(1, min(workers, 8))) as ex:
            futs = {ex.submit(judge_candidate, c, terms, note_text, llm_fn, model): c
                    for c in selected}
            for fu in as_completed(futs):
                c = futs[fu]
                j, err = fu.result()
                judgments[c["from"]] = j
                if err:
                    errors[c["from"]] = err
    new_text, items = classify_and_apply(md_text, selected, judgments, terms, note_text)
    result = {
        "text": new_text,
        "summary": summarize(items, len(cands)),
        "items": items,
        "candidates": cands,
        "judgment_errors": errors,
    }
    return result


def single_source_suspects(text: str, *, rules: list[dict] | None = None,
                           terms: list[str] | None = None, note_text: str = "",
                           lock: dict | None = None,
                           max_candidates: int = 200) -> list[dict]:
    """P1-2 只读单源候选（suspected）表。

    不改变「≥2 源一致才自动替换」的保守逻辑；只把证据源 <2 的候选列出来供人工过目。
    证据源：known_rule / lexicon（lock 命中）/ pinyin_near（近邻候选同音）/ note（AI 笔记逐字）。
    置信度为确定性启发式：known_rule → high；near_term/cooccur_anomaly → medium；其它 → low。
    """
    rules = rules if rules is not None else load_corrections([])
    terms = terms if terms is not None else load_terms([])
    cands = mine_candidates(text, rules, terms, note_text, max_candidates)
    lock = lock or {}
    wrong = lock.get("wrong_terms") or {}
    protected = lock.get("protected_terms") or {}
    para = {str(p) for p in (lock.get("paraphrase_ok") or [])}

    def _covered(w: str) -> str:
        if not lock:
            return "未提供 lexicon_lock"
        if w in wrong:
            return "是（wrong_terms）"
        if w in protected:
            return "是（protected_terms）"
        if w in para:
            return "是（paraphrase_ok）"
        return "否"

    rows: list[dict] = []
    for c in cands:
        w = c["from"]
        triggers = c.get("triggers", [])
        suggestions = c.get("suggestions", [])
        sources: list[str] = []
        if "known_rule" in triggers:
            sources.append("known_rule")
        if w in wrong or w in protected or w in para:
            sources.append("lexicon")
        if any(pinyin_match(w, s) for s in suggestions):
            sources.append("pinyin_near")
        if note_text and w in note_text:
            sources.append("note")
        if len(sources) >= 2:
            continue
        if "known_rule" in triggers:
            conf = "high"
        elif "near_term" in triggers or "cooccur_anomaly" in triggers:
            conf = "medium"
        else:
            conf = "low"
        rows.append({
            "word": w,
            "lines": c.get("lines", [])[:8],
            "count": c.get("count", 0),
            "suggestions": suggestions[:6],
            "triggers": triggers,
            "confidence": conf,
            "sources": sources,
            "lexicon_covered": _covered(w),
            "rule_to": c.get("rule_to", ""),
            "contexts": c.get("contexts", [])[:2],
        })
    order = {"high": 0, "medium": 1, "low": 2}
    rows.sort(key=lambda r: (order[r["confidence"]], -r["count"], r["word"]))
    return rows


def render_single_source_report(rows: list[dict], src_name: str, date_str: str) -> str:
    rep = [
        "# ASR 单源疑似（suspected）候选表",
        "",
        f"- 生成时间：{date_str}",
        f"- 输入：`{src_name}`",
        f"- 单源候选：**{len(rows)}** 条（证据源 <2；只读输出，不自动替换）",
        "- 说明：不改变「≥2 源一致才自动替换」的保守逻辑；以下是确定性候选与启发式置信度，供人工一次性过目。",
        "",
        "| # | 词 | 所在行 | 次数 | 近邻候选 | 触发 | 置信度 | 是否被 lexicon 覆盖 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    if not rows:
        rep.append("| - | 无 | - | - | - | - | - | - |")
    for i, r in enumerate(rows, 1):
        sug = "、".join(str(s) for s in r["suggestions"]) or "-"
        trig = "、".join(str(t) for t in r["triggers"]) or "-"
        lines = ",".join(str(x) for x in r["lines"]) or "-"
        rep.append(
            f"| {i} | {_md_escape(r['word'])} | {lines} | {r['count']} | "
            f"{_md_escape(sug)} | {_md_escape(trig)} | {r['confidence']} | "
            f"{_md_escape(r['lexicon_covered'])} |"
        )
    rep.append("")
    return "\n".join(rep)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="S1 语境级 ASR 误听审查")
    ap.add_argument("--src", required=True, type=Path)
    ap.add_argument("--dst", type=Path, default=None)
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--todo", type=Path, default=None)
    ap.add_argument("--candidates-out", type=Path, default=None)
    ap.add_argument("--candidates", action="store_true",
                    help="P1-2 只读单源候选模式（不调 LLM、不写 dst）")
    ap.add_argument("--lexicon-lock", type=Path, default=None,
                    help="--candidates 模式：lexicon_lock.json（标注是否被 lexicon 覆盖）")
    ap.add_argument("--note", type=Path, default=None)
    ap.add_argument("--terms-file", action="append", default=[])
    ap.add_argument("--corrections", action="append", default=[])
    ap.add_argument("--project-corrections", type=Path, default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-candidates", type=int, default=200)
    args = ap.parse_args(argv)

    if not args.src.exists():
        print(f"ERROR: 源文件不存在: {args.src}", file=sys.stderr)
        return 2
    md_text = args.src.read_text(encoding="utf-8")
    note_text = args.note.read_text(encoding="utf-8") if args.note and args.note.exists() else ""
    rules = load_corrections(args.corrections)
    terms = load_terms(args.terms_file)

    if args.candidates:
        lock: dict = {}
        if args.lexicon_lock and args.lexicon_lock.exists():
            try:
                lock = json.loads(args.lexicon_lock.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                print(f"ERROR: lexicon_lock 解析失败: {exc}", file=sys.stderr)
                return 2
        rows = single_source_suspects(
            md_text, rules=rules, terms=terms, note_text=note_text, lock=lock,
            max_candidates=args.max_candidates,
        )
        date_str = time.strftime("%Y-%m-%d %H:%M:%S")
        report_md = render_single_source_report(rows, args.src.name, date_str)
        print(report_md)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(report_md, encoding="utf-8", newline="\n")
        if args.candidates_out:
            args.candidates_out.parent.mkdir(parents=True, exist_ok=True)
            args.candidates_out.write_text(
                json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[asr-audit] 单源候选 {len(rows)} 条（只读）", flush=True)
        return 0

    if args.dst is None:
        print("ERROR: 非 --candidates 模式必须提供 --dst", file=sys.stderr)
        return 2
    t0 = time.time()
    print(f"[asr-audit] 源 {len(md_text)} 字符 / 规则 {len(rules)} / 术语 {len(terms)}",
          flush=True)
    result = audit_document(
        md_text, rules=rules, terms=terms, note_text=note_text,
        model=args.model, limit=args.limit, workers=args.workers,
        max_candidates=args.max_candidates,
    )
    args.dst.parent.mkdir(parents=True, exist_ok=True)
    args.dst.write_text(result["text"], encoding="utf-8")
    if args.candidates_out:
        args.candidates_out.parent.mkdir(parents=True, exist_ok=True)
        args.candidates_out.write_text(
            json.dumps(result["candidates"], ensure_ascii=False, indent=2),
            encoding="utf-8")
    date_str = time.strftime("%Y-%m-%d %H:%M:%S")
    report_md, todo_md = render_reports(result, date_str)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report_md, encoding="utf-8")
    if args.todo:
        args.todo.parent.mkdir(parents=True, exist_ok=True)
        args.todo.write_text(todo_md, encoding="utf-8")
    if args.project_corrections:
        added = update_project_corrections(args.project_corrections, result["items"])
        print(f"[asr-audit] 回写项目错词表 {added} 条 → {args.project_corrections}",
              flush=True)
    s = result["summary"]
    print("[asr-audit] 候选 %d / 已改 %d / 待回听 %d（必须修 %d）/ 正常 %d / %.1fs" % (
        s["candidates"], s["fixed"], s["todo"], s.get("must_fix", 0),
        s["normal"], time.time() - t0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
