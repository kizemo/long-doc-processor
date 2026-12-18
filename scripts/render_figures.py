#!/usr/bin/env python3
"""render_figures.py — v4.28 P1：把 Markdown 的结构化内容提升为图元（figure blocks）。

Usage:
    python render_figures.py <input.md> <output.md> [--spec <spec.json>]
                             [--report <report.md>] [--replace] [--max-figures N]

两种输入模式：
  1. 自动发现（默认）：扫描 Markdown 里的表格 / 有序列表 / 含年份段落，
     按「宁缺毋滥」规则提升为 5 族图元（对照 / 账本铭牌 / 分层架构 / 流程 / 时间线）；
  2. 显式契约（--spec）：按 references/figure-grammar.md 的 JSON 契约渲染
     关系机制 / 叙事块 / 交互（交互在 P3 前置留空）。

硬约束：
  - `data-visual-source` 必须是源 Markdown 的**逐字子串**，匹配不上就**不出图**；
  - 每个图元必须带齐 5 个 data-visual-* 属性 + 一条图注（figcaption）。

输出是 Markdown（figure 块以原始 HTML 形式插入），再交给 markdown_to_html.py 渲染。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

FIG_TYPES = [
    "时间线",
    "对照",
    "流程",
    "账本铭牌",
    "分层架构",
    "关系机制",
    "叙事块",
    "交互",
    # v4.33 新增 8 族（对标 AI 录音笔 recap 的版式密度）
    "配速条",
    "并置对比",
    "多栏裁定",
    "比例柱",
    "步骤卡",
    "话术拆解",
    "情境卡",
    "分支卡",
]

# 各族的 data 契约必填字段
REQUIRED_DATA = {
    "时间线": ("nodes",),
    "对照": ("left", "right"),
    "流程": ("steps",),
    "账本铭牌": ("plaques",),
    "分层架构": ("layers",),
    "关系机制": ("nodes", "edges"),
    "叙事块": ("quote",),
    "交互": ("kind",),
    "配速条": ("segments",),
    "并置对比": ("cards",),
    "多栏裁定": ("left", "right"),
    "比例柱": ("bars",),
    "步骤卡": ("steps",),
    "话术拆解": ("rows",),
    "情境卡": ("chips",),
    "分支卡": ("cards",),
}

DATA_ATTRS = (
    "data-visual-id",
    "data-visual-type",
    "data-visual-title",
    "data-visual-relation",
    "data-visual-source",
)

# 数值型单元格（用于账本铭牌识别）
_NUM_RE = re.compile(
    r"^[¥￥$]?\s*-?[\d,]+(?:\.\d+)?\s*(?:%|％|万|亿|元|人|家|天|个月|年|月|倍|次|台|件|家|元)?$"
)

# 时间标记：2024年 / 2024 年 / 29岁
_TIME_RE = re.compile(r"(\d{4}\s*年|\d{1,3}\s*岁)")

# 注意：必须用**非捕获**分组 —— `re.split` 带捕获组会把分隔符本身也切出来（箭头变成"步骤"）
_ARROW_RE = re.compile(r"(?:→|->|=>|⇒|➜|➡)")

_STOP_PUNCT = "，。、；：,.;:!?！？)）」》"


def esc(text: str) -> str:
    """HTML 属性/文本转义（引号也要转，否则属性会断；换行转 &#10;）。

    v4.32 修复：`html.escape` **不处理换行** ⇒ 跨行溯源句会让 `<figure>` 标签断行
    ⇒ `markdown_to_html.collect_raw_block` 遇标签内空行即放弃透传
    ⇒ 整个图块被 HTML 转义（由 `verify_html` 第 25 项兜住，但发现得太晚）。
    属性值里的换行转成 `&#10;` 后，标签始终单行闭合。
    """
    s = html.escape(str(text), quote=True)
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    return s.replace("\n", "&#10;")


def slugify(text: str) -> str:
    s = re.sub(r"\s+", "-", str(text).strip())
    s = re.sub(r"[^\w\u4e00-\u9fff\-]+", "", s)
    return s or "fig"


def _wrap(text: str, width: int = 12, max_lines: int = 3) -> list[str]:
    """中文友好的折行：优先在标点后断，其次按字数硬断。"""
    text = str(text).strip()
    if not text:
        return []
    lines: list[str] = []
    cur = ""
    for ch in text:
        cur += ch
        if len(cur) >= width and ch in _STOP_PUNCT:
            lines.append(cur)
            cur = ""
            continue
        if len(cur) >= width + 2:
            lines.append(cur)
            cur = ""
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: width + 1] + "…"
    return lines


def _is_numberish(cell: str) -> bool:
    c = cell.strip().replace(" ", "")
    if not c:
        return False
    return bool(_NUM_RE.match(c))


# ---------------------------------------------------------------------------
# SVG 渲染实现
# ---------------------------------------------------------------------------


def _svg_open(viewbox: str, label: str) -> str:
    return (
        f'<svg class="figsvg" viewBox="{viewbox}" role="img" '
        f'aria-label="{esc(label)}" xmlns="http://www.w3.org/2000/svg">'
    )


def svg_timeline(spec: dict) -> str:
    """时间线：横向轴 + 节点，交错标签。"""
    nodes = spec["data"]["nodes"]
    n = len(nodes)
    width = 900
    pad = 80
    axis_y = 92
    span = (width - 2 * pad) / max(1, n - 1)
    label_lines = max((len(_wrap(nd.get("label", ""), 12)) for nd in nodes), default=1)
    height = axis_y + 26 + label_lines * 22 + 16

    out = [_svg_open(f"0 0 {width} {height}", spec.get("title", "时间线"))]
    out.append(
        f'<line x1="{pad - 40}" y1="{axis_y}" x2="{width - pad + 40}" y2="{axis_y}" '
        f'stroke="#c3d0e0" stroke-width="3"/>'
    )
    for i, node in enumerate(nodes):
        x = pad + i * span
        out.append(f'<circle cx="{x:.1f}" cy="{axis_y}" r="9" fill="#1a4480"/>')
        out.append(
            f'<text x="{x:.1f}" y="{axis_y - 26}" text-anchor="middle" '
            f'font-size="19" font-weight="700" fill="#003070">{esc(node.get("time", ""))}</text>'
        )
        for j, ln in enumerate(_wrap(node.get("label", ""), 12)):
            out.append(
                f'<text x="{x:.1f}" y="{axis_y + 32 + j * 22}" text-anchor="middle" '
                f'font-size="15" fill="#333">{esc(ln)}</text>'
            )
    out.append("</svg>")
    return "".join(out)


def svg_flow(spec: dict) -> str:
    """流程：横向箭头链，超过 4 步折成多行。"""
    steps = spec["data"]["steps"]
    per_row = 4 if len(steps) > 4 else max(1, len(steps))
    rows = [steps[i : i + per_row] for i in range(0, len(steps), per_row)]

    box_w, box_h, gap = 172, 78, 46
    width = per_row * box_w + (per_row - 1) * gap + 40
    row_h = box_h + 46
    height = len(rows) * row_h + 16

    out = [_svg_open(f"0 0 {width} {height}", spec.get("title", "流程"))]
    # v4.32：**先画连线、再画框** —— 连线必须压在框的后面（z-order 靠后 = 视觉在下），
    # 否则箭头线会盖住框边与框内文字。
    for r, row in enumerate(rows):
        y = 14 + r * row_h
        for c, step in enumerate(row):
            if c < len(row) - 1:
                x = 20 + c * (box_w + gap)
                ax = x + box_w
                out.append(
                    f'<path d="M{ax + 6} {y + box_h / 2:.1f} L{ax + gap - 10} {y + box_h / 2:.1f}" '
                    f'stroke="#1a4480" stroke-width="2.5" marker-end="url(#ldpArrow)"/>'
                )
    for r, row in enumerate(rows):
        y = 14 + r * row_h
        for c, step in enumerate(row):
            x = 20 + c * (box_w + gap)
            out.append(
                f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="10" '
                f'fill="#f4f8fd" stroke="#9fb6d0" stroke-width="1.5"/>'
            )
            label = step.get("label", "") if isinstance(step, dict) else str(step)
            hint = step.get("hint", "") if isinstance(step, dict) else ""
            for j, ln in enumerate(_wrap(label, 9, max_lines=2)):
                out.append(
                    f'<text x="{x + box_w / 2:.1f}" y="{y + 30 + j * 21}" text-anchor="middle" '
                    f'font-size="15" font-weight="600" fill="#003070">{esc(ln)}</text>'
                )
            if hint:
                for j, ln in enumerate(_wrap(hint, 14, max_lines=1)):
                    out.append(
                        f'<text x="{x + box_w / 2:.1f}" y="{y + box_h - 14}" text-anchor="middle" '
                        f'font-size="12" fill="#6b7c90">{esc(ln)}</text>'
                    )
    out.insert(
        1,
        '<defs><marker id="ldpArrow" markerWidth="9" markerHeight="9" refX="7" refY="4.5" '
        'orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="#1a4480"/></marker></defs>',
    )
    out.append("</svg>")
    return "".join(out)


def svg_mechanism(spec: dict) -> str:
    """关系机制：节点-连线图（单排布局，连线带关系标签）。"""
    nodes = spec["data"]["nodes"]
    edges = spec["data"]["edges"]
    n = max(1, len(nodes))
    width = 900
    pad = 110
    span = (width - 2 * pad) / max(1, n - 1)
    cy = 96
    height = 190

    out = [_svg_open(f"0 0 {width} {height}", spec.get("title", "关系机制"))]
    pos = {}
    node_parts: list[str] = []
    for i, nd in enumerate(nodes):
        x = pad + i * span
        pos[nd.get("id", str(i))] = x
        w = 118
        node_parts.append(
            f'<rect x="{x - w / 2:.1f}" y="{cy - 26}" width="{w}" height="52" rx="10" '
            f'fill="#eef4fb" stroke="#7f9dc4" stroke-width="1.5"/>'
        )
        for j, ln in enumerate(_wrap(nd.get("label", ""), 8, max_lines=2)):
            node_parts.append(
                f'<text x="{x:.1f}" y="{cy - 2 + j * 19}" text-anchor="middle" '
                f'font-size="14" font-weight="600" fill="#003070">{esc(ln)}</text>'
            )
    # v4.32：**连线先画、节点后画** —— 连线压在节点框后面，不盖住框与框内文字。
    edge_parts: list[str] = []
    for edge in edges:
        try:
            a, b = edge[0], edge[1]
            label = edge[2] if len(edge) > 2 else ""
        except Exception:
            continue
        if a not in pos or b not in pos:
            continue
        x1, x2 = pos[a], pos[b]
        if x2 < x1:
            x1, x2 = x2, x1
        y1 = cy
        mid = (x1 + x2) / 2
        edge_parts.append(
            f'<path d="M{x1 + 60:.1f} {y1} L{x2 - 60:.1f} {y1}" stroke="#1a4480" '
            f'stroke-width="2" marker-end="url(#ldpArrow2)"/>'
        )
        if label:
            for j, ln in enumerate(_wrap(label, 10, max_lines=1)):
                edge_parts.append(
                    f'<text x="{mid:.1f}" y="{y1 - 16 - j * 18}" text-anchor="middle" '
                    f'font-size="12" fill="#5a6b7f">{esc(ln)}</text>'
                )
    out.extend(edge_parts)
    out.extend(node_parts)
    out.insert(
        1,
        '<defs><marker id="ldpArrow2" markerWidth="9" markerHeight="9" refX="7" refY="4.5" '
        'orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="#1a4480"/></marker></defs>',
    )
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------------------
# HTML 渲染实现
# ---------------------------------------------------------------------------


def html_compare(spec: dict) -> str:
    """对照：左右两栏卡片。"""
    left = spec["data"]["left"]
    right = spec["data"]["right"]
    parts = ['<div class="fig-two">']
    for side in (left, right):
        parts.append("<div>")
        title = side.get("title", "")
        if title:
            parts.append(f"<h4>{esc(title)}</h4>")
        for item in side.get("items", []):
            parts.append(f'<div class="it">{esc(item)}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_ledger(spec: dict) -> str:
    """账本铭牌：数字为王的指标卡阵列。"""
    plaques = spec["data"]["plaques"]
    parts = ['<div class="fig-ledger">']
    for p in plaques:
        parts.append('<div class="fig-plaque">')
        if p.get("value"):
            parts.append(f'<div class="v">{esc(p["value"])}</div>')
        if p.get("label"):
            parts.append(f'<div class="l">{esc(p["label"])}</div>')
        if p.get("note"):
            parts.append(f'<div class="n">{esc(p["note"])}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_layers(spec: dict) -> str:
    """分层架构：自上而下的层条。"""
    layers = spec["data"]["layers"]
    parts = ['<div class="fig-layers">']
    for layer in layers:
        parts.append('<div class="fig-layer">')
        if layer.get("name"):
            parts.append(f'<div class="nm">{esc(layer["name"])}</div>')
        items = layer.get("items", [])
        if items:
            parts.append(f'<div class="it">{esc(" · ".join(items))}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_narrative(spec: dict) -> str:
    """叙事块：引述卡 + 归属 + 要点。"""
    d = spec["data"]
    parts = ['<div class="fig-narrative">']
    parts.append(f'<div class="qt">{esc(d.get("quote", ""))}</div>')
    if d.get("attribution"):
        parts.append(f'<div class="at">— {esc(d["attribution"])}</div>')
    if d.get("point"):
        parts.append(f'<div class="pt">{esc(d["point"])}</div>')
    parts.append("</div>")
    return "".join(parts)


def html_pace(spec: dict) -> str:
    """配速条：分段横向进度条 + 「为什么」清单。"""
    d = spec["data"]
    parts = ['<div class="fig-pace">']
    for seg in d.get("segments", []):
        tone = seg.get("tone", "")
        cls = "fig-pace-seg" + (f" {tone}" if tone in ("hot", "warm") else "")
        parts.append(
            f'<div class="{cls}"><span class="sv">{esc(seg.get("value", ""))}</span>'
            f'<span class="sl">{esc(seg.get("label", ""))}</span></div>'
        )
    parts.append("</div>")
    reasons = d.get("reasons") or []
    if reasons:
        parts.append('<ul class="fig-pace-why">')
        for r in reasons:
            parts.append(f"<li>{esc(r)}</li>")
        parts.append("</ul>")
    return "".join(parts)


def html_para(spec: dict) -> str:
    """并置对比：2–3 张并列指标卡，卡间 VS 分隔。"""
    cards = spec["data"]["cards"]
    parts = ['<div class="fig-para">']
    for i, c in enumerate(cards):
        if i:
            parts.append('<div class="fig-para-vs">VS</div>')
        tone = c.get("tone", "")
        cls = "fig-para-card" + (f" {tone}" if tone in ("good", "bad") else "")
        parts.append(
            f'<div class="{cls}"><div class="pa">{esc(c.get("label", ""))}</div>'
            f'<div class="pb">{esc(c.get("value", ""))}</div>'
            f'<div class="pn">{esc(c.get("note", ""))}</div></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def html_ms(spec: dict) -> str:
    """多栏裁定：左右两栏（标签 + 条目 + 裁定），中间箭头。"""
    left = spec["data"]["left"]
    right = spec["data"]["right"]
    parts = ['<div class="fig-ms">']
    for side in (left, right):
        cls = "fig-ms-col" + (" new" if side.get("new") else "")
        parts.append(f'<div class="{cls}">')
        if side.get("tag"):
            parts.append(f'<div class="fig-ms-tag">{esc(side["tag"])}</div>')
        items = side.get("items", [])
        if items:
            parts.append("<ul>")
            for it in items:
                parts.append(f"<li>{esc(it)}</li>")
            parts.append("</ul>")
        verdict = side.get("verdict")
        if verdict:
            if isinstance(verdict, dict):
                vtext = verdict.get("text", "")
                vtone = verdict.get("tone", "")
            else:
                vtext, vtone = str(verdict), ""
            vcls = "fig-ms-verdict" + (f" {vtone}" if vtone in ("good", "bad") else "")
            parts.append(f'<div class="{vcls}">{esc(vtext)}</div>')
        parts.append("</div>")
        if side is left:
            parts.append('<div class="fig-ms-arrow">→</div>')
    parts.append("</div>")
    return "".join(parts)


def html_cbar(spec: dict) -> str:
    """比例柱：2–5 根竖柱（low/mid/high 三档高度）。"""
    bars = spec["data"]["bars"]
    parts = ['<div class="fig-cbars">']
    for b in bars:
        level = b.get("level", "")
        cls = "fig-cbar" + (f" {level}" if level in ("low", "mid", "high") else "")
        parts.append(
            f"<div><div class=\"{cls}\"></div>"
            f'<div class="fig-cbar-val">{esc(b.get("value", ""))}</div>'
            f'<div class="fig-cbar-lbl">{esc(b.get("label", ""))}</div></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def html_steps(spec: dict) -> str:
    """步骤卡：编号圆点 + 标题 + 说明。"""
    steps = spec["data"]["steps"]
    parts = ['<ol class="fig-steps">']
    for s in steps:
        title = s.get("title", "")
        detail = s.get("detail", "")
        inner = f'<span class="st">{esc(title)}</span>' if title else ""
        if detail:
            inner += (f'<br><span class="sd">{esc(detail)}</span>' if inner else
                      f'<span class="sd">{esc(detail)}</span>')
        parts.append(f"<li>{inner}</li>")
    parts.append("</ol>")
    return "".join(parts)


def html_rev(spec: dict) -> str:
    """话术拆解：原话 → 真实含义。"""
    rows = spec["data"]["rows"]
    parts = ['<div class="fig-rev">']
    for r in rows:
        parts.append('<div class="fig-rev-row">')
        if r.get("said"):
            parts.append(f'<div class="fig-rev-lit">{esc(r["said"])}</div>')
        if r.get("truth"):
            parts.append('<div class="fig-rev-arrow">真实含义</div>')
            parts.append(f'<div class="fig-rev-true">{esc(r["truth"])}</div>')
        if r.get("note"):
            parts.append(f'<div class="fig-rev-true">{esc(r["note"])}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_ctx(spec: dict) -> str:
    """情境卡：小标签卡（可高亮其一）。"""
    chips = spec["data"]["chips"]
    parts = ['<div class="fig-ctx">']
    for c in chips:
        cls = "fig-ctx-chip" + (" hi" if c.get("highlight") else "")
        parts.append(
            f'<div class="{cls}"><span class="cl">{esc(c.get("label", ""))}</span>'
            f'{esc(c.get("text", ""))}</div>'
        )
    parts.append("</div>")
    return "".join(parts)


def html_br(spec: dict) -> str:
    """分支卡：卡片 + 描述 + 判定标签（ok/no）。"""
    cards = spec["data"]["cards"]
    parts = ['<div class="fig-br">']
    for c in cards:
        parts.append('<div class="fig-br-card">')
        if c.get("title"):
            parts.append(f'<div class="fig-br-h">{esc(c["title"])}</div>')
        if c.get("desc"):
            parts.append(f'<div class="fig-br-d">{esc(c["desc"])}</div>')
        if c.get("tag"):
            tone = c.get("tone", "")
            cls = "fig-br-tag" + (f" {tone}" if tone in ("ok", "no") else "")
            parts.append(f'<span class="{cls}">{esc(c["tag"])}</span>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


BUILDERS = {
    "时间线": svg_timeline,
    "流程": svg_flow,
    "关系机制": svg_mechanism,
    "对照": html_compare,
    "账本铭牌": html_ledger,
    "分层架构": html_layers,
    "叙事块": html_narrative,
    "配速条": html_pace,
    "并置对比": html_para,
    "多栏裁定": html_ms,
    "比例柱": html_cbar,
    "步骤卡": html_steps,
    "话术拆解": html_rev,
    "情境卡": html_ctx,
    "分支卡": html_br,
}


# ---------------------------------------------------------------------------
# figure 装配
# ---------------------------------------------------------------------------


def validate_spec(spec: dict) -> str:
    """返回空串表示合法，否则返回错误原因。"""
    for attr in DATA_ATTRS:
        if not spec.get(attr):
            return f"missing {attr}"
    ftype = spec.get("data-visual-type")
    if ftype not in FIG_TYPES:
        return f"unknown type: {ftype}"
    data = spec.get("data") or {}
    for key in REQUIRED_DATA[ftype]:
        if key not in data:
            return f"missing data.{key}"
    if ftype == "时间线" and len(data["nodes"]) < 3:
        return "timeline needs >= 3 nodes"
    if ftype == "对照":
        if len(data["left"].get("items", [])) < 2 or len(data["right"].get("items", [])) < 2:
            return "compare needs >= 2 items per side"
    if ftype == "流程" and len(data["steps"]) < 3:
        return "flow needs >= 3 steps"
    if ftype == "账本铭牌" and len(data["plaques"]) < 3:
        return "ledger needs >= 3 plaques"
    if ftype == "分层架构" and len(data["layers"]) < 3:
        return "layers needs >= 3 layers"
    if ftype == "关系机制":
        if len(data["nodes"]) < 2 or not data["edges"]:
            return "mechanism needs >= 2 nodes and >= 1 edge"
    if ftype == "叙事块" and not data["quote"].strip():
        return "narrative needs a quote"
    # v4.33 新增 8 族的最小规模门槛
    if ftype == "配速条" and len(data["segments"]) < 2:
        return "pace needs >= 2 segments"
    if ftype == "并置对比" and len(data["cards"]) < 2:
        return "para needs >= 2 cards"
    if ftype == "多栏裁定":
        if not data["left"].get("items") or not data["right"].get("items"):
            return "ms needs items on both sides"
    if ftype == "比例柱" and len(data["bars"]) < 2:
        return "cbar needs >= 2 bars"
    if ftype == "步骤卡" and len(data["steps"]) < 3:
        return "steps needs >= 3 steps"
    if ftype == "话术拆解":
        if not data["rows"] or not any(r.get("said") for r in data["rows"]):
            return "rev needs >= 1 row with 'said'"
    if ftype == "情境卡" and len(data["chips"]) < 2:
        return "ctx needs >= 2 chips"
    if ftype == "分支卡" and len(data["cards"]) < 2:
        return "br needs >= 2 cards"
    return ""


def render_figure(spec: dict) -> str:
    """装配成完整的 <figure> 块（单行式可解析，块内无空行）。"""
    ftype = spec["data-visual-type"]
    builder = BUILDERS[ftype]
    inner = builder(spec)
    uid = slugify(spec["data-visual-id"])
    inner = re.sub(r"ldpArrow2\b", f"ldpArrow2-{uid}", inner)
    inner = re.sub(r"ldpArrow\b", f"ldpArrow-{uid}", inner)
    attrs = " ".join(f'{a}="{esc(spec[a])}"' for a in DATA_ATTRS)
    note = spec.get("note") or spec.get("data-visual-relation") or spec.get("data-visual-title")
    return (
        f'<figure class="figbox" {attrs}>'
        f"{inner}"
        f'<figcaption class="fig-note">{esc(note)}</figcaption>'
        f"</figure>"
    )


# ---------------------------------------------------------------------------
# 自动发现
# ---------------------------------------------------------------------------


def _parse_table(block: list[str]) -> tuple[list[str], list[list[str]]]:
    """解析表格块，返回 (表头, 数据行)。

    兼容两种情况：
    - 标准 Markdown（含 `|---|---|` 分隔行）→ 分隔行剔除，首行为表头；
    - OCR / 净化后的裸表（无分隔行）→ 首行也当数据行，表头留空。
    """
    rows = []
    for line in block:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows.append(cells)
    if len(rows) >= 2 and all(set(c.replace(":", "").strip()) <= set("- ") and c for c in rows[1]):
        return rows[0], rows[2:]
    return [], rows


def _detect_from_table(block: list[str], index: int) -> dict | None:
    header, body = _parse_table(block)
    if len(body) < 3:
        return None
    cols = max(len(r) for r in body)
    # 溯源取「第一行数据行」；裸表（无表头）则跳过首行
    src_idx = len(block) - len(body) + (0 if header else 1)
    source = block[src_idx].strip()

    # 账本铭牌：某一列全是数值
    num_col = -1
    for ci in range(cols):
        vals = [r[ci] for r in body if ci < len(r)]
        if len(vals) >= 3 and sum(1 for v in vals if _is_numberish(v)) / len(vals) >= 0.6:
            num_col = ci
            break
    if num_col >= 0:
        plaques = []
        for r in body:
            if num_col >= len(r) or not r[num_col].strip():
                continue
            plaques.append(
                {
                    "value": r[num_col],
                    "label": header[num_col] if num_col < len(header) else "",
                    "note": r[0] if r and r[0] else "",
                }
            )
        if len(plaques) >= 3:
            return {
                "data-visual-type": "账本铭牌",
                "data-visual-title": (
                    header[num_col] if num_col < len(header) else "关键指标"
                ),
                "data-visual-relation": "关键指标一览",
                "data-visual-source": source,
                "data": {"plaques": plaques},
                "_anchor": index,
            }

    # 分层架构：首列都是短标签，行数 >=3，列数 >=3
    if cols >= 3:
        names = [r[0] for r in body if r and r[0]]
        if len(names) == len(body) and all(len(n) <= 8 for n in names):
            layers = [
                {"name": r[0], "items": [c for c in r[1:] if c.strip()]}
                for r in body
                if r and r[0]
            ]
            if len(layers) >= 3:
                return {
                    "data-visual-type": "分层架构",
                    "data-visual-title": header[0] if header else "结构分层",
                    "data-visual-relation": "结构分层一览",
                    "data-visual-source": source,
                    "data": {"layers": layers},
                    "_anchor": index,
                }

    # 对照：两列
    if cols == 2:
        left_items = [r[0] for r in body if r and r[0].strip()]
        right_items = [r[1] for r in body if len(r) > 1 and r[1].strip()]
        if len(left_items) >= 2 and len(right_items) >= 2:
            return {
                "data-visual-type": "对照",
                "data-visual-title": header[0] if header else "对照",
                "data-visual-relation": "左右对照",
                "data-visual-source": source,
                "data": {
                    "left": {"title": header[0] if header else "", "items": left_items},
                    "right": {
                        "title": header[1] if len(header) > 1 else "",
                        "items": right_items,
                    },
                },
                "_anchor": index,
            }
    return None


def _detect_from_list(block: list[str], index: int) -> dict | None:
    items: list[str] = []
    for line in block:
        m = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if not m:
            return None
        items.append(m.group(1).strip())
    if len(items) < 3:
        return None
    # 全部含箭头 ⇒ 流程图（v4.28 旧行为）
    if all(_ARROW_RE.search(it) for it in items):
        steps: list[str] = []
        for body in items:
            steps.extend([p.strip() for p in _ARROW_RE.split(body) if p.strip()])
        if len(steps) >= 3:
            return {
                "data-visual-type": "流程",
                "data-visual-title": "流程",
                "data-visual-relation": " -> ".join(steps[:5]),
                "data-visual-source": block[0].strip(),
                "data": {"steps": [{"label": s} for s in steps]},
                "_anchor": index,
            }
    # v4.33：无箭头 ⇒ 步骤卡（标题：说明 / 标题——说明）
    cards = []
    for body in items:
        title, detail = body, ""
        m2 = re.match(r"^(.{2,24}?)\s*[：:]\s*(.+)$", body)
        if m2:
            title, detail = m2.group(1).strip(), m2.group(2).strip()
        else:
            m3 = re.match(r"^(.{2,24}?)\s*——\s*(.+)$", body)
            if m3:
                title, detail = m3.group(1).strip(), m3.group(2).strip()
        cards.append({"title": title[:40], "detail": detail[:90]})
    return {
        "data-visual-type": "步骤卡",
        "data-visual-title": "步骤",
        "data-visual-relation": " / ".join(c["title"] for c in cards[:5]),
        "data-visual-source": block[0].strip(),
        "data": {"steps": cards},
        "_anchor": index,
    }


def _detect_from_bullets(block: list[str], index: int) -> dict | None:
    """v4.33：无序列表「标签：说明」⇒ 情境卡。"""
    chips = []
    for line in block:
        m = re.match(r"^\s*[-*+]\s+(.*)$", line)
        if not m:
            return None
        body = m.group(1).strip()
        m2 = re.match(r"^([^：:]{2,16})\s*[：:]\s*(.+)$", body)
        if not m2:
            return None
        chips.append({"label": m2.group(1).strip(), "text": m2.group(2).strip()[:70]})
    if len(chips) < 3:
        return None
    return {
        "data-visual-type": "情境卡",
        "data-visual-title": "情境",
        "data-visual-relation": " / ".join(c["label"] for c in chips[:5]),
        "data-visual-source": block[0].strip(),
        "data": {"chips": chips},
        "_anchor": index,
    }


def _detect_from_paragraph(text: str, index: int) -> dict | None:
    marks = list(_TIME_RE.finditer(text))
    if len(marks) < 3:
        return None
    nodes = []
    for i, m in enumerate(marks):
        start = m.end()
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        label = text[start:end].strip(" 　，,。.、;；：:")
        if not label:
            continue
        nodes.append({"time": m.group(1).replace(" ", ""), "label": label[:36]})
    if len(nodes) < 3:
        return None
    sentence = text.split("。")[0].strip()
    if len(sentence) < 8:
        sentence = text.strip()[:60]
    return {
        "data-visual-type": "时间线",
        "data-visual-title": "时间线",
        "data-visual-relation": " -> ".join(n["time"] for n in nodes),
        "data-visual-source": sentence,
        "data": {"nodes": nodes},
        "_anchor": index,
    }


def detect_candidates(md: str) -> list[dict]:
    """扫描 Markdown，返回图元候选（按出现顺序）。"""
    lines = md.splitlines()
    out: list[dict] = []
    i = 0
    para_start = None
    para_buf: list[str] = []

    def flush_para(end_idx: int) -> None:
        nonlocal para_start, para_buf
        if para_start is not None and para_buf:
            text = " ".join(x.strip() for x in para_buf).strip()
            spec = _detect_from_paragraph(text, para_start)
            if spec:
                out.append(spec)
        para_start = None
        para_buf = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("|"):
            flush_para(i)
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            spec = _detect_from_table(lines[i:j], i)
            if spec:
                out.append(spec)
            i = j
            continue
        if re.match(r"^\s*\d+\.\s+", line):
            flush_para(i)
            j = i
            while j < len(lines) and re.match(r"^\s*\d+\.\s+", lines[j]):
                j += 1
            spec = _detect_from_list(lines[i:j], i)
            if spec:
                out.append(spec)
            i = j
            continue
        if re.match(r"^\s*[-*+]\s+", line):
            flush_para(i)
            j = i
            while j < len(lines) and re.match(r"^\s*[-*+]\s+", lines[j]):
                j += 1
            spec = _detect_from_bullets(lines[i:j], i)
            if spec:
                out.append(spec)
            i = j
            continue
        if (
            not stripped
            or stripped.startswith("#")
            or stripped.startswith(">")
            or stripped.startswith("```")
            or stripped.startswith("!")
            or re.match(r"^\s*[-*+]\s+", line)
        ):
            flush_para(i)
            i += 1
            continue
        if para_start is None:
            para_start = i
        para_buf.append(line)
        i += 1
    flush_para(len(lines))
    out.sort(key=lambda s: s["_anchor"])
    for spec in out:
        spec["_auto"] = True
    return out


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


def _dedupe_ids(specs: list[dict]) -> list[dict]:
    seen: dict[str, int] = {}
    for spec in specs:
        base = slugify(spec.get("data-visual-id") or spec.get("data-visual-title") or "fig")
        n = seen.get(base, 0)
        seen[base] = n + 1
        spec["data-visual-id"] = base if n == 0 else f"{base}-{n + 1}"
    return specs


def _fill_defaults(spec: dict) -> dict:
    """补齐自动发现路径缺失的元数据（显式 --spec 路径不受影响）。"""
    ftype = spec.get("data-visual-type", "")
    if not spec.get("data-visual-title"):
        spec["data-visual-title"] = ftype
    if not spec.get("data-visual-relation"):
        spec["data-visual-relation"] = spec.get("data-visual-title", "")
    if not spec.get("data-visual-id"):
        base = slugify(spec.get("data-visual-title") or ftype or "fig")
        spec["data-visual-id"] = f"{slugify(ftype)}-{base}" if ftype else base
    return spec


def _source_in_md(source: str, md: str) -> bool:
    return bool(source) and source in md


def _block_end(lines: list[str], start: int) -> int:
    """返回锚点所在块结束后的行号（不含）。

    表格 / 有序列表 / 段落三种块；段落边界与 detect_candidates 的判定保持一致。
    """
    line = lines[start]
    if line.strip().startswith("|"):
        j = start
        while j < len(lines) and lines[j].strip().startswith("|"):
            j += 1
        return j
    if re.match(r"^\s*\d+\.\s+", line):
        j = start
        while j < len(lines) and re.match(r"^\s*\d+\.\s+", lines[j]):
            j += 1
        return j
    if re.match(r"^\s*[-*+]\s+", line):
        j = start
        while j < len(lines) and re.match(r"^\s*[-*+]\s+", lines[j]):
            j += 1
        return j
    j = start
    while j < len(lines):
        s = lines[j].strip()
        if (
            not s
            or s.startswith("#")
            or s.startswith(">")
            or s.startswith("```")
            or s.startswith("!")
            or s.startswith("|")
            or re.match(r"^\s*[-*+]\s+", lines[j])
            or re.match(r"^\s*\d+\.\s+", lines[j])
        ):
            break
        j += 1
    return j


def build_output(md: str, specs: list[dict], replace: bool) -> tuple[str, list[dict]]:
    """把图元块插入到源块**之后**（replace=True 则替换整个源块）。

    两种锚定模式：
      · 自动发现（``_auto``）⇒ 锚点 = 块首，插入在整块之后 / 替换整块。
      · 显式 ``--spec`` ⇒ 锚点 = 源句所在行，插入在该行之后；
        正文默认保留（仅当整行内容与源句完全一致且开了 ``--replace`` 时才移除），
        这样同一段里的多个图元不会互相吞掉。
    """
    lines = md.splitlines()
    report: list[dict] = []
    out: list[str] = []
    by_anchor: dict[int, list[dict]] = {}
    for spec in specs:
        anchor = spec.get("_anchor")
        if anchor is None:
            report.append(
                {
                    "id": spec.get("data-visual-id", ""),
                    "status": "SKIP_NO_ANCHOR",
                }
            )
            continue
        by_anchor.setdefault(anchor, []).append(spec)

    idx = 0
    while idx < len(lines):
        specs_here = by_anchor.get(idx)
        if specs_here:
            if any(s.get("_auto") for s in specs_here):
                end = _block_end(lines, idx)
                if not replace:
                    for k in range(idx, end):
                        out.append(lines[k])
                for spec in specs_here:
                    out.append(render_figure(spec))
                    report.append({"id": spec["data-visual-id"], "status": "OK"})
                idx = end
                continue
            for spec in specs_here:
                src = str(spec.get("data-visual-source", "")).strip()
                if not (replace and lines[idx].strip() == src):
                    out.append(lines[idx])
                out.append(render_figure(spec))
                report.append({"id": spec["data-visual-id"], "status": "OK"})
            idx += 1
            continue
        out.append(lines[idx])
        idx += 1
    return "\n".join(out) + "\n", report


def load_spec_file(path: Path, md: str) -> list[dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw["figures"] if isinstance(raw, dict) else raw
    md_lines = md.splitlines()
    specs = []
    for item in items:
        spec = {
            "data-visual-id": item.get("id", ""),
            "data-visual-type": item.get("type", ""),
            "data-visual-title": item.get("title", ""),
            "data-visual-relation": item.get("relation", ""),
            "data-visual-source": item.get("source", ""),
            "data": item.get("data", {}),
            "note": item.get("note", ""),
        }
        anchor = item.get("anchor")
        if anchor:
            for i, line in enumerate(md_lines):
                if line.strip().lstrip("#").strip() == str(anchor).strip():
                    spec["_anchor"] = i
                    break
        if "_anchor" not in spec:
            # 回退：按 source 逐字子串定位所在行；定位不到 ⇒ 标记为无锚点
            source = spec["data-visual-source"]
            pos = md.find(source) if source else -1
            if pos >= 0:
                spec["_anchor"] = md[:pos].count("\n")
            else:
                spec["_anchor"] = None
        specs.append(spec)
    return specs


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--spec", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--max-figures", type=int, default=12)
    args = ap.parse_args(argv[1:])

    src = Path(args.input)
    if not src.exists():
        print(f"[ERROR] input not found: {src}", file=sys.stderr)
        return 2
    md = src.read_text(encoding="utf-8")

    if args.spec:
        specs = load_spec_file(Path(args.spec), md)
    else:
        specs = detect_candidates(md)

    accepted_raw: list[dict] = []
    rejected: list[dict] = []
    for spec in specs:
        _fill_defaults(spec)
        err = validate_spec(spec)
        if err:
            rejected.append({"id": spec.get("data-visual-id", "?"), "reason": err})
            continue
        if not _source_in_md(spec["data-visual-source"], md):
            rejected.append(
                {
                    "id": spec.get("data-visual-id", "?"),
                    "reason": "data-visual-source is not a verbatim substring of input",
                }
            )
            continue
        accepted_raw.append(spec)

    accepted = _dedupe_ids(accepted_raw)[: args.max_figures]
    for spec in accepted_raw[args.max_figures :]:
        rejected.append(
            {
                "id": spec["data-visual-id"],
                "reason": f"exceeds --max-figures ({args.max_figures})",
            }
        )

    out_md, placed = build_output(md, accepted, args.replace)
    dst = Path(args.output)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out_md, encoding="utf-8", newline="\n")

    if args.report:
        rep = ["# render_figures 报告", "", f"- 输入：`{src}`", f"- 输出：`{dst}`", ""]
        rep.append(f"## 采纳（{len(placed)}）")
        rep.append("")
        for item in placed:
            rep.append(f"- `{item['id']}` — OK")
        rep.append("")
        rep.append(f"## 拒绝（{len(rejected)}）")
        rep.append("")
        for item in rejected:
            rep.append(f"- `{item['id']}` — {item['reason']}")
        Path(args.report).write_text("\n".join(rep) + "\n", encoding="utf-8", newline="\n")

    print(f"[OK] figures={len(placed)} rejected={len(rejected)} -> {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
