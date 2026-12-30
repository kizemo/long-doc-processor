#!/usr/bin/env python3
"""lexical_fidelity_audit.py — v5.8 层 3：自造词 / 词法保真审计。

解决 unknown unknowns（如「毛利衫」不在任何错词表里）：
1. 候选触发（确定性）
   - novel_lowfreq      成品中低频（出现 ≤3）的 2–5 字中文组合，不在 lexicon_lock / 白名单；
   - not_in_source      在 raw + AI 笔记 + 术语表中 0 命中；
   - pinyin_near_source 与 raw/术语某词同音/近音（pypinyin 模糊音，拼接串编辑距离 ≤1）
                        或与锁表正词编辑距离 ≤1；
   - llm_introduced     与上一阶段（--prev）相比是后段新增词。
2. LLM 判定（可选，--llm 或外部注入 llm_fn）：输出 {"from","to","confidence","evidence","reason"}。
3. 处置
   - ≥2 源证据 → 自动替换（正文+标题）；
   - high+1 源 → 必须修；high+0 源 → 必须修（禁止保留无源自造词）；
   - 其余 → 待确认；
   - keep 豁免（项目 asr_corrections.yaml keep:true 或 --keep 列表）→ 已豁免。
4. 输出
   - report（markdown 表格：候选 | 类型 | 出现数 | 建议正词 | 证据等级 | 处置）
   - candidates json；可选 --out 写回修正后文本。

用法：
  python scripts/lexical_fidelity_audit.py --cleaned clean.md --raw raw.md \
      --note ai_note/frame_text.txt --terms terms.txt --lock lexicon_lock.json \
      --prev prep.md --report lexical_report.md --candidates-out lexical_candidates.json
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from asr_context_audit import (_replace_in_line, pinyin_match, pinyin_syllables,  # noqa: E402
                                   _lev1, evidence_sources, new_digits,
                                   all_occurrences_bounded)
except Exception:  # pragma: no cover
    _replace_in_line = None
    pinyin_match = None
    pinyin_syllables = None
    _lev1 = None
    evidence_sources = None
    new_digits = None
    all_occurrences_bounded = None

CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
STOP_CHARS = set(
    "的了是在和与有也就都很不这那个一上中下里说会要能对把被给让到为或而但等我你他她它们吗呢吧啊着过之其与及以于将已所"
)
FENCE_RE = re.compile(r"(?ms)^```.*?^```")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")


def _strip_fences(text: str) -> str:
    return FENCE_RE.sub("", text or "")


def _is_allowed(word: str, allowed: set[str]) -> bool:
    if word in allowed:
        return True
    return any(word in a for a in allowed if len(a) > len(word))


def _edit1(a: str, b: str) -> bool:
    if abs(len(a) - len(b)) > 1:
        return False
    if a == b:
        return True
    if len(a) == len(b):
        return sum(1 for x, y in zip(a, b) if x != y) == 1
    if len(a) > len(b):
        a, b = b, a
    i = j = 0
    skipped = False
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            i += 1
            j += 1
        elif skipped:
            return False
        else:
            skipped = True
            j += 1
    return True


def _load_lock(path: str | Path | None) -> dict:
    p = Path(path) if path else None
    if not p or not p.exists():
        return {"protected_terms": {}, "wrong_terms": {}, "paraphrase_ok": []}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {"protected_terms": {}, "wrong_terms": {}, "paraphrase_ok": []}


def _source_words(source_text: str, cap: int = 2000) -> list[str]:
    """从原文抽取 2–5 字词（用于近音/近形比对）。只取重复出现或长度≥3 的串。"""
    cnt: Counter[str] = Counter()
    for m in CJK_RUN_RE.finditer(source_text or ""):
        run = m.group(0)
        for L in range(2, 6):
            for i in range(len(run) - L + 1):
                g = run[i:i + L]
                if any(ch in STOP_CHARS for ch in g):
                    continue
                cnt[g] += 1
    items = [(g, c) for g, c in cnt.items() if c >= 2]
    items.sort(key=lambda x: (-x[1] * len(x[0]), -len(x[0]), x[0]))
    return [g for g, _ in items[:cap]]


def mine_lexical_candidates(text: str, lock: dict, source_text: str = "",
                            note_text: str = "", terms: list[str] | None = None,
                            prev_text: str = "", max_candidates: int = 600,
                            max_freq: int = 3) -> list[dict]:
    """挖掘自造词候选（确定性）。"""
    body = _strip_fences(text)
    protected = set((lock.get("protected_terms") or {}).keys())
    allowed = set(protected) | set(lock.get("paraphrase_ok") or []) | set(terms or [])
    allowed |= set((lock.get("wrong_terms") or {}).values())
    source_all = (source_text or "") + "\n" + (note_text or "") + "\n" + "\n".join(terms or [])
    src_words = _source_words(source_all)

    # 受保护词/常用词的全部子串（含自身）：命中即跳过，避免「品结构」类碎片
    allowed_fragments: set[str] = set()
    for a in allowed:
        if not a or len(a) < 2:
            continue
        for L in range(2, len(a) + 1):
            for i in range(len(a) - L + 1):
                allowed_fragments.add(a[i:i + L])

    # 来源（raw + AI 笔记 + 术语表）出现过的全部 2–5 字串：命中即不算「词表外新词」
    source_grams: set[str] = set()
    for m in CJK_RUN_RE.finditer(source_all):
        run = m.group(0)
        for L in range(2, 6):
            for i in range(len(run) - L + 1):
                source_grams.add(run[i:i + L])

    cnt: Counter[str] = Counter()
    left_chars: dict[str, set[str]] = {}
    right_chars: dict[str, set[str]] = {}
    for m in CJK_RUN_RE.finditer(body):
        run = m.group(0)
        for L in range(3, 6):
            for i in range(len(run) - L + 1):
                g = run[i:i + L]
                if any(ch in STOP_CHARS for ch in g):
                    continue
                cnt[g] += 1
                left_chars.setdefault(g, set()).add(run[i - 1] if i > 0 else "^")
                right_chars.setdefault(g, set()).add(run[i + L] if i + L < len(run) else "$")

    # 候选：出现 2..max_freq 的 3–5 字词，不在白名单/来源，且左右邻字分散（排除碎片）
    raw_cands: list[str] = []
    for g, c in cnt.items():
        if c < 2 or c > max_freq:
            continue
        if g in allowed_fragments:
            continue
        if g in source_grams:
            continue
        lc, rc = left_chars.get(g, set()), right_chars.get(g, set())
        if len(lc) < 2 and "^" not in lc:
            continue
        if len(rc) < 2 and "$" not in rc:
            continue
        raw_cands.append(g)

    # 来源词拼音索引：{音节数: {拼接串: [词,...]}}（每词只算一次拼音）
    src_py_index: dict[int, dict[str, list[str]]] = {}
    if pinyin_syllables is not None and _lev1 is not None:
        near_pool = list(dict.fromkeys(
            src_words[:800] + [a for a in allowed if len(a) >= 2][:300]
        ))
        for w in near_pool:
            if len(w) < 2:
                continue
            syl = pinyin_syllables(w)
            if not syl:
                continue
            src_py_index.setdefault(len(syl), {}).setdefault("".join(syl), []).append(w)

    out: list[dict] = []
    for g in raw_cands:
        triggers = ["novel_lowfreq", "not_in_source"]
        # pinyin_near_source
        near_sugg: list[str] = []
        if src_py_index and len(g) >= 2:
            syl_g = pinyin_syllables(g)
            if syl_g:
                key_g = "".join(syl_g)
                for key_w, words in src_py_index.get(len(syl_g), {}).items():
                    if abs(len(key_g) - len(key_w)) > 1:
                        continue
                    if not _lev1(key_g, key_w):
                        continue
                    for w in words:
                        if w != g and len(w) == len(g) and w not in near_sugg:
                            near_sugg.append(w)
                            if len(near_sugg) >= 3:
                                break
                    if len(near_sugg) >= 3:
                        break
        if near_sugg and all_occurrences_bounded is not None and not all_occurrences_bounded(text, g):
            near_sugg = []
        if near_sugg:
            triggers.append("pinyin_near_source")
        if prev_text and g not in prev_text and g in text:
            triggers.append("llm_introduced")
        # 过滤：至少带一个「可疑」信号（近音/后段新增），避免普通低频词海
        if len(triggers) <= 2 and len(g) < 3:
            continue
        if "pinyin_near_source" not in triggers and "llm_introduced" not in triggers:
            # 无近音且无上一阶段对照：只保留长词低频（3-5 字）且出现 ≥2
            if len(g) < 3 or cnt[g] < 2:
                continue
        out.append({
            "from": g,
            "count": cnt[g],
            "triggers": triggers,
            "suggestions": near_sugg,
            "lines": [],
        })

    # 补齐行号
    lines = body.splitlines()
    for c in out:
        w = c["from"]
        c["lines"] = [i + 1 for i, ln in enumerate(lines) if w in ln][:10]
    # 排序：后段新增 + 近音优先，次数多优先，长词优先
    def rank(c: dict) -> tuple:
        t = c["triggers"]
        priority = 0 if "pinyin_near_source" in t else (1 if "llm_introduced" in t else 2)
        return (priority, -c["count"], -len(c["from"]), c["from"])

    out.sort(key=rank)
    if max_candidates > 0:
        out = out[:max_candidates]
    return out


JUDGE_PROMPT = """你是中文电商课程文稿的词法保真审查员。下面候选词是成品里新出现、但在原始转写/AI笔记/术语表里找不到的低频中文词。
请判断它是不是后段润色/重组阶段造出的「不存在/写错」的词，并给出正确写法。
【候选】{word}
【出现次数】{count}
【触发】{triggers}
【建议候选】{suggestions}
【语境】
{contexts}
【规则】
1. 只有原文证据明确支持另一个词时才给 to；不得凭空编造。
2. confidence: high/medium/low；to 不得含数字。
3. 只输出 JSON：{{"from":"{word}","to":"<正词或null>","confidence":"high|medium|low","evidence":"语境原句","reason":"..."}}
"""


def _contexts_for(text: str, word: str, radius: int = 120) -> list[str]:
    out: list[str] = []
    for m in re.finditer(re.escape(word), text):
        out.append(text[max(0, m.start() - radius): m.end() + radius])
        if len(out) >= 5:
            break
    return out


def judge_candidates(cands: list[dict], text: str, llm_fn=None) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if llm_fn is None:
        return out
    for c in cands:
        prompt = JUDGE_PROMPT.format(
            word=c["from"], count=c["count"],
            triggers="、".join(c["triggers"]),
            suggestions="、".join(c.get("suggestions", [])) or "（无）",
            contexts="\n---\n".join(_contexts_for(text, c["from"])) or "（无）",
        )
        try:
            raw = llm_fn(prompt, [], model=None)
            t = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(raw).strip())
            data = json.loads(t[t.find("{"): t.rfind("}") + 1])
            conf = str(data.get("confidence", "")).lower()
            if conf not in ("high", "medium", "low"):
                conf = "low"
            to = data.get("to")
            if to is not None:
                to = str(to).strip()
                if to.lower() in ("", "null", "none", "无") or (new_digits and new_digits(to)):
                    to = None
            out[c["from"]] = {
                "from": c["from"], "to": to, "confidence": conf,
                "evidence": str(data.get("evidence") or "").strip(),
                "reason": str(data.get("reason") or "").strip(),
            }
        except Exception as exc:
            out[c["from"]] = {
                "from": c["from"], "to": None, "confidence": "low",
                "evidence": "", "reason": f"LLM 解析失败: {str(exc)[:80]}",
            }
    return out


def audit_lexical(text: str, lock: dict, source_text: str = "",
                  note_text: str = "", terms: list[str] | None = None,
                  prev_text: str = "", llm_fn=None, keep: set[str] | None = None,
                  lock_path: str | Path | None = None,
                  max_candidates: int = 600) -> dict:
    if not lock and lock_path:
        lock = _load_lock(lock_path)
    cands = mine_lexical_candidates(text, lock, source_text, note_text, terms or [], prev_text,
                                    max_candidates=max_candidates)
    judgments = judge_candidates(cands, text, llm_fn)
    terms_list = list(terms or [])
    keep_set = set(keep or [])
    items: list[dict] = []
    cur = text
    for c in cands:
        frm = c["from"]
        j = judgments.get(frm) or {"from": frm, "to": None, "confidence": "low",
                                   "evidence": "", "reason": ""}
        to = j.get("to")
        conf = j.get("confidence", "low")
        triggers = c["triggers"]
        sugg = c.get("suggestions") or []
        sources = evidence_sources(
            {"from": frm, "suggestions": sugg, "contexts": _contexts_for(text, frm),
             "rule_to": ""},
            j, terms_list, note_text, doc_text=source_text,
        ) if evidence_sources else []
        item = {
            "from": frm, "to": to or "", "confidence": conf,
            "evidence": j.get("evidence", ""), "reason": j.get("reason", ""),
            "count": c["count"], "lines": c.get("lines", []),
            "triggers": triggers, "suggestions": sugg,
            "sources": sources, "status": "", "note": "",
            "applied_count": 0,
        }
        if frm in keep_set:
            item["status"], item["note"] = "已豁免", "项目 keep 豁免"
            items.append(item)
            continue
        if not to:
            if conf == "high":
                item["status"] = "必须修"
                item["note"] = "LLM 高置信判定为错词但未给出建议正词，需人工改写"
            elif judgments:
                item["status"] = "正常"
                item["note"] = "LLM 判定非自造词/低置信，放行"
            elif "pinyin_near_source" in triggers or "llm_introduced" in triggers:
                item["status"] = "待确认"
                item["note"] = "未提供 LLM 判定（确定性可疑信号，待确认）"
            else:
                item["status"] = "候选"
                item["note"] = "仅确定性低频/词表外触发，未送 LLM 判定"
            items.append(item)
            continue
        if conf == "high" and len(sources) >= 2:
            new_text, n = _apply_replace(cur, frm, to)
            if n > 0:
                cur = new_text
                item["status"] = "已改"
                item["applied_count"] = n
            else:
                item["status"] = "必须修"
                item["note"] = "未找到可替换位置"
        elif conf == "high":
            item["status"] = "必须修"
            item["note"] = f"高置信但仅 {len(sources)} 源证据，需人工确认/改写"
        else:
            item["status"] = "待确认"
        items.append(item)
    summary = {
        "candidates": len(cands),
        "fixed": sum(1 for i in items if i["status"] == "已改"),
        "must_fix": sum(1 for i in items if i["status"] == "必须修"),
        "pending": sum(1 for i in items if i["status"] == "待确认"),
        "exempt": sum(1 for i in items if i["status"] == "已豁免"),
        "normal": sum(1 for i in items if i["status"] == "正常"),
        "observed": sum(1 for i in items if i["status"] == "候选"),
    }
    return {"text": cur, "candidates": cands, "items": items, "summary": summary}


def _apply_replace(text: str, frm: str, to: str) -> tuple[str, int]:
    if _replace_in_line is not None:
        out = []
        n = 0
        in_fence = False
        for line in text.splitlines(keepends=True):
            st = line.lstrip()
            if st.startswith("```") or st.startswith("~~~"):
                in_fence = not in_fence
                out.append(line)
                continue
            if in_fence:
                out.append(line)
                continue
            nl, k = _replace_in_line(line, frm, to, "")
            n += k
            out.append(nl)
        return "".join(out), n
    n = text.count(frm)
    return text.replace(frm, to), n


def _md_escape(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def render_report(result: dict, date_str: str) -> str:
    s = result["summary"]
    lines = [
        "# 词法保真审计报告（lexical_fidelity_audit）",
        "",
        f"- 生成时间：{date_str}",
        f"- 候选：{s['candidates']} / 已改：{s['fixed']} / 必须修：{s['must_fix']} / 待确认：{s['pending']} / 已豁免：{s['exempt']}",
        "",
        "| 候选 | 类型 | 出现数 | 建议正词 | 证据等级 | 处置 |",
        "|---|---|---|---|---|---|",
    ]
    for i in result["items"]:
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            _md_escape(i["from"]),
            _md_escape("+".join(i["triggers"])),
            i["count"],
            _md_escape(i["to"] or "-"),
            i["confidence"] or "deterministic",
            _md_escape(i["status"]),
        ))
    if not result["items"]:
        lines.append("| - | - | 0 | - | - | 无 |")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="v5.8 层 3：自造词/词法保真审计")
    ap.add_argument("--cleaned", type=Path, required=True)
    ap.add_argument("--raw", type=Path, default=None)
    ap.add_argument("--note", type=Path, default=None)
    ap.add_argument("--terms", type=Path, default=None)
    ap.add_argument("--lock", type=Path, default=None)
    ap.add_argument("--prev", type=Path, default=None)
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--candidates-out", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--keep", action="append", default=[])
    ap.add_argument("--max-candidates", type=int, default=600)
    args = ap.parse_args(argv)
    if not args.cleaned.exists():
        print(f"ERROR: 文件不存在: {args.cleaned}", file=sys.stderr)
        return 2
    text = args.cleaned.read_text(encoding="utf-8")
    raw_text = args.raw.read_text(encoding="utf-8") if args.raw and args.raw.exists() else ""
    note_text = args.note.read_text(encoding="utf-8") if args.note and args.note.exists() else ""
    prev_text = args.prev.read_text(encoding="utf-8") if args.prev and args.prev.exists() else ""
    terms: list[str] = []
    if args.terms and args.terms.exists():
        terms = [ln.strip() for ln in args.terms.read_text(encoding="utf-8").splitlines()
                 if ln.strip() and not ln.strip().startswith("#")]
    lock = _load_lock(args.lock)
    res = audit_lexical(text, lock, raw_text, note_text, terms, prev_text,
                        llm_fn=None, keep=set(args.keep),
                        max_candidates=args.max_candidates)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(res["text"], encoding="utf-8")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(render_report(res, time.strftime("%Y-%m-%d %H:%M:%S")),
                               encoding="utf-8", newline="\n")
    if args.candidates_out:
        args.candidates_out.parent.mkdir(parents=True, exist_ok=True)
        args.candidates_out.write_text(json.dumps(res["candidates"], ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    s = res["summary"]
    print(f"[lexical-audit] 候选 {s['candidates']} / 已改 {s['fixed']} / 必须修 {s['must_fix']} "
          f"/ 待确认 {s['pending']} / 豁免 {s['exempt']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
