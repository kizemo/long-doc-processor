#!/usr/bin/env python3
"""add_fig_index.py — 给 `--number-figures` 长文追加「图表索引」章，闭环 V18 图号引用（v5.3）

背景（2026-12-26 三胖_全店布局实测）：render_figures.py --number-figures 生成
id="fig-N" / data-figure-number="N"，门禁 check_visual_diversity.py V18 要求正文
引用「图N」（渲染 HTML 后由 markdown_to_html.link_figure_refs 链成 a.fig-ref），
但净化/精炼流水线不会自动在正文写「图N」。本脚本在文末追加
`## N. 图表索引` + `- 图N　标题` 列表，作为合法引用源。

用法:
  python scripts/add_fig_index.py <in_md> <out_md> [--spec spec.json] [--title 图表索引]
- 按文档序提取 <figure ... data-figure-number="N" ... data-visual-title="...">
- 已有「图表索引」章先移除（幂等）
- 无编号图元 ⇒ 原样输出并告警，rc=0
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

FIG_OPEN_RE = re.compile(r"<figure\b[^>]*>", re.I)
NUM_RE = re.compile(r'data-figure-number="(\d+)"', re.I)
TITLE_RE = re.compile(r'data-visual-title="([^"]*)"', re.I)
H2_NUM_RE = re.compile(r"^##\s+(\d+)\.\s+", re.M)


def _spec_titles(spec_path: Path | None) -> dict:
    if not spec_path or not Path(spec_path).exists():
        return {}
    try:
        raw = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    items = raw.get("figures", []) if isinstance(raw, dict) else raw
    out: dict = {}
    for i, it in enumerate(items or [], 1):
        if not isinstance(it, dict):
            continue
        n = it.get("number") or it.get("n") or i
        try:
            out[int(n)] = str(it.get("title", "") or "")
        except (TypeError, ValueError):
            out[i] = str(it.get("title", "") or "")
    return out


def run(src: Path, dst: Path, spec_path: Path | None = None,
        index_title: str = "图表索引") -> int:
    md = src.read_text(encoding="utf-8")

    # 去掉旧索引章（幂等）
    md = re.sub(r"\n##\s+\d+\.\s+" + re.escape(index_title) + r"\s*\n[\s\S]*$", "", md)
    md = md.rstrip() + "\n"

    titles: dict = {}
    for m in FIG_OPEN_RE.finditer(md):
        tag = m.group(0)
        nm = NUM_RE.search(tag)
        if not nm:
            continue
        n = int(nm.group(1))
        tm = TITLE_RE.search(tag)
        titles[n] = html.unescape(tm.group(1)) if tm else ""
    for n, t in _spec_titles(spec_path).items():
        # 只补**文档里已存在**的编号图元的标题；**不得**凭空引入文档中没有的图号。
        # v5.11：合并契约里可能含「总览」这类**不占图号**的图元（placement="head"），
        # 按 spec 序号回落会把它当成最后一个图号，索引章造出悬空「图N」⇒ V18 判红。
        if n in titles and not titles.get(n):
            titles[n] = t

    if not titles:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(md, encoding="utf-8", newline="\n")
        print("[WARN] no numbered figures; index skipped")
        return 0

    nums = [int(m.group(1)) for m in H2_NUM_RE.finditer(md)]
    nxt = (max(nums) + 1) if nums else 1
    lines = ["", f"## {nxt}. {index_title}", ""]
    for n in sorted(titles):
        lines.append(f"- 图{n}\u3000{titles[n]}")
    lines.append("")
    out = md.rstrip() + "\n" + "\n".join(lines)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out, encoding="utf-8", newline="\n")
    print(f"[OK] fig-index figures={len(titles)} chapter=## {nxt}. {index_title} -> {dst.name}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='给编号图元长文追加图表索引章（闭环 V18）')
    ap.add_argument('input', type=Path)
    ap.add_argument('output', type=Path)
    ap.add_argument('--spec', type=Path, default=None, help='图元 spec JSON（可选，用于补标题）')
    ap.add_argument('--title', default='图表索引', help='索引章标题（默认 图表索引）')
    args = ap.parse_args(argv)
    if not args.input.exists():
        print(f"ERROR: 输入不存在: {args.input}", file=sys.stderr)
        return 2
    return run(args.input, args.output, spec_path=args.spec, index_title=args.title)


if __name__ == '__main__':
    sys.exit(main())
