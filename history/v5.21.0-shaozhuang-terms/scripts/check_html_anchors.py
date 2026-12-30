#!/usr/bin/env python3
"""check_html_anchors.py — 校验 final.html 的目录锚点、标题结构与表格/图片完整性。

Usage:
    python check_html_anchors.py --html <input.html> [--expect-tables N] [--expect-images N] [--out <report.json>]

不依赖浏览器：先把「肉眼才看得见」的结构性问题查干净，再交给浏览器做交互验收
（规约 ANCHOR-INTERACTIVE-CHECK：静态断链检查**不能替代**真实点击验收）。

判红口径：
    - 目录锚点存在断链      → 退出码 1
    - 表格/图片数与 --expect-* 不符 → 退出码 1

不写盘：不给 --out 时只打印 stdout。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


class DocParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.hrefs: list[str] = []
        self.headings: list[tuple[int, str]] = []
        self.tables = 0
        self.imgs = 0
        self.title = ""
        self._cur: int | None = None
        self._buf: list[str] = []
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and a.get("href", "").startswith("#"):
            self.hrefs.append(a["href"][1:])
        if tag == "img":
            self.imgs += 1
        if tag == "table":
            self.tables += 1
        if tag in ("h1", "h2", "h3", "h4", "h5"):
            self._cur = int(tag[1])
            self._buf = []
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in ("h1", "h2", "h3", "h4", "h5") and self._cur is not None:
            self.headings.append((self._cur, "".join(self._buf).strip()))
            self._cur = None
            self._buf = []

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._cur is not None:
            self._buf.append(data)


def main(argv: list[str]) -> int:
    # 中文 Windows 控制台默认 GBK，直接打印 ✓/✗ 会抛 UnicodeEncodeError。
    # 这里只放宽编码错误（不改成 UTF-8，避免中文在旧控制台变乱码），并改用 ASCII 标记。
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors="replace")
        except Exception:  # noqa: BLE001 - 老版本/被重定向的流不支持 reconfigure
            pass

    ap = argparse.ArgumentParser(description="HTML 目录锚点 / 标题结构 / 表格图片完整性检查")
    ap.add_argument("--html", required=True, help="待检查的 HTML 文件")
    ap.add_argument("--expect-tables", type=int, default=None, help="期望的 <table> 数量")
    ap.add_argument("--expect-images", type=int, default=None, help="期望的 <img> 数量")
    ap.add_argument("--out", default=None, help="JSON 报告落盘路径（不给则只打印 stdout）")
    args = ap.parse_args(argv[1:])

    htmlp = Path(args.html)
    if not htmlp.exists():
        print("ERROR: input not found: %s" % htmlp, file=sys.stderr)
        return 2

    html = htmlp.read_text(encoding="utf-8")
    p = DocParser()
    p.feed(html)

    ids = set(p.ids)
    broken = [h for h in p.hrefs if h and h not in ids]
    hcount = {k: sum(1 for lv, _ in p.headings if lv == k) for k in (1, 2, 3, 4)}
    cjk = len(re.findall(r"[\u4e00-\u9fff]", html))

    problems: list[str] = []
    if broken:
        problems.append("锚点断链 %d 个: %s" % (len(broken), broken[:5]))
    if args.expect_tables is not None and p.tables != args.expect_tables:
        problems.append("表格数 %d != 期望 %d" % (p.tables, args.expect_tables))
    if args.expect_images is not None and p.imgs != args.expect_images:
        problems.append("图片数 %d != 期望 %d" % (p.imgs, args.expect_images))

    report = {
        "file": str(htmlp),
        "bytes": htmlp.stat().st_size,
        "chars": len(html),
        "title": p.title.strip(),
        "headings": hcount,
        "tables": p.tables,
        "images": p.imgs,
        "toc_anchors": len(p.hrefs),
        "toc_anchors_unique": len(set(p.hrefs)),
        "broken_anchors": broken,
        "elements_with_id": len(ids),
        "cjk_chars": cjk,
        "cjk_ratio": round(cjk / max(1, len(html)) * 100, 1),
        "problems": problems,
        "result": "PASS" if not problems else "FAIL",
    }

    print("HTML 字节 %d / 字符 %d" % (report["bytes"], report["chars"]))
    print("标题：%s" % report["title"])
    print("标题层级：H1=%d H2=%d H3=%d H4=%d"
          % (hcount[1], hcount[2], hcount[3], hcount[4]))
    print("表格数：%d   图片数：%d" % (p.tables, p.imgs))
    print("目录锚点：%d 个（去重 %d）" % (len(p.hrefs), len(set(p.hrefs))))
    print("锚点断链：%s" % (broken if broken else "无 [OK]"))
    print("有 id 的元素：%d" % len(ids))
    print("CJK 字符：%d（占 %.1f%%）" % (cjk, report["cjk_ratio"]))
    if problems:
        for pr in problems:
            print("  [X] %s" % pr)
    print("结论：%s" % ("PASS [OK]" if not problems else "FAIL [X]"))

    if args.out:
        outp = Path(args.out)
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print("报告：%s" % outp)

    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
