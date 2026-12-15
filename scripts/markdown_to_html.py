#!/usr/bin/env python3
"""markdown_to_html.py — 把合并后的 Markdown 渲染为可独立打开的单文件 HTML。

Usage:
    python markdown_to_html.py <input.md> <output.html>

特点：
- 内嵌 CSS，无外部依赖；
- 图片相对路径以 img/xxx 形式写入；
- 标题层级映射为 h1/h2/h3/h4；
- 自动生成简易目录（来自 H1/H2）；
- 目录锚点跳转平滑（scroll-behavior: smooth）且标题留白
  （scroll-margin-top），避免标题被吸顶栏遮住（v4.27 新增）；
- 原始 HTML/SVG 块透传（v4.28 新增）：allowlist 标签独占成块时原样输出，
  解决「Markdown 里的 <svg> 被 escape 成可见文本」的缺陷（Path G 的 SVG 路线此前根本渲染不出来）。
"""
from __future__ import annotations

import re
import sys
from html import escape
from pathlib import Path


CSS = """
body { font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif; max-width: 920px; margin: 2rem auto; padding: 0 1rem; line-height: 1.7; color: #222; }
h1 { color: #003070; border-bottom: 2px solid #003070; padding-bottom: .3em; }
h2 { color: #003070; margin-top: 2em; }
h3 { color: #1a4480; }
h4 { color: #2a5490; }
code { background: #f4f4f4; padding: .1em .3em; border-radius: 3px; }
pre { background: #f4f4f4; padding: 1em; border-radius: 4px; overflow-x: auto; }
blockquote { border-left: 4px solid #003070; padding-left: 1em; color: #555; margin-left: 0; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; }
th, td { border: 1px solid #ccc; padding: .5em; }
th { background: #f0f4f8; }
img { max-width: 100%; height: auto; }
.toc { background: #f7f9fc; border: 1px solid #d0d8e0; padding: 1em 1.5em; margin-bottom: 2em; }
.toc ul { list-style: none; padding-left: 1em; }
html { scroll-behavior: smooth; }
h1, h2, h3, h4 { scroll-margin-top: 1rem; }

/* --- 图元（v4.28 P1 · references/figure-grammar.md）--- */
.figbox { margin: 1.6em 0; padding: 1em 1.1em; border: 1px solid #dbe4ef; border-radius: 10px; background: #fbfdff; }
.figbox .figsvg { width: 100%; height: auto; display: block; }
.fig-note { margin-top: .7em; font-size: .86em; color: #5a6b7f; border-top: 1px dashed #dbe4ef; padding-top: .5em; }
.fig-two { display: flex; flex-wrap: wrap; gap: 1em; }
.fig-two > div { flex: 1 1 240px; border: 1px solid #dbe4ef; border-radius: 8px; padding: .8em .9em; background: #fff; }
.fig-two h4 { margin: 0 0 .5em; font-size: 1rem; color: #003070; }
.fig-two .it { font-size: .92em; color: #43556a; padding: .22em 0; border-bottom: 1px dotted #e6edf5; }
.fig-two .it:last-child { border-bottom: 0; }
.fig-ledger { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .8em; }
.fig-plaque { border: 1px solid #c9d8ea; border-radius: 10px; padding: .9em .6em; background: linear-gradient(180deg, #f4f8fd, #ffffff); text-align: center; }
.fig-plaque .v { font-size: 1.55rem; font-weight: 700; color: #003070; line-height: 1.25; }
.fig-plaque .l { font-size: .82rem; color: #5a6b7f; margin-top: .15em; }
.fig-plaque .n { font-size: .76rem; color: #7b8a9b; margin-top: .2em; }
.fig-layers { display: flex; flex-direction: column; gap: .5em; }
.fig-layer { border: 1px solid #dbe4ef; border-left: 5px solid #1a4480; border-radius: 8px; padding: .65em .9em; background: #fff; }
.fig-layer .nm { font-weight: 700; color: #003070; }
.fig-layer .it { font-size: .9em; color: #43556a; margin-top: .15em; }
.fig-narrative { border-left: 4px solid #b8860b; padding: .6em 1em; background: #fffdf5; border-radius: 0 8px 8px 0; }
.fig-narrative .qt { font-size: 1.02em; color: #2c3e50; }
.fig-narrative .at { font-size: .85em; color: #7b8a9b; margin-top: .3em; }
.fig-narrative .pt { font-size: .9em; color: #43556a; margin-top: .45em; border-top: 1px dashed #e6dcc0; padding-top: .4em; }
"""


RAW_ALLOWED_TAGS = (
    "svg", "figure", "figcaption", "details", "summary",
    "div", "section", "article", "table", "thead", "tbody", "tr", "ul", "ol", "li",
)


def collect_raw_block(lines: list[str], start: int) -> tuple[str, int] | None:
    """若 lines[start] 起是一个「独占成块」的原始 HTML 块，原样收集。

    返回 (原始 HTML, 结束行索引)；不是原始块则返回 None。

    规则（v4.28）：
    - 起始行必须以 allowlist 标签开头（<svg> <figure> <div> …）；
    - 块内不允许出现 <script（防注入）；
    - 块直到同标签闭合（或标签自闭合）为止，整块原样透传，不做 HTML 转义。
    """
    first = lines[start].strip()
    m = re.match(r"^<([a-zA-Z][a-zA-Z0-9-]*)", first)
    if not m:
        return None
    tag = m.group(1).lower()
    if tag not in RAW_ALLOWED_TAGS:
        return None
    buf: list[str] = []
    # 单行自闭合块（如 <svg width="10" height="10"/>）
    if first.endswith("/>") and first.count("<") == first.count(">"):
        return lines[start], start + 1
    depth = 0
    seen_open = False
    i = start
    while i < len(lines):
        line = lines[i]
        buf.append(line)
        if "<script" in line.lower():
            return None  # 含脚本 → 不透传，回退为普通转义段落
        opens = len(re.findall(r"<%s[\s/>]" % re.escape(tag), line, re.I))
        closes = len(re.findall(r"</%s\s*>" % re.escape(tag), line, re.I))
        depth += opens - closes
        seen_open = seen_open or opens > 0
        if seen_open and depth <= 0:
            return "\n".join(buf), i + 1
        if i > start and not line.strip() and opens == 0 and closes == 0:
            # 空行且没有闭合迹象 → 放弃，避免吞掉整篇文档
            return None
        i += 1
    return None


def slugify(text: str) -> str:
    s = re.sub(r"\s+", "-", text.strip())
    s = re.sub(r"[^\w\u4e00-\u9fff\-]+", "", s)
    return s or "section"


def render_inline(text: str) -> str:
    """处理行内元素：加粗、斜体、代码、图片、链接。"""
    # 图片
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        r'<img src="\2" alt="\1" data-source="original">',
        text,
    )
    # 链接
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2">\1</a>',
        text,
    )
    # 加粗
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    # 斜体
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    # 行内代码
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def render_table(lines: list[str], start: int) -> tuple[str, int]:
    """渲染 Markdown 表格块。返回 HTML 与结束行索引。"""
    rows = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
        i += 1
    if len(rows) < 2:
        return "", start
    header, *body = rows
    if not all(set(c.replace(":", "").strip()) <= set("- ") for c in rows[1]):
        body = rows[1:]
        header_row = header
    else:
        body = rows[2:]
        header_row = header
    html = ["<table>", "<thead><tr>"]
    for c in header_row:
        html.append(f"<th>{render_inline(escape(c))}</th>")
    html.append("</tr></thead><tbody>")
    for row in body:
        html.append("<tr>")
        for c in row:
            html.append(f"<td>{render_inline(escape(c))}</td>")
        html.append("</tr>")
    html.append("</tbody></table>")
    return "".join(html), i


def render(md: str, title: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    toc: list[str] = []
    in_code = False
    code_buf: list[str] = []
    in_list: str | None = None
    list_buf: list[str] = []

    def flush_list() -> None:
        nonlocal in_list, list_buf
        if in_list is not None and list_buf:
            tag = "ul" if in_list == "ul" else "ol"
            out.append(f"<{tag}>")
            for item in list_buf:
                out.append(f"<li>{render_inline(escape(item))}</li>")
            out.append(f"</{tag}>")
        in_list = None
        list_buf = []

    i = 0
    while i < len(lines):
        line = lines[i]
        if in_code:
            if line.strip().startswith("```"):
                out.append(f"<pre><code>{escape(chr(10).join(code_buf))}</code></pre>")
                code_buf = []
                in_code = False
            else:
                code_buf.append(line)
            i += 1
            continue
        if line.strip().startswith("```"):
            flush_list()
            in_code = True
            i += 1
            continue
        if line.lstrip().startswith("<"):
            # v4.28: 原始 HTML/SVG 块透传（inline SVG 图表 / figure 组件）
            raw = collect_raw_block(lines, i)
            if raw is not None:
                flush_list()
                block, nxt_i = raw
                out.append(block)
                i = nxt_i
                continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            flush_list()
            level = len(m.group(1))
            text = m.group(2).strip()
            anchor = slugify(text)
            tag = f"h{level}"
            out.append(f'<{tag} id="{anchor}">{render_inline(escape(text))}</{tag}>')
            if level <= 2:
                toc.append(f'<li><a href="#{anchor}">{escape(text)}</a></li>')
            i += 1
            continue
        if line.strip().startswith("|"):
            flush_list()
            table_html, i = render_table(lines, i)
            if not table_html:
                # 只有一行的「伪表格」：render_table 会原样返回 start，
                # 若不推进 i 就会死循环（v4.28 P1 实测复现）。
                # 退化为普通段落，并强制前进一行。
                out.append(f"<p>{render_inline(escape(line))}</p>")
                i += 1
            else:
                out.append(table_html)
            continue
        if line.startswith("> "):
            flush_list()
            out.append(f"<blockquote>{render_inline(escape(line[2:].strip()))}</blockquote>")
            i += 1
            continue
        ol_m = re.match(r"^(\d+)\.\s+(.*)$", line)
        ul_m = re.match(r"^[-*]\s+(.*)$", line)
        if ol_m or ul_m:
            new_kind = "ol" if ol_m else "ul"
            # ol 正则 group(2) 是内容；ul 正则 group(1) 是内容（group 索引不同）
            item = ol_m.group(2) if ol_m else ul_m.group(1)
            if in_list is not None and in_list != new_kind:
                flush_list()
            in_list = new_kind
            list_buf.append(item)
            i += 1
            continue
        if line.strip() == "":
            # 空行不必然结束列表：若下一个非空行仍是**同类**列表项，列表继续
            # （CommonMark 允许列表项之间有空行；旧实现在这里无条件 flush，
            #  会把 "1./空行/2." 拆成两个 <ol>，渲染出来每项都从 1 重新编号）
            j = i + 1
            while j < len(lines) and lines[j].strip() == "":
                j += 1
            nxt = lines[j] if j < len(lines) else ""
            nxt_kind = None
            if re.match(r"^(\d+)\.\s+(.*)$", nxt):
                nxt_kind = "ol"
            elif re.match(r"^[-*]\s+(.*)$", nxt):
                nxt_kind = "ul"
            if in_list is not None and nxt_kind == in_list:
                i = j  # 跳过空行，列表继续
                continue
            flush_list()
            i += 1
            continue
        flush_list()
        out.append(f"<p>{render_inline(escape(line))}</p>")
        i += 1

    flush_list()
    if in_code and code_buf:
        out.append(f"<pre><code>{escape(chr(10).join(code_buf))}</code></pre>")

    body = "\n".join(out)
    toc_html = ""
    if toc:
        toc_html = '<div class="toc"><strong>目录</strong><ul>' + "\n".join(toc) + "</ul></div>"
    return (
        "<!doctype html>\n"
        f"<html lang=\"zh-CN\"><head><meta charset=\"utf-8\">\n"
        f"<title>{escape(title)}</title>\n"
        f"<style>{CSS}</style></head>\n"
        f"<body>{toc_html}{body}</body></html>"
    )


def strip_yaml_frontmatter(md: str) -> tuple[str, bool]:
    """剥离文档开头的 YAML frontmatter（--- 包裹的元数据块）。

    返回 (处理后文本, 是否剥离成功)。
    """
    if not md.startswith("---"):
        return md, False
    # 找第二个 --- 作为结束标记
    lines = md.splitlines(keepends=True)
    if len(lines) < 2 or not lines[0].startswith("---"):
        return md, False
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].startswith("---"):
            end_idx = i
            break
    if end_idx is None:
        return md, False
    body = "".join(lines[end_idx + 1 :])
    return body.lstrip("\n"), True


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: python markdown_to_html.py <input.md> <output.html>", file=sys.stderr)
        return 2
    src = Path(argv[1])
    dst = Path(argv[2])
    if not src.exists():
        print(f"ERROR: input not found: {src}", file=sys.stderr)
        return 1
    md = src.read_text(encoding="utf-8")
    md, stripped = strip_yaml_frontmatter(md)
    if stripped:
        print(f"INFO: stripped YAML frontmatter from {src.name}")
    title_match = re.search(r"^#\s+(.+)$", md, re.M)
    title = title_match.group(1).strip() if title_match else dst.stem
    html = render(md, title)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(html, encoding="utf-8", newline="\n")
    print(f"OK: wrote {dst} ({len(html)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))