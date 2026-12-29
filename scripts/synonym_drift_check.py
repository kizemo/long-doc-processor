#!/usr/bin/env python3
"""synonym_drift_check.py — P1-3 同义词漂移检查（v5.16）。

纯内部一致性，零外部依赖（不调 LLM、不改正文），只报不改。两类报警：

1. **旧词残留（wrong_terms）**：`lexicon_lock.json` 的 `wrong_terms` + 内置/项目
   `asr_corrections.yaml` 里每个 `旧词 → 正确词`，若旧词仍出现 ≥1 次、而正确词
   已出现 ≥2 次 ⇒ 改名改了一半（例：本轮「岗位认证」/「私有岗位认证」残留，
   而「岗位 Agent」已占主导）。
2. **受保护词被同义改写（protected_terms / paraphrase_ok）**：`protected_terms`
   里的受保护词在正文出现 0 次，而 `paraphrase_ok` 里某个被允许的改写在正文
   出现 ≥2 次且与受保护词近似（字符编辑距离 ≤1 或模糊拼音同音）⇒ 疑似漂移。

用法：
    python scripts/synonym_drift_check.py --md <file.md> \
        [--lock tmp/lexicon_lock.json] [--corrections project_asr_corrections.yaml] \
        [--report tmp/synonym_drift.md] [--top 50]

退出码：0 = 无报警；1 = 有报警（只报不改）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

try:
    from asr_context_audit import pinyin_match  # noqa: E402
except Exception:  # pragma: no cover
    def pinyin_match(a: str, b: str) -> bool:
        return a == b

BUILTIN_CORRECTIONS = SKILL_ROOT / "references" / "asr_corrections.yaml"
KV_RE = re.compile(r"""([A-Za-z_]+):\s*(?:"([^"]*)"|'([^']*)'|([^,}]+))""")
STOP_CHARS = set("的了是在和与有也就都很不这那个一上中下里说会要能对把被给让到为或而但等我你他她它们吗呢吧啊着过之其与及以于将已所")


def load_corrections_map(paths: list[str | Path]) -> dict[str, dict]:
    """解析 asr_corrections.yaml 的 `- {from: "...", to: "...", context: "..."}` 行。"""
    out: dict[str, dict] = {}
    for p in paths:
        if not p:
            continue
        path = Path(p)
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if not s.startswith("-") or "from:" not in s or "to:" not in s:
                continue
            kv: dict[str, str] = {}
            for m in KV_RE.finditer(s):
                key = m.group(1)
                val = m.group(2) if m.group(2) is not None else (
                    m.group(3) if m.group(3) is not None else m.group(4)
                )
                kv[key] = (val or "").strip()
            frm, to = kv.get("from", ""), kv.get("to", "")
            if not frm or not to or frm == to:
                continue
            if kv.get("keep", "").lower() in ("true", "1", "yes"):
                continue
            out[frm] = {"to": to, "context": kv.get("context", "")}
    return out


def _context_ok(text: str, start: int, end: int, word: str, context: str) -> bool:
    opts = [c.strip() for c in (context or "").split("|") if c.strip()]
    if not opts:
        return True
    win = text[max(0, start - 50): min(len(text), end + 50)]
    return any(o in win for o in opts)


def count_word(text: str, word: str, context: str = "") -> tuple[int, list[int]]:
    """返回 (命中次数, 行号列表)；带 context 时按 ±50 字符窗口过滤。"""
    if not word:
        return 0, []
    if not context:
        return text.count(word), []
    cnt = 0
    lines: list[int] = []
    for m in re.finditer(re.escape(word), text):
        if _context_ok(text, m.start(), m.end(), word, context):
            cnt += 1
            ln = text.count("\n", 0, m.start()) + 1
            if ln not in lines:
                lines.append(ln)
    return cnt, lines


def _edit1_char(a: str, b: str) -> bool:
    """字符级编辑距离 ≤1（同长度替换 / 增删 1 字）。"""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(1 for x, y in zip(a, b) if x != y) == 1
    if la > lb:
        a, b, la, lb = b, a, lb, la
    i = j = 0
    skipped = False
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        elif skipped:
            return False
        else:
            skipped = True
            j += 1
    return True


def check_drift(md_text: str, lock: dict | None = None,
                corrections: dict[str, dict] | None = None,
                top: int = 50) -> dict:
    lock = lock or {}
    wrong_map: dict[str, dict] = {}
    for frm, info in (corrections or {}).items():
        wrong_map[frm] = dict(info)
    for frm, to in (lock.get("wrong_terms") or {}).items():
        if frm and to and frm != to:
            wrong_map.setdefault(frm, {"to": str(to), "context": ""})

    old_left: list[dict] = []
    for frm, info in wrong_map.items():
        to = info.get("to", "")
        if not to or frm == to:
            continue
        cw, lines = count_word(md_text, frm, info.get("context", ""))
        if cw <= 0:
            continue
        cr = md_text.count(to)
        if cr >= 2:
            old_left.append({
                "from": frm, "to": to, "wrong_count": cw,
                "right_count": cr, "lines": lines[:8],
                "context": info.get("context", ""),
            })
    old_left.sort(key=lambda x: (-x["wrong_count"], -len(x["from"]), x["from"]))

    protected = lock.get("protected_terms") or {}
    paraphrase = [str(p) for p in (lock.get("paraphrase_ok") or []) if p]
    para_present = []
    seen: set[str] = set()
    for p in paraphrase:
        if p in seen:
            continue
        seen.add(p)
        cnt = md_text.count(p)
        if cnt >= 2:
            para_present.append((p, cnt))

    # 受保护词只取 curated 来源（术语表/内置词条/白名单）且 ≥3 字纯中文：
    # raw 自动抽取的 2 字碎片（「主图做」「主徒」之类）会把报告刷成噪声。
    curated_sources = {"terms", "builtin", "builtin_terms", "whitelist"}
    cjk_only = re.compile(r"^[\u4e00-\u9fff]+$")

    drift: list[dict] = []
    for term, sources in protected.items():
        t = str(term)
        srcs = sources if isinstance(sources, list) else [str(sources)]
        if len(t) < 3 or not cjk_only.match(t) or t in wrong_map:
            continue
        if not any(s in curated_sources for s in srcs):
            continue
        if md_text.count(t) != 0:
            continue
        for p, pcnt in para_present:
            if p == t or len(p) < 2 or not cjk_only.match(p):
                continue
            if p in t or t in p:  # 子串关系是缩写/包含，不算同义漂移（避免「价格带⊃价格」噪声）
                continue
            if _edit1_char(t, p) or (len(t) == len(p) and pinyin_match(t, p)):
                drift.append({
                    "term": t, "sources": srcs,
                    "paraphrase": p, "paraphrase_count": pcnt,
                    "reason": "字符编辑距离≤1" if _edit1_char(t, p) else "模糊拼音同音",
                })
                break
    drift.sort(key=lambda x: (-x["paraphrase_count"], -len(x["term"]), x["term"]))
    if top > 0:
        drift = drift[:top]
    return {"old_left": old_left, "drift": drift,
            "wrong_terms_checked": len(wrong_map),
            "protected_checked": len(protected),
            "paraphrase_present": len(para_present)}


def render_report(result: dict, md_name: str, date_str: str) -> str:
    lines = [
        "# 同义漂移检查报告",
        "",
        f"- 生成时间：{date_str}",
        f"- 输入：`{md_name}`",
        f"- 旧词规则 {result['wrong_terms_checked']} 条 / 受保护词 {result['protected_checked']} 个 / 正文中出现≥2次的允许改写 {result['paraphrase_present']} 个",
        "- 性质：只报不改（报告仅列候选，不做任何替换）",
        "",
        "## 1. 旧词残留（旧词仍在、正确词已占主导）",
        "",
    ]
    if result["old_left"]:
        lines += ["| 旧词 | 正确词 | 旧词次数 | 正确词次数 | 行号 | 说明 |",
                  "|---|---|---|---|---|---|"]
        for x in result["old_left"]:
            note = f"限语境 {x['context']}" if x.get("context") else "改名改一半"
            lines.append(
                f"| {x['from']} | {x['to']} | {x['wrong_count']} | {x['right_count']} | "
                f"{','.join(str(n) for n in x['lines']) or '-'} | {note} |"
            )
    else:
        lines.append("- 无")
    lines += ["", "## 2. 受保护词被同义改写（受保护词 0 次、近似允许改写 ≥2 次）", ""]
    if result["drift"]:
        lines += ["| 受保护词 | 来源 | 近似改写 | 改写次数 | 依据 |", "|---|---|---|---|---|"]
        for x in result["drift"]:
            lines.append(
                f"| {x['term']} | {','.join(str(s) for s in x['sources'])} | "
                f"{x['paraphrase']} | {x['paraphrase_count']} | {x['reason']} |"
            )
    else:
        lines.append("- 无")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="P1-3 同义词漂移检查（只报不改）")
    ap.add_argument("--md", required=True, type=Path)
    ap.add_argument("--lock", type=Path, default=None, help="lexicon_lock.json")
    ap.add_argument("--corrections", action="append", default=[],
                    help="额外 asr_corrections.yaml（项目级）")
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--top", type=int, default=50)
    args = ap.parse_args(argv)

    if not args.md.exists():
        print(f"ERROR: 输入不存在: {args.md}", file=sys.stderr)
        return 2
    md_text = args.md.read_text(encoding="utf-8", errors="replace")
    lock = {}
    if args.lock and args.lock.exists():
        try:
            lock = json.loads(args.lock.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR: lock 解析失败: {exc}", file=sys.stderr)
            return 2
    corr_paths: list[str | Path] = [BUILTIN_CORRECTIONS] + list(args.corrections or [])
    corrections = load_corrections_map(corr_paths)
    result = check_drift(md_text, lock=lock, corrections=corrections, top=args.top)
    report = render_report(result, args.md.name, time.strftime("%Y-%m-%d %H:%M:%S"))
    print(report)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8", newline="\n")
        print(f"[synonym-drift] 报告 → {args.report}")
    n = len(result["old_left"]) + len(result["drift"])
    print(f"[synonym-drift] 旧词残留 {len(result['old_left'])} / 同义改写 {len(result['drift'])}")
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
