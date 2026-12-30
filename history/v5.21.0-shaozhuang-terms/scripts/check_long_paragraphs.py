#!/usr/bin/env python3
"""check_long_paragraphs.py — 检查成品正文中仍然过长的段落块（长段落统计口径检查）。

Usage:
    python check_long_paragraphs.py --src <input.md> [--out <report.md>] [--threshold 120]

统计口径（规约 LONG-PARA-CALIBER）：
    三类**分开**统计，绝不混算：
      - 散文段 prose  ：正文段落，按整段计长度
      - 列表项 list   ：列表块按**每一项**单独计长度
      - 表格行 table  ：表格块按**每一行**单独计长度
    混算会把「一个 6 条的列表组」当成 400 字的「长段落」，
    产出「还有 11 个长段落」这类**假阳性清单**。

判红口径：只有**散文段**超长判红（退出码 1）；列表项 / 表格行只报告、不判红
          （表格行天然长，列表项已在精炼阶段逐项处理）。

坑（已踩）：
  - 切块时 `start` 置位后未在 flush() 里重置 → 所有块行号都显示「行 1」。
    本实现不在 flush() 里清 start，而是逐行分类后按「类型 + 连续性」分组，
    行号直接来自 enumerate，天然准确。

不写盘：不给 --out 时**只打印到 stdout**，绝不产生副作用文件。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LIST_RE = re.compile(r"^\s*([-*+]|\d+[.)])\s+")
HEAD_RE = re.compile(r"^#{1,6}\s")
TABLE_RE = re.compile(r"^\s*\|")


def classify(line: str) -> str:
    if HEAD_RE.match(line):
        return "head"
    if TABLE_RE.match(line):
        return "table"
    if LIST_RE.match(line):
        return "list"
    return "prose"


def collect(lines: list[str]) -> list[dict]:
    """把行归成条目：散文行连续合并为一段，列表项与表格行各自独立。"""
    items: list[dict] = []
    prose_buf: list[str] = []
    prose_start = 0

    def flush_prose(end_i: int) -> None:
        nonlocal prose_buf, prose_start
        if prose_buf:
            text = "\n".join(prose_buf).strip()
            items.append({
                "kind": "prose",
                "start": prose_start,
                "end": end_i,
                "len": len(text),
                "text": text,
            })
            prose_buf = []
            prose_start = 0

    for i, raw in enumerate(lines):
        if raw.strip() == "":
            flush_prose(i - 1)
            continue
        kind = classify(raw)
        if kind == "prose":
            if not prose_buf:
                prose_start = i
            prose_buf.append(raw.rstrip())
        else:
            flush_prose(i - 1)
            if kind == "head":
                continue
            items.append({
                "kind": kind,
                "start": i,
                "end": i,
                "len": len(raw.strip()),
                "text": raw.strip(),
            })
    flush_prose(len(lines) - 1)
    return items


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="长段落统计口径检查（散文段 / 列表项 / 表格行 分开统计）")
    ap.add_argument("--src", required=True, help="待检查的 Markdown 文件")
    ap.add_argument("--out", default=None, help="报告落盘路径（不给则只打印 stdout）")
    ap.add_argument("--threshold", type=int, default=120, help="长度阈值（字符），默认 120")
    args = ap.parse_args(argv[1:])

    src = Path(args.src)
    if not src.exists():
        print("ERROR: input not found: %s" % src, file=sys.stderr)
        return 2

    lines = src.read_text(encoding="utf-8").splitlines()
    items = collect(lines)

    over = [it for it in items if it["len"] > args.threshold]
    n_prose = sum(1 for it in over if it["kind"] == "prose")
    n_list = sum(1 for it in over if it["kind"] == "list")
    n_table = sum(1 for it in over if it["kind"] == "table")
    total_items = len(items)

    lines_out = [
        "# 长段落清单（散文段 / 列表项 / 表格行 分开口径）",
        "",
        "- 源文件：`%s`" % src.name,
        "- 阈值：%d 字符（> 阈值即计入）" % args.threshold,
        "- 条目总数（散文段 + 列表项 + 表格行）：%d" % total_items,
        "- 超阈值：散文段 **%d** / 列表项 **%d** / 表格行 **%d**  合计 **%d**"
        % (n_prose, n_list, n_table, len(over)),
        "",
    ]
    for k, it in enumerate(over, 1):
        label = {"prose": "散文段", "list": "列表项", "table": "表格行"}[it["kind"]]
        lines_out.append("## L%d  [%s] 行 %d-%d  长度 %d"
                         % (k, label, it["start"] + 1, it["end"] + 1, it["len"]))
        lines_out.append("")
        lines_out.append("```markdown")
        lines_out.append(it["text"])
        lines_out.append("```")
        lines_out.append("")

    print("源文件：%s" % src)
    print("阈值：%d 字符" % args.threshold)
    print("条目总数：%d" % total_items)
    print("超阈值：散文段 %d / 列表项 %d / 表格行 %d  合计 %d"
          % (n_prose, n_list, n_table, len(over)))
    for k, it in enumerate(over, 1):
        label = {"prose": "散文段", "list": "列表项", "table": "表格行"}[it["kind"]]
        first = it["text"].splitlines()[0][:64]
        print("  L%-2d [%s] 行 %4d 长度 %4d  %s" % (k, label, it["start"] + 1, it["len"], first))
    print("判红：%s（只有散文段超长才判红）" % ("FAIL" if n_prose else "PASS"))

    if args.out:
        outp = Path(args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text("\n".join(lines_out), encoding="utf-8", newline="\n")
        print("报告：%s" % outp)

    return 1 if n_prose else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
