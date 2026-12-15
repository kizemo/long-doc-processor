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
  解决「Markdown 里的 <svg> 被 escape 成可见文本」的缺陷（Path G 的 SVG 路线此前根本渲染不出来）；
- recap 模式（v4.30 新增）：`--recap` 打开「智能转写 recap」骨架
  （kicker / hero / lede / chips / PART / module + 4 种正文语义块），
  默认关闭 ⇒ 长文 `_final.html` 的现有行为完全不变。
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


# ---------------------------------------------------------------------------
# recap 模式（v4.30 · references/recap-spec.md）
# ---------------------------------------------------------------------------

RECAP_CSS = """
body.recap { max-width: 780px; }
body.recap .hero { border-bottom: 1px solid #e6edf5; padding-bottom: 1.3em; margin-bottom: 1.8em; }
.kicker { display: inline-block; font-size: .78rem; letter-spacing: .06em; color: #1a4480; background: #eef4fb; border: 1px solid #d5e3f2; border-radius: 999px; padding: .2em .85em; margin-bottom: .75em; }
.hero-title { font-size: 1.85rem; line-height: 1.28; border-bottom: none; margin: 0 0 .45em; }
.lede { font-size: 1.05rem; color: #3c4c5e; line-height: 1.78; margin: .1em 0 .8em; }
.chips { display: flex; flex-wrap: wrap; gap: .45em; margin: .7em 0 0; }
.chip { font-size: .8rem; color: #1a4480; background: #f4f8fd; border: 1px solid #dbe4ef; border-radius: 6px; padding: .22em .7em; }
h2.part { display: flex; align-items: baseline; gap: .6em; border-bottom: 1px solid #e6edf5; padding-bottom: .35em; margin-top: 2.3em; }
.part-no { font-size: .8rem; font-weight: 700; letter-spacing: .05em; color: #fff; background: #1a4480; border-radius: 5px; padding: .16em .55em; white-space: nowrap; }
.part-sub { font-size: 1.22rem; color: #003070; }
h3.module { font-size: 1.05rem; color: #1a4480; margin-top: 1.6em; padding-left: .55em; border-left: 4px solid #1a4480; }
blockquote.q { border-left: 4px solid #1a4480; background: #f7fafd; border-radius: 0 8px 8px 0; padding: .7em 1em; color: #2c3e50; font-size: 1.02rem; }
blockquote.dim { border-left: 3px solid #cfd8e3; color: #7b8a9b; font-size: .92rem; }
blockquote.ins { border-left: 4px solid #b8860b; background: #fffdf5; border-radius: 0 8px 8px 0; color: #5a4a1a; font-weight: 600; }
strong.k { color: #003070; background: linear-gradient(transparent 62%, #ffe9a8 62%); padding: 0 .08em; }
body.recap .toc { background: #fbfdff; }
body.recap .figbox { margin: 1.3em 0; }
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


# --- recap 模式语法（v4.30）-------------------------------------------------
PART_RE = re.compile(r"^PART\s+([A-Za-z0-9]+)\s*[·.、:：]\s*(.+)$")
CHIPS_RE = re.compile(r"^<!--\s*chips\s*:\s*(.*?)\s*-->$", re.I)
CALLOUT_RE = re.compile(r"^\[!(quote|note|insight)\]\s*(.*)$", re.I)

CALLOUT_CLASS = {"quote": "q", "note": "dim", "insight": "ins"}


def render_inline(text: str, recap: bool = False) -> str:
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
    if recap:
        # recap：加粗即关键词高亮（references/editorial-grammar.md §2）
        text = re.sub(r"\*\*([^*]+)\*\*", r'<strong class="k">\1</strong>', text)
    else:
        text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    # 斜体
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    # 行内代码
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def render_table(lines: list[str], start: int, recap: bool = False) -> tuple[str, int]:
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
        html.append(f"<th>{render_inline(escape(c), recap)}</th>")
    html.append("</tr></thead><tbody>")
    for row in body:
        html.append("<tr>")
        for c in row:
            html.append(f"<td>{render_inline(escape(c), recap)}</td>")
        html.append("</tr>")
    html.append("</tbody></table>")
    return "".join(html), i


def render(md: str, title: str, recap: bool = False) -> str:
    lines = md.splitlines()
    out: list[str] = []
    toc: list[str] = []
    in_code = False
    code_buf: list[str] = []
    in_list: str | None = None
    list_buf: list[str] = []
    # recap 骨架状态（v4.30）
    hero_buf: list[str] = []
    hero_html = ""
    hero_open = recap
    hero_pos = 0
    seen_h1 = False
    pending_lede = False

    def hero_add(html: str) -> None:
        """recap：归入 hero 区（kicker / 标题 / 导语 / chips）。"""
        if hero_open:
            hero_buf.append(html)
        else:
            out.append(html)

    def emit(html: str) -> None:
        """recap：正文内容，先把 hero 区落盘再写正文。"""
        nonlocal hero_open, hero_pos, hero_html
        if hero_open:
            hero_open = False
            hero_pos = len(out)
            if hero_buf:
                hero_html = '<div class="hero">' + "\n".join(hero_buf) + "</div>"
        out.append(html)

    def flush_list() -> None:
        nonlocal in_list, list_buf
        if in_list is not None and list_buf:
            tag = "ul" if in_list == "ul" else "ol"
            items = "\n".join(
                f"<li>{render_inline(escape(item), recap)}</li>" for item in list_buf
            )
            emit(f"<{tag}>\n{items}\n</{tag}>")
        in_list = None
        list_buf = []

    i = 0
    while i < len(lines):
        line = lines[i]
        if in_code:
            if line.strip().startswith("```"):
                emit(f"<pre><code>{escape(chr(10).join(code_buf))}</code></pre>")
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
        if recap:
            cm = CHIPS_RE.match(line.strip())
            if cm:
                flush_list()
                chips = [
                    c.strip()
                    for c in cm.group(1).split("|")
                    if c.strip()
                ]
                spans = "".join(f'<span class="chip">{escape(c)}</span>' for c in chips)
                hero_add(f'<div class="chips">{spans}</div>')
                i += 1
                continue
        if line.lstrip().startswith("<"):
            # v4.28: 原始 HTML/SVG 块透传（inline SVG 图表 / figure 组件）
            raw = collect_raw_block(lines, i)
            if raw is not None:
                flush_list()
                block, nxt_i = raw
                emit(block)
                i = nxt_i
                continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            flush_list()
            level = len(m.group(1))
            text = m.group(2).strip()
            anchor = slugify(text)
            if recap and level == 1:
                # hero 标题
                hero_add(f'<h1 class="hero-title" id="{anchor}">{render_inline(escape(text), recap)}</h1>')
                seen_h1 = True
                pending_lede = True
                i += 1
                continue
            if recap and level == 2:
                pm = PART_RE.match(text)
                if pm:
                    part_no, part_sub = pm.group(1), pm.group(2).strip()
                    inner = (
                        f'<span class="part-no">PART {escape(part_no)}</span>'
                        f'<span class="part-sub">{render_inline(escape(part_sub), recap)}</span>'
                    )
                    emit(f'<h2 class="part" id="{anchor}">{inner}</h2>')
                    toc.append(f'<li><a href="#{anchor}">{escape(part_sub)}</a></li>')
                    i += 1
                    continue
            if recap and level == 3:
                emit(f'<h3 class="module" id="{anchor}">{render_inline(escape(text), recap)}</h3>')
                i += 1
                continue
            tag = f"h{level}"
            emit(f'<{tag} id="{anchor}">{render_inline(escape(text), recap)}</{tag}>')
            if level <= 2:
                toc.append(f'<li><a href="#{anchor}">{escape(text)}</a></li>')
            i += 1
            continue
        if line.strip().startswith("|"):
            flush_list()
            table_html, i = render_table(lines, i, recap)
            if not table_html:
                # 只有一行的「伪表格」：render_table 会原样返回 start，
                # 若不推进 i 就会死循环（v4.28 P1 实测复现）。
                # 退化为普通段落，并强制前进一行。
                emit(f"<p>{render_inline(escape(line), recap)}</p>")
                i += 1
            else:
                emit(table_html)
            continue
        if line.startswith("> "):
            flush_list()
            if recap:
                # 收集连续引用行，按 [!quote] / [!note] / [!insight] 分组渲染
                group: list[str] = []
                j = i
                while j < len(lines) and lines[j].startswith("> "):
                    group.append(lines[j][2:].strip())
                    j += 1
                segs: list[tuple[str | None, list[str]]] = []
                for gl in group:
                    gm = CALLOUT_RE.match(gl)
                    if gm:
                        mk, body_txt = gm.group(1).lower(), gm.group(2)
                    else:
                        mk, body_txt = None, gl
                    if segs and segs[-1][0] == mk:
                        segs[-1][1].append(body_txt)
                    else:
                        segs.append((mk, [body_txt]))
                for idx, (mk, texts) in enumerate(segs):
                    inner = "<br>".join(render_inline(escape(t), recap) for t in texts)
                    if mk is None and idx == 0 and not out and not hero_buf:
                        # 文档首行的纯引用 = kicker（场景标签）
                        hero_add(f'<div class="kicker">{inner}</div>')
                        continue
                    cls = f' class="{CALLOUT_CLASS[mk]}"' if mk else ""
                    emit(f"<blockquote{cls}>{inner}</blockquote>")
                i = j
                continue
            emit(f"<blockquote>{render_inline(escape(line[2:].strip()))}</blockquote>")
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
        if recap and pending_lede and seen_h1:
            # H1 之后的第一个段落 = 导语
            pending_lede = False
            hero_add(f'<p class="lede">{render_inline(escape(line), recap)}</p>')
            i += 1
            continue
        pending_lede = False
        emit(f"<p>{render_inline(escape(line), recap)}</p>")
        i += 1

    flush_list()
    if in_code and code_buf:
        emit(f"<pre><code>{escape(chr(10).join(code_buf))}</code></pre>")

    toc_html = ""
    if toc:
        toc_html = '<div class="toc"><strong>目录</strong><ul>' + "\n".join(toc) + "</ul></div>"
    if recap:
        # recap：hero 区在最前，目录紧随其后
        if hero_open and hero_buf:
            hero_html = '<div class="hero">' + "\n".join(hero_buf) + "</div>"
            hero_pos = 0
        parts = list(out)
        idx = hero_pos + (1 if hero_html else 0)
        if hero_html:
            parts.insert(hero_pos, hero_html)
        if toc_html:
            parts.insert(idx, toc_html)
        body = "\n".join(parts)
        head_css = CSS + RECAP_CSS
        body_cls = ' class="recap"'
    else:
        body = "\n".join(out)
        head_css = CSS
        body_cls = ""
        if toc_html:
            body = toc_html + body
    return (
        "<!doctype html>\n"
        f"<html lang=\"zh-CN\"><head><meta charset=\"utf-8\">\n"
        f"<title>{escape(title)}</title>\n"
        f"<style>{head_css}</style></head>\n"
        f"<body{body_cls}>{body}</body></html>"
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
    # v4.30: 支持可选的 --recap（recap 骨架模式）；默认行为与旧版完全一致
    args = [a for a in argv[1:] if a != "--recap"]
    recap = "--recap" in argv[1:]
    if len(args) != 2:
        print(
            "Usage: python markdown_to_html.py <input.md> <output.html> [--recap]",
            file=sys.stderr,
        )
        return 2
    src = Path(args[0])
    dst = Path(args[1])
    if not src.exists():
        print(f"ERROR: input not found: {src}", file=sys.stderr)
        return 1
    md = src.read_text(encoding="utf-8")
    md, stripped = strip_yaml_frontmatter(md)
    if stripped:
        print(f"INFO: stripped YAML frontmatter from {src.name}")
    title_match = re.search(r"^#\s+(.+)$", md, re.M)
    title = title_match.group(1).strip() if title_match else dst.stem
    html = render(md, title, recap=recap)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(html, encoding="utf-8", newline="\n")
    mode = "recap" if recap else "long-form"
    print(f"OK: wrote {dst} ({len(html)} bytes, mode={mode})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))