#!/usr/bin/env python3
"""summary_guard.py — 「总结与行动建议」章的只替换末尾 + 字数守恒护栏（v5.3）

背景（2026-12-26 三胖_全店布局实测）：semantic 阶段 LLM 在第 8 块末尾自造
「## 7. 总结与行动建议」章；随后的 summary 阶段用
`re.sub(r"\\n##\\s*\\d+\\.\\s*总结与行动建议[\\s\\S]*$", "", base)` 无条件截断，
把后面 10 个 H2 章节整段删掉（首版成稿只剩四成）。

本模块：summary 阶段合成 cleaned.md 时必须走 `apply_summary_chapter()`
（或 CLI `--compose`）：
  1. 仅当「总结与行动建议」是**文末最后一个 H2** 时才剥离旧章；否则原样保留正文再追加，
     绝不允许从中间的总结章起整段截断；
  2. 替换后字数守恒：结果 < 替换前 × min_ratio（默认 0.8）⇒ 抛 SummaryGuardError；
  3. 若旧总结章占全文 ≥50%（疑似把正文一起吞掉）⇒ 抛 SummaryGuardError。

CLI:
  python scripts/summary_guard.py --compose <base.md> <chapter.md> <out.md>
  python scripts/summary_guard.py --check <in.md>
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

H2_LINE_RE = re.compile(r'^##\s+.*$', re.MULTILINE)
SUMMARY_TITLE_RE = re.compile(r'^##\s+(?:\d+\s*[.．、:：]\s*)?总结与行动建议\s*$')
MIN_SHRINK_RATIO = 0.8
MAX_REPLACED_RATIO = 0.5


class SummaryGuardError(ValueError):
    """总结章合成被护栏拒绝。"""


def _h2_lines(md: str) -> list:
    return list(H2_LINE_RE.finditer(md))


def has_trailing_summary_chapter(md: str) -> bool:
    """文末最后一个 H2 是「总结与行动建议」（文中若残留多个总结章，以文末最后一个为准）。"""
    h2s = _h2_lines(md)
    return bool(h2s) and bool(SUMMARY_TITLE_RE.match(h2s[-1].group(0)))


def strip_summary_chapter(md: str) -> tuple:
    """仅当「总结与行动建议」是最后一个 H2 时才剥离；否则原样返回 (md, False)。"""
    h2s = _h2_lines(md)
    if not h2s or not SUMMARY_TITLE_RE.match(h2s[-1].group(0)):
        return md, False
    return md[:h2s[-1].start()].rstrip() + "\n", True


def apply_summary_chapter(base: str, chapter: str,
                          min_ratio: float = MIN_SHRINK_RATIO) -> str:
    """把 chapter 追加（或末尾替换）到 base；护栏不通过抛 SummaryGuardError。"""
    chapter = (chapter or "").strip()
    if not chapter:
        raise SummaryGuardError("chapter 为空")
    if not re.search(r'^##\s+.*总结与行动建议', chapter, re.MULTILINE):
        raise SummaryGuardError("chapter 缺少 `## N. 总结与行动建议` 标题")
    stripped, had_old = strip_summary_chapter(base)
    if had_old and len(stripped) < len(base) * MAX_REPLACED_RATIO:
        raise SummaryGuardError(
            "旧总结章占全文 ≥%d%%，疑似把正文一起截掉，拒绝替换"
            % int(MAX_REPLACED_RATIO * 100))
    merged = stripped.rstrip() + "\n\n" + chapter + "\n"
    if len(base.strip()) and len(merged) < len(base.strip()) * min_ratio:
        raise SummaryGuardError(
            "替换后字数骤降：%d → %d（< %d%%）"
            % (len(base.strip()), len(merged), int(min_ratio * 100)))
    return merged


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='总结与行动建议章 只替换末尾 + 字数守恒护栏')
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--compose', nargs=3, metavar=('BASE', 'CHAPTER', 'OUT'))
    mode.add_argument('--check', metavar='IN_MD')
    args = ap.parse_args(argv)

    if args.check:
        p = Path(args.check)
        if not p.exists():
            print(f"ERROR: 文件不存在: {p}", file=sys.stderr)
            return 2
        md = p.read_text(encoding='utf-8')
        h2s = _h2_lines(md)
        titles = [m.group(0).strip() for m in h2s if SUMMARY_TITLE_RE.match(m.group(0))]
        if has_trailing_summary_chapter(md):
            print(f"OK: 总结章在文末（H2 共 {len(h2s)} 个）")
            return 0
        print(f"WARN: 总结章不在文末或不存在（总结章 {len(titles)} 个，H2 共 {len(h2s)} 个）")
        return 1

    base_p, chapter_p, out_p = (Path(x) for x in args.compose)
    for p in (base_p, chapter_p):
        if not p.exists():
            print(f"ERROR: 文件不存在: {p}", file=sys.stderr)
            return 2
    try:
        merged = apply_summary_chapter(
            base_p.read_text(encoding='utf-8'), chapter_p.read_text(encoding='utf-8'))
    except SummaryGuardError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    Path(out_p).parent.mkdir(parents=True, exist_ok=True)
    Path(out_p).write_text(merged, encoding='utf-8')
    print(f"OK: wrote {out_p} ({len(merged)} chars)")
    return 0


if __name__ == '__main__':
    sys.exit(main())
