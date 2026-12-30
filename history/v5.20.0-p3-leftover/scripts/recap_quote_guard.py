#!/usr/bin/env python3
"""recap_quote_guard.py — v5.4（P1-4）：recap 引文质量守卫。

两用：
  1) 生成侧：`--pick-from <cleaned.md>` 从原长文筛出「好引文」候选
     （错词 / 破碎句 / 口癖碎片一律丢弃），供写 recap 骨架 md 时挑 `> [!quote]`；
  2) 校验侧：`--recap <recap.md|recap.html>` 逐 module 检查引述块，任一问题退出码 1；
     等价检查已并入 `scripts/check_recap.py` 的 **R13**（与 R12 同开关 `--input-md`）。

默认错词库：
  - `references/asr_corrections.yaml`（from != to、无 context、from 长度 ≥3）
  - `scripts/safe_replacements_2.json`（from != to、无 context、from 长度 ≥3）
`--terms <file.json|yaml|txt>` 可追加项目词表（显式提供 ⇒ 不受长度 / context 过滤）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from html import unescape
from pathlib import Path

_HERE = Path(__file__).resolve().parent
DEFAULT_ASR_CORRECTIONS = _HERE.parent / "references" / "asr_corrections.yaml"
DEFAULT_SAFE_REPLACEMENTS = _HERE / "safe_replacements_2.json"

MIN_QUOTE_CHARS = 8
MAX_QUOTE_CHARS = 90

_FROM_RE = re.compile(
    r"""\b(?:from|wrong|bad|pattern)\s*:\s*(?:"([^"]*)"|'([^']*)'|([^,}\n]+))"""
)
_TO_RE = re.compile(
    r"""\b(?:to|right|correct|replace|replacement)\s*:\s*(?:"([^"]*)"|'([^']*)'|([^,}\n]+))"""
)
_CTX_RE = re.compile(r"""\b(?:context|when|scope)\s*:""")

FILLER_START_RE = re.compile(r"^(?:嗯|啊|呃|哎|哦|唔|额|那个|这个|然后|就是)[，,、。.\s]")
FILLER_REPEAT_RE = re.compile(r"(?:对对对|这个这个|就是就是|然后然后|那个那个|嗯嗯|啊啊)")
DANGLING_PUNCT = ("，", ",", "、", "；", ";", "：", ":", "—", "…", "-", "（", "(", "【", "「", "“")
DANGLING_TAIL_WORDS = (
    "然后", "因为", "所以", "但是", "不过", "而且", "或者", "就是", "如果", "虽然",
    "既然", "一旦", "为了", "以及", "并且", "比如", "比如说", "那么", "同时", "另外", "的",
)
CLOSING_TRIM = "\"'”’」』）)]】》 \t"

_RECAP_MODULE_HEAD_RE = re.compile(r"^###\s+(.+?)\s*$", re.M)
_RECAP_CALLOUT_MARK_RE = re.compile(r"^\[!(quote|note|insight)\]\s*(.*)$", re.I)
_RECAP_MD_MARK_RE = re.compile(r"\*\*|\*|`")
_BLOCKQUOTE_Q_RE = re.compile(
    r'<blockquote\b[^>]*class="[^"]*\bq\b[^"]*"[^>]*>(.*?)</blockquote>', re.S | re.I
)
_TAG_RE = re.compile(r"<[^>]+>")


def _first_group(m: re.Match | None) -> str:
    if not m:
        return ""
    for g in m.groups():
        if g is not None:
            return g.strip()
    return ""


def parse_inline_yaml_rules(text: str) -> list[dict]:
    """解析 `references/asr_corrections.yaml` 的规则行。

    同时支持两种写法：
    * 内联行：`- {from: "...", to: "..."}`
    * 块式 YAML：`- from: ...` 下一行缩进 `  to: ...` / `  context: ...`
      （项目级 yaml 被 `yaml.dump` 写回后即为此形态）
    """
    rules: list[dict] = []
    lines = text.splitlines()
    for idx, raw in enumerate(lines):
        line = raw.strip()
        if not line.startswith("-"):
            continue
        fm = _FROM_RE.search(line)
        if not fm:
            continue
        frm = _first_group(fm)
        if not frm:
            continue
        to_val = _first_group(_TO_RE.search(line))
        ctx = bool(_CTX_RE.search(line))
        if not to_val:
            for nxt_raw in lines[idx + 1:]:
                nxt = nxt_raw.strip()
                if not nxt or nxt.startswith("-") or not nxt_raw[:1].isspace():
                    break
                if not to_val:
                    tm = _TO_RE.search(nxt)
                    if tm:
                        to_val = _first_group(tm)
                        continue
                if _CTX_RE.search(nxt):
                    ctx = True
        rules.append({"from": frm, "to": to_val, "context": ctx})
    return rules


def _iter_json_rules(obj) -> list[dict] | iter:
    """容忍多种 JSON 形态：数组 / {"rules": [...]} / {"replacements": [...]} / 单个对象。"""
    if isinstance(obj, dict):
        for key in ("rules", "replacements", "items", "terms"):
            val = obj.get(key)
            if isinstance(val, list):
                obj = val
                break
        else:
            obj = [obj]
    if isinstance(obj, list):
        for item in obj:
            if isinstance(item, dict):
                yield item


def _rules_to_bad_terms(
    rules: list[dict] | iter, *, min_len: int = 0, drop_context: bool = True
) -> dict[str, str]:
    out: dict[str, str] = {}
    for r in rules:
        frm = str(r.get("from") or r.get("wrong") or r.get("bad") or "").strip()
        to = str(
            r.get("to") or r.get("right") or r.get("correct") or r.get("replacement") or ""
        ).strip()
        has_ctx = bool(r.get("context") or r.get("when") or r.get("scope"))
        if not frm or frm == to:
            continue
        if drop_context and has_ctx:
            continue
        if len(frm) < min_len:
            continue
        out.setdefault(frm, to)
    return out


def load_bad_terms(
    extra_paths: list[str] | None = None,
    include_defaults: bool = True,
    min_len: int = 3,
) -> dict[str, str]:
    """加载错词库：{错误写法: 建议正确写法}。

    默认库跳过带 context 的规则与短词（≤2 字）；`--terms` 显式提供的词表不做过滤。
    """
    terms: dict[str, str] = {}
    if include_defaults:
        if DEFAULT_ASR_CORRECTIONS.exists():
            rules = parse_inline_yaml_rules(
                DEFAULT_ASR_CORRECTIONS.read_text(encoding="utf-8", errors="replace")
            )
            terms.update(_rules_to_bad_terms(rules, min_len=min_len, drop_context=True))
        if DEFAULT_SAFE_REPLACEMENTS.exists():
            try:
                data = json.loads(
                    DEFAULT_SAFE_REPLACEMENTS.read_text(encoding="utf-8", errors="replace")
                )
                rules = list(_iter_json_rules(data))
            except Exception:
                rules = []
            terms.update(_rules_to_bad_terms(rules, min_len=min_len, drop_context=True))
    for raw in extra_paths or []:
        p = Path(raw)
        if not p.exists():
            raise FileNotFoundError(str(p))
        text = p.read_text(encoding="utf-8", errors="replace")
        suffix = p.suffix.lower()
        if suffix == ".json":
            try:
                data = json.loads(text)
            except Exception as exc:
                raise ValueError(f"invalid terms json: {p}: {exc}") from exc
            if isinstance(data, dict) and isinstance(data.get("wrong_terms"), dict):
                # v5.8 lexicon_lock.json: {wrong_terms: {错误写法: 正确词}}
                rules = [{"from": str(k), "to": str(v)}
                         for k, v in data["wrong_terms"].items()]
            else:
                rules = list(_iter_json_rules(data))
        elif suffix in (".yaml", ".yml"):
            rules = parse_inline_yaml_rules(text)
        else:
            rules = []
            for line in text.splitlines():
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                matched = False
                for sep in ("=>", "->", "→"):
                    if sep in s:
                        frm, _, to = s.partition(sep)
                        rules.append({"from": frm.strip(), "to": to.strip()})
                        matched = True
                        break
                if not matched:
                    rules.append({"from": s, "to": ""})
        terms.update(_rules_to_bad_terms(rules, min_len=0, drop_context=False))
    return terms


def quote_quality_issues(
    text: str,
    bad_terms: dict[str, str] | None = None,
    min_chars: int = MIN_QUOTE_CHARS,
    max_chars: int = MAX_QUOTE_CHARS,
) -> list[str]:
    """判定单条引文是否「坏引文」；返回问题列表（空 ⇒ 合格）。"""
    bad_terms = bad_terms or {}
    s = (text or "").strip()
    if not s:
        return ["empty quote"]
    issues: list[str] = []
    core = s.replace(" ", "").replace("\u3000", "")
    if len(core) < min_chars:
        issues.append(f"too short ({len(core)} chars < {min_chars})")
    if len(core) > max_chars:
        issues.append(f"too long ({len(core)} chars > {max_chars})")
    for bad, good in bad_terms.items():
        if bad and bad in s:
            issues.append(
                f"known wrong term '{bad}'" + (f" → '{good}'" if good else "")
            )
    filler_hits: list[str] = []
    m = FILLER_START_RE.match(s)
    if m:
        filler_hits.append(m.group(0).strip())
    for fm in FILLER_REPEAT_RE.finditer(s):
        if fm.group(0) not in filler_hits:
            filler_hits.append(fm.group(0))
    if filler_hits:
        issues.append("filler fragment (" + ", ".join(repr(x) for x in filler_hits) + ")")
    tail = s.rstrip(CLOSING_TRIM)
    if tail.endswith(DANGLING_PUNCT):
        issues.append("broken sentence (ends with dangling punctuation)")
    else:
        for word in DANGLING_TAIL_WORDS:
            if tail.endswith(word):
                issues.append(f"broken sentence (ends with dangling connector '{word}')")
                break
    for open_c, close_c in (
        ("“", "”"),
        ("「", "」"),
        ("『", "』"),
        ("（", "）"),
        ("(", ")"),
        ("【", "】"),
    ):
        if s.count(open_c) != s.count(close_c):
            issues.append(f"unbalanced quotes/brackets ('{open_c}' != '{close_c}')")
    if s.count('"') % 2:
        issues.append('unbalanced quotes/brackets (\'"\' unmatched)')
    return issues


def score_quote_candidate(
    text: str,
    bad_terms: dict[str, str] | None = None,
    min_chars: int = MIN_QUOTE_CHARS,
    max_chars: int = MAX_QUOTE_CHARS,
) -> int:
    """给引文候选打分；不合格 ⇒ -1（不可选）。"""
    if quote_quality_issues(text, bad_terms, min_chars, max_chars):
        return -1
    s = (text or "").strip()
    score = 0
    if s.endswith(("。", "！", "？", "!", "?")):
        score += 3
    if any(c in s for c in ("，", ",", "、")) and len(s) >= 20:
        score += 2
    if 16 <= len(s) <= 60:
        score += 2
    if any(d in s for d in "0123456789%％"):
        score += 1
    return score


def filter_quote_candidates(
    candidates: list[str],
    bad_terms: dict[str, str] | None = None,
    min_chars: int = MIN_QUOTE_CHARS,
    max_chars: int = MAX_QUOTE_CHARS,
) -> list[str]:
    """过滤掉坏引文候选（保留原顺序）。"""
    out: list[str] = []
    for c in candidates:
        s = (c or "").strip()
        if not s:
            continue
        if not quote_quality_issues(s, bad_terms, min_chars, max_chars):
            out.append(s)
    return out


def pick_quote(
    candidates: list[str],
    bad_terms: dict[str, str] | None = None,
    used: set[str] | None = None,
    min_chars: int = MIN_QUOTE_CHARS,
    max_chars: int = MAX_QUOTE_CHARS,
) -> str | None:
    """从候选里挑最高分的合格引文；无合格候选 ⇒ None（不编造）。"""
    used_set = set(used or ())
    best: str | None = None
    best_score = -1
    for c in candidates:
        s = (c or "").strip()
        if not s or s in used_set:
            continue
        sc = score_quote_candidate(s, bad_terms, min_chars, max_chars)
        if sc > best_score:
            best, best_score = s, sc
    return best


def extract_source_candidates(source_md: str) -> list[str]:
    """从 cleaned.md 抽句子级候选（跳过标题 / 引述 / 表格 / HTML / 代码围栏 / 列表符号）。"""
    text = re.sub(r"(?ms)^```.*?^```", "", source_md or "")
    chunks: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", ">", "|", "<", "!", "*")):
            continue
        line = re.sub(r"^(?:\d+[.、)]\s*|-\s+)", "", line)
        line = re.sub(r"\*\*|`", "", line)
        for part in re.split(r"(?<=[。！？!?])", line):
            part = part.strip()
            if part:
                chunks.append(part)
    return chunks


def _clean_quote_line(s: str) -> str:
    return _RECAP_MD_MARK_RE.sub("", s).strip()


def extract_quote_blocks(md_text: str) -> list[dict]:
    """按 `###` module 切段，抽出每段的 `> [!quote]` 引述块文本。"""
    heads = [(m.start(), m.group(1).strip()) for m in _RECAP_MODULE_HEAD_RE.finditer(md_text)]
    mods: list[dict] = []
    for i, (pos, title) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(md_text)
        chunk = md_text[pos:end]
        blocks: list[str] = []
        cur: list[str] | None = None

        def _flush() -> None:
            nonlocal cur
            if cur is not None:
                joined = "".join(
                    _clean_quote_line(x) for x in cur if _clean_quote_line(x)
                )
                if joined.strip():
                    blocks.append(joined)
                cur = None

        for line in chunk.splitlines():
            if not line.startswith("> "):
                _flush()
                continue
            body = line[2:]
            m = _RECAP_CALLOUT_MARK_RE.match(body)
            if m:
                _flush()
                cur = [m.group(2)] if m.group(1).lower() == "quote" else None
            elif cur is not None:
                cur.append(body)
        _flush()
        mods.append({"title": title, "quotes": blocks})
    return mods


def _clip(text: str, n: int = 18) -> str:
    return text if len(text) <= n else text[:n] + "…"


def scan_recap_quotes(
    recap_md_text: str,
    bad_terms: dict[str, str] | None = None,
    min_chars: int = MIN_QUOTE_CHARS,
    max_chars: int = MAX_QUOTE_CHARS,
) -> tuple[int, list[str]]:
    """扫描 recap 骨架 md 的全部引述块 ⇒ (总数, 问题列表)。"""
    total = 0
    issues: list[str] = []
    for i, mod in enumerate(extract_quote_blocks(recap_md_text), 1):
        for q in mod["quotes"]:
            total += 1
            for problem in quote_quality_issues(q, bad_terms, min_chars, max_chars):
                issues.append(
                    f"module#{i}「{mod['title']}」 quote 「{_clip(q)}」: {problem}"
                )
    return total, issues


def check_recap_quotes(
    recap_md_text: str,
    bad_terms: dict[str, str] | None = None,
    min_chars: int = MIN_QUOTE_CHARS,
    max_chars: int = MAX_QUOTE_CHARS,
) -> list[str]:
    """只返回问题列表（空 ⇒ 全部合格）。"""
    return scan_recap_quotes(recap_md_text, bad_terms, min_chars, max_chars)[1]


def _check_html_quotes(
    html_text: str,
    bad_terms: dict[str, str] | None,
    min_chars: int,
    max_chars: int,
) -> tuple[int, list[str]]:
    total = 0
    issues: list[str] = []
    for i, m in enumerate(_BLOCKQUOTE_Q_RE.finditer(html_text), 1):
        txt = unescape(_TAG_RE.sub("", m.group(1))).strip()
        total += 1
        for problem in quote_quality_issues(txt, bad_terms, min_chars, max_chars):
            issues.append(f"blockquote.q#{i} 「{_clip(txt)}」: {problem}")
    return total, issues


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="recap 引文质量守卫（v5.4 · P1-4）")
    ap.add_argument("--recap", default="", help="recap 骨架 md（或 recap.html）路径")
    ap.add_argument("--pick-from", default="", help="从给定 cleaned.md 挑选合格引文候选")
    ap.add_argument("--terms", action="append", default=[], help="额外错词表（json/yaml/txt，可重复）")
    ap.add_argument("--no-default-terms", action="store_true", help="不加载内置错词库")
    ap.add_argument("--min-chars", type=int, default=MIN_QUOTE_CHARS)
    ap.add_argument("--max-chars", type=int, default=MAX_QUOTE_CHARS)
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--report", default="")
    args = ap.parse_args(argv)

    try:
        bad_terms = load_bad_terms(
            extra_paths=args.terms, include_defaults=not args.no_default_terms
        )
    except Exception as exc:
        print(f"[FAIL] load terms: {exc}")
        return 2

    if args.pick_from:
        p = Path(args.pick_from)
        if not p.exists():
            print(f"[FAIL] source not found: {p}")
            return 2
        cands = extract_source_candidates(p.read_text(encoding="utf-8", errors="replace"))
        good = filter_quote_candidates(cands, bad_terms, args.min_chars, args.max_chars)
        good.sort(
            key=lambda s: score_quote_candidate(s, bad_terms, args.min_chars, args.max_chars),
            reverse=True,
        )
        picked = good[: max(0, args.limit)]
        lines = [f"picked {len(picked)}/{len(cands)} candidate(s) from {p}"]
        for c in picked:
            score = score_quote_candidate(c, bad_terms, args.min_chars, args.max_chars)
            lines.append(f"- 「{_clip(c, 60)}」 (score={score})")
        if args.report:
            Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print("\n".join(lines))
        return 0

    if not args.recap:
        print("[FAIL] need --recap <recap.md|recap.html> or --pick-from <cleaned.md>")
        return 2
    rp = Path(args.recap)
    if not rp.exists():
        print(f"[FAIL] recap not found: {rp}")
        return 2
    text = rp.read_text(encoding="utf-8", errors="replace")
    if rp.suffix.lower() in (".html", ".htm"):
        total, issues = _check_html_quotes(text, bad_terms, args.min_chars, args.max_chars)
    else:
        total, issues = scan_recap_quotes(text, bad_terms, args.min_chars, args.max_chars)
    lines = [f"quote_quality: {total} quote(s), {len(issues)} issue(s)"]
    lines += [f"[FAIL] {x}" for x in issues]
    if total == 0 and not issues:
        lines.append("[FAIL] no quote block found")
        issues = ["no quote block found"]
    if args.report:
        Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    for line in lines:
        print(line)
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
