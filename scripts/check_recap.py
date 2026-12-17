#!/usr/bin/env python3
"""check_recap.py — v4.30：recap 产物的**独立门禁**。

Usage:
    python check_recap.py <recap.html> --source <origin.md> [--report <report.md>]

为什么要有独立门禁（而不是复用 refine 的守恒门禁）：
    recap 是**提炼**产物 —— 允许删减、允许改写叙述，因此与 v4.26「六重守恒
    （数值/术语零丢失）」在语义上**直接冲突**。拿守恒门禁去卡 recap 会把
    recap 逼回长文；拿图元门禁去卡长文又会误伤。
    ⇒ recap 走**自己的**门禁，与长文门禁互不干涉。

按 references/qa-gates.md「Phase 4 · recap 产物（v4.30）」验收：

R1. 零位图       —— 全文不得出现 <img>（recap 坚持矢量/HTML 组件，零位图）；
R2. 图元多样性   —— ≥1 个图元，且单一 data-visual-type 占比不得 > 60%；
R3. 溯源有效性   —— 每个图元带齐 5 个 data-visual-* 属性 + 图注，
                     且 data-visual-source 必须是**原始长文**的逐字子串；
R4. 目录锚点     —— 目录里每个 href 都有对应 id，且全文 id 不重复；
R5. 单文件自包含 —— 不得引用任何外部资源，不得含 <script>；
R6. 骨架完整     —— kicker / 唯一 H1 / lede / PART / module 五者齐备；
R7. 语义块密度   —— 每个 module 内洞察 ≤1 条、关键词 ≤3 处；
R8. 零脚本纪律   —— 不得含内联事件属性（onclick= 等）、不得含 javascript: URL
                    （v4.31 · P3 走纯 CSS 交互：<details> / :checked / :has()）。

任一项不过 ⇒ 退出码 1。
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_visual_diversity import MAX_TYPE_RATIO, REQUIRED_ATTRS, collect_figures  # noqa: E402

ID_RE = re.compile(r'\bid="([^"]+)"', re.I)
TOC_HREF_RE = re.compile(r'<div class="toc">.*?</div>', re.S | re.I)
ANCHOR_RE = re.compile(r'href="#([^"]+)"', re.I)
IMG_RE = re.compile(r"<img\b", re.I)
SCRIPT_RE = re.compile(r"<script\b", re.I)
# v4.31 · R8 零脚本纪律：内联事件属性 / javascript: URL
# （" on" 必须是空白分隔的属性名开头，避免命中 data-visual-* 这类属性）
EVENT_ATTR_RE = re.compile(r"\son[a-z]+\s*=\s*[\"']", re.I)
JS_URL_RE = re.compile(r"(?:src|href|action|data)\s*=\s*[\"']\s*javascript\s*:", re.I)
EXT_REF_RE = re.compile(r'(?:src|href)\s*=\s*"(https?:)?//', re.I)
URL_CSS_RE = re.compile(r"url\(\s*['\"]?(https?:)?//", re.I)
KICKER_RE = re.compile(r'<div class="kicker">', re.I)
H1_RE = re.compile(r"<h1\b", re.I)
LEDE_RE = re.compile(r'<p class="lede">', re.I)
PART_RE = re.compile(r'<h2 class="part"', re.I)
MODULE_RE = re.compile(r'<h3 class="module"', re.I)
INS_RE = re.compile(r'<blockquote class="ins">', re.I)
KW_RE = re.compile(r'<strong class="k">', re.I)

MAX_INSIGHT_PER_MODULE = 1
MAX_KEYWORD_PER_MODULE = 3


def split_modules(html: str) -> list[str]:
    """按 h3.module 切段：返回每段 module 的 HTML（含标题本身）。"""
    idxs = [m.start() for m in MODULE_RE.finditer(html)]
    if not idxs:
        return []
    bounds = idxs + [len(html)]
    return [html[bounds[i] : bounds[i + 1]] for i in range(len(idxs))]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("input")
    ap.add_argument("--source", default="")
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

    issues: list[str] = []
    lines: list[str] = []

    figs = collect_figures(text)

    # R1 零位图
    n_img = len(IMG_RE.findall(text))
    if n_img:
        issues.append(f"R1: recap forbids bitmaps ({n_img} <img> found)")
    else:
        lines.append("R1 zero-bitmap: OK")

    # R2 图元多样性
    if not figs:
        issues.append("R2: recap must contain at least one figure block")
    else:
        types = Counter(f["attrs"].get("data-visual-type", "?") for f in figs)
        total = sum(types.values())
        over = [(t, c) for t, c in types.items() if c / total > MAX_TYPE_RATIO]
        if over:
            detail = ", ".join(f"{t}={c}/{total}" for t, c in over)
            issues.append(f"R2: single visual type exceeds {int(MAX_TYPE_RATIO * 100)}%: {detail}")
        else:
            lines.append(
                "R2 visual diversity: OK (" + ", ".join(f"{t}={c}" for t, c in types.items()) + ")"
            )

    # R3 溯源有效性（元数据 + 图注 + 原话逐字）
    missing: list[str] = []
    for i, f in enumerate(figs):
        for a in REQUIRED_ATTRS:
            if not f["attrs"].get(a):
                missing.append(f"figure#{i + 1} missing {a}")
        if not f["has_note"]:
            missing.append(f"figure#{i + 1} missing <figcaption>")
    if missing:
        issues.append(f"R3: metadata/caption incomplete ({len(missing)}): " + "; ".join(missing[:5]))
    elif origin is not None:
        bad = []
        for i, f in enumerate(figs):
            s = f["attrs"].get("data-visual-source", "")
            if not s or s not in origin:
                bad.append(f"figure#{i + 1} source not verbatim in origin")
        if bad:
            issues.append(f"R3: source traceability ({len(bad)}/{len(figs)} failed): " + "; ".join(bad[:5]))
        else:
            lines.append(f"R3 source traceability: OK ({len(figs)}/{len(figs)} verbatim in origin)")
    else:
        lines.append("R3 source traceability: SKIPPED (no --source)")

    # R4 目录锚点
    toc_m = TOC_HREF_RE.search(text)
    toc_anchors = ANCHOR_RE.findall(toc_m.group(0)) if toc_m else []
    ids = ID_RE.findall(text)
    id_set = set(ids)
    dup_ids = sorted(k for k, c in Counter(ids).items() if c > 1)
    dead = [a for a in toc_anchors if a not in id_set]
    if dead:
        issues.append(f"R4: dead TOC anchors: {dead[:5]}")
    if dup_ids:
        issues.append(f"R4: duplicate ids: {dup_ids[:5]}")
    if not dead and not dup_ids:
        lines.append(f"R4 TOC anchors: OK ({len(toc_anchors)} anchors, {len(id_set)} unique ids)")

    # R5 单文件自包含
    ext = EXT_REF_RE.findall(text) + URL_CSS_RE.findall(text)
    scripts = len(SCRIPT_RE.findall(text))
    if ext or scripts:
        issues.append(f"R5: recap must be self-contained (external refs={len(ext)}, <script>={scripts})")
    else:
        lines.append("R5 self-contained: OK")

    # R8 零脚本纪律（v4.31 · P3 纯 CSS 交互的守门人）
    events = EVENT_ATTR_RE.findall(text)
    js_urls = JS_URL_RE.findall(text)
    if events or js_urls:
        issues.append(
            f"R8: recap must stay script-free (inline event attrs={len(events)}, "
            f"javascript: URLs={len(js_urls)})"
        )
    else:
        lines.append("R8 zero-script discipline: OK")

    # R6 骨架完整
    n_kicker = len(KICKER_RE.findall(text))
    n_h1 = len(H1_RE.findall(text))
    n_lede = len(LEDE_RE.findall(text))
    n_part = len(PART_RE.findall(text))
    n_module = len(MODULE_RE.findall(text))
    skeleton = []
    if n_kicker < 1:
        skeleton.append("kicker")
    if n_h1 != 1:
        skeleton.append(f"H1={n_h1}(需=1)")
    if n_lede < 1:
        skeleton.append("lede")
    if n_part < 1:
        skeleton.append("PART")
    if n_module < 1:
        skeleton.append("module")
    if skeleton:
        issues.append("R6: recap skeleton incomplete: " + ", ".join(skeleton))
    else:
        lines.append(
            f"R6 skeleton: OK (kicker={n_kicker}, H1={n_h1}, lede={n_lede}, "
            f"PART={n_part}, module={n_module})"
        )

    # R7 语义块密度
    modules = split_modules(text)
    if not modules:
        issues.append("R7: no module section to measure")
    else:
        over_ins = []
        over_kw = []
        for i, mod in enumerate(modules, 1):
            ni = len(INS_RE.findall(mod))
            nk = len(KW_RE.findall(mod))
            if ni > MAX_INSIGHT_PER_MODULE:
                over_ins.append(f"module#{i}={ni}")
            if nk > MAX_KEYWORD_PER_MODULE:
                over_kw.append(f"module#{i}={nk}")
        if over_ins:
            issues.append(
                f"R7: insight per module > {MAX_INSIGHT_PER_MODULE}: " + ", ".join(over_ins[:5])
            )
        if over_kw:
            issues.append(
                f"R7: keyword per module > {MAX_KEYWORD_PER_MODULE}: " + ", ".join(over_kw[:5])
            )
        if not over_ins and not over_kw:
            lines.append(f"R7 semantic density: OK ({len(modules)} modules)")

    report = ["# check_recap 报告", "", f"- 输入：`{src}`", ""]
    if args.source:
        report.append(f"- 溯源基准：`{args.source}`")
    report += ["", "## 明细", ""]
    report += [f"- {line}" for line in lines]
    report += ["", "## 结论", ""]
    if issues:
        report += [f"- FAIL {issue}" for issue in issues]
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
    print("[OK] check_recap passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
