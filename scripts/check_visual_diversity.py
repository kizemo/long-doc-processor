#!/usr/bin/env python3
"""check_visual_diversity.py — v4.28 P1：图元质量门禁。

Usage:
    python check_visual_diversity.py <figure.md> [--source <origin.md>]
                                     [--recap] [--report <report.md>]

按 references/qa-gates.md「Phase 3 · 图元质量（v4.28 P1）」验收：

V1. 元数据完整性 —— 每个 figure 带齐 5 个 data-visual-* 属性（且非空），覆盖率 100%；
V2. 溯源有效性   —— data-visual-source 必须是源文的**逐字子串**，覆盖率 100%；
V3. 图注覆盖率   —— 每个 figure 必须有 <figcaption>，覆盖率 100%；
V4. 类型多样性   —— 单一 data-visual-type 占比不得 > 60%；
V5. id 唯一性    —— data-visual-id 不得重复；
V6. 位图禁令     —— --recap 模式下图元内不得出现 <img>（recap 坚持零位图）。

任一项不过 ⇒ 退出码 1。
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from collections import Counter
from pathlib import Path

FIG_RE = re.compile(r"<figure\b([^>]*)>(.*?)</figure>", re.S | re.I)
ATTR_RE = re.compile(r'(data-visual-[a-z]+)\s*=\s*"([^"]*)"', re.I)
IMG_RE = re.compile(r"<img\b", re.I)
MD_IMG_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")

REQUIRED_ATTRS = (
    "data-visual-id",
    "data-visual-type",
    "data-visual-title",
    "data-visual-relation",
    "data-visual-source",
)

MAX_TYPE_RATIO = 0.6


def collect_figures(text: str) -> list[dict]:
    out = []
    for m in FIG_RE.finditer(text):
        attrs = {k.lower(): html.unescape(v) for k, v in ATTR_RE.findall(m.group(1))}
        out.append(
            {
                "attrs": attrs,
                "inner": m.group(2),
                "has_note": "<figcaption" in m.group(2).lower(),
                "has_img": bool(IMG_RE.search(m.group(2))),
            }
        )
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("input")
    ap.add_argument("--source", default="")
    ap.add_argument("--recap", action="store_true")
    ap.add_argument("--report", default="")
    args = ap.parse_args(argv[1:])

    src = Path(args.input)
    if not src.exists():
        print(f"[FAIL] file not found: {src}")
        return 2
    text = src.read_text(encoding="utf-8", errors="replace")

    origin = None
    if args.source:
        p = Path(args.source)
        if not p.exists():
            print(f"[FAIL] source not found: {p}")
            return 2
        origin = p.read_text(encoding="utf-8", errors="replace")

    figs = collect_figures(text)
    issues: list[str] = []
    lines: list[str] = []

    if not figs:
        print("[INFO] no figure blocks found (nothing to check)")
        print("[OK] check_visual_diversity passed")
        return 0

    # V1 元数据完整性
    missing = []
    for i, f in enumerate(figs):
        for a in REQUIRED_ATTRS:
            if not f["attrs"].get(a):
                missing.append(f"figure#{i + 1} missing {a}")
    if missing:
        issues.append(f"V1: metadata incomplete ({len(missing)}): " + "; ".join(missing[:5]))
    else:
        lines.append(f"V1 metadata: OK ({len(figs)}/{len(figs)})")

    # V2 溯源有效性
    if origin is not None:
        bad = []
        for i, f in enumerate(figs):
            s = f["attrs"].get("data-visual-source", "")
            if not s or s not in origin:
                bad.append(f"figure#{i + 1} source not verbatim")
        if bad:
            issues.append(f"V2: source traceability ({len(bad)}/{len(figs)} failed): "
                          + "; ".join(bad[:5]))
        else:
            lines.append(f"V2 source traceability: OK ({len(figs)}/{len(figs)})")
    else:
        lines.append("V2 source traceability: SKIPPED (no --source)")

    # V3 图注覆盖率
    no_note = [i + 1 for i, f in enumerate(figs) if not f["has_note"]]
    if no_note:
        issues.append(f"V3: figure caption missing in figure(s) {no_note}")
    else:
        lines.append(f"V3 caption coverage: OK ({len(figs)}/{len(figs)})")

    # V4 类型多样性
    types = Counter(f["attrs"].get("data-visual-type", "?") for f in figs)
    total = sum(types.values())
    over = [(t, c) for t, c in types.items() if c / total > MAX_TYPE_RATIO]
    if over:
        detail = ", ".join(f"{t}={c}/{total}" for t, c in over)
        issues.append(f"V4: single visual type exceeds {int(MAX_TYPE_RATIO * 100)}%: {detail}")
    else:
        lines.append("V4 type diversity: OK (" + ", ".join(f"{t}={c}" for t, c in types.items()) + ")")

    # V5 id 唯一性
    ids = [f["attrs"].get("data-visual-id", "") for f in figs]
    dup = [k for k, c in Counter(ids).items() if c > 1]
    if dup:
        issues.append(f"V5: duplicate data-visual-id: {dup}")
    else:
        lines.append(f"V5 id uniqueness: OK ({len(set(ids))} unique)")

    # V6 位图禁令
    if args.recap:
        with_img = [i + 1 for i, f in enumerate(figs) if f["has_img"]]
        md_imgs = MD_IMG_RE.findall(text)
        if with_img or md_imgs:
            issues.append(
                f"V6: recap mode forbids bitmaps (figures with <img>: {with_img}, "
                f"markdown images: {len(md_imgs)})"
            )
        else:
            lines.append("V6 zero-bitmap: OK (recap mode)")

    report = ["# check_visual_diversity 报告", "", f"- 输入：`{src}`", ""]
    report.append("## 明细")
    report.append("")
    for line in lines:
        report.append(f"- {line}")
    report.append("")
    report.append("## 结论")
    report.append("")
    if issues:
        for issue in issues:
            report.append(f"- FAIL {issue}")
    else:
        report.append("- PASS 全部通过")
    if args.report:
        Path(args.report).write_text("\n".join(report) + "\n", encoding="utf-8", newline="\n")

    for line in lines:
        print(f"[OK] {line}")
    if issues:
        for issue in issues:
            print(f"[FAIL] {issue}")
        return 1
    print("[OK] check_visual_diversity passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
