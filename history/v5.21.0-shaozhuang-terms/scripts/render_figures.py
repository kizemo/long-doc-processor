#!/usr/bin/env python3
"""render_figures.py — v4.28 P1：把 Markdown 的结构化内容提升为图元（figure blocks）。

Usage:
    python render_figures.py <input.md> <output.md> [--spec <spec.json>]
                             [--report <report.md>] [--replace] [--max-figures N]
                             [--min-figures-per-800-chars P]

两种输入模式：
  1. 自动发现（默认）：扫描 Markdown 里的表格 / 有序列表 / 无序列表 / 引用块 / 段落，
     按「宁缺毋滥」规则提升为图元（对照 / 账本铭牌 / 分层架构 / 流程 / 时间线 /
     叙事块 / 步骤卡 / 情境卡 …）；
  2. 显式契约（--spec）：按 references/figure-grammar.md 的 JSON 契约渲染
     关系机制 / 叙事块 / 交互 等全族。

密度下限（v4.33 · P2-2）：
  `--min-figures-per-800-chars P`（默认 800）——正文 N 字 ⇒ 图元数下限 ceil(N / P)。
  达不到时**如实报告缺口**，绝不放宽溯源标准凑数；「补密度」只走**提高命中率**一条路。

硬约束：
  - `data-visual-source` 必须是源 Markdown 的**逐字子串**，匹配不上就**不出图**；
  - 每个图元必须带齐 5 个 data-visual-* 属性 + 一条图注（figcaption）；
  - 交互族零脚本：只做纯 CSS 能做到的形态（无 <script> / 无 on*= / 无 javascript:）；
  - 族没有 builder 时**跳过并写报告**，不抛异常、不中断整篇渲染（P4-1）。

输出是 Markdown（figure 块以原始 HTML 形式插入），再交给 markdown_to_html.py 渲染。
"""
from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
from pathlib import Path

try:  # v5.7：图注去过程化策略 + 版式几何估算（与 check_visual_diversity V19/V20 共用）
    from fig_note_policy import note_problems
    from fig_layout_geom import boxes_overlap, estimate_text_width, text_bbox, wrap_by_px
except ImportError:  # 作为包被导入时（tests 走 scripts.xxx）
    from scripts.fig_note_policy import note_problems
    from scripts.fig_layout_geom import boxes_overlap, estimate_text_width, text_bbox, wrap_by_px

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
    # v4.34 P3 新增 8 族（版式补齐 · gap-matrix G-11/12/13/14/15/17/18/19）
    "阶梯递进",
    "闭环流程",
    "汇流机制",
    "辐射拓扑",
    "卡片矩阵",
    "实比柱",
    "上下文块",
    "路径链",
    # v5.11 新增 1 族（全文版头部「全文要点总览」信息图；不占图号）
    "总览",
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
    # v4.34 P3 新增 8 族
    "阶梯递进": ("steps",),
    "闭环流程": ("nodes", "edges"),
    "汇流机制": ("nodes", "edges"),
    "辐射拓扑": ("center", "spokes"),
    "卡片矩阵": ("cards",),
    "实比柱": ("bars",),
    "上下文块": ("blocks",),
    "路径链": ("path",),
    # v5.11：总览（聚合图元：四层结构，data 里带 thesis / metrics / items / path）
    "总览": ("thesis", "metrics", "items", "path"),
}

DATA_ATTRS = (
    "data-visual-id",
    "data-visual-type",
    "data-visual-title",
    "data-visual-relation",
    "data-visual-source",
)

# ---------------------------------------------------------------------------
# 契约 v2（P9 图示表达力 v5.1 · W1 生成侧）
# ---------------------------------------------------------------------------
#
# shape 字段格式固定为「族名｜形态说明」（全角竖线）：
#   data-visual-type   = shape 全文（族名｜形态说明）
#   data-visual-design = ｜尾串（形态说明）
# 没有 shape 的老图元：type 保持族名、design 为空串（输出与改动前逐字一致）。

SHAPE_SEP = "｜"

# 无变体族（v5.11）：该族有**专属 builder**，版式差异已由 builder 提供；
# 不套通用变体层（否则会白拿通用变体的装饰，如 custom 的虚线强调边 + 左缩进）。
# 总览：四层结构（L1 结论条 / L2 数字带 / L3 要点卡 / L4 主线路径）本身就是专属版式。
NO_VARIANT_FAMILIES: frozenset[str] = frozenset({"总览"})

# 形态变体表：族 → ((关键词…, 变体名), …)，按顺序匹配形态说明文本。
# 命中即用该变体（专属变体优先于通用变体层）。
SHAPE_VARIANTS: dict[str, tuple[tuple[tuple[str, ...], str], ...]] = {
    "时间线": (
        (("刻度", "比例尺"), "scale"),
        (("里程碑",), "milestone"),
        (("阶段", "分期"), "stage"),
    ),
    "对照": (
        (("双卡",), "dualcard"),
        (("两栏", "双栏"), "twocol"),
        (("逐条", "成对"), "group"),
    ),
    "并置对比": (
        (("两栏", "双栏"), "twocol"),
        (("卡阵", "矩阵"), "group"),
    ),
    "多栏裁定": (
        (("两栏", "双栏"), "twocol"),
    ),
    "比例柱": (
        (("横条", "条形"), "bar"),
        (("卡",), "card"),
    ),
    "实比柱": (
        (("横条", "条形"), "bar"),
        (("卡",), "card"),
    ),
    "流程": (
        (("编号", "序号"), "numbered"),
    ),
    "步骤卡": (
        (("编号", "序号"), "numbered"),
    ),
    "账本铭牌": (
        (("条款",), "clause"),
        (("政策",), "policy"),
        (("数值", "数字"), "numeric"),
    ),
    "关系机制": (
        (("汇", "汇聚"), "conf"),
        (("环", "闭环"), "loop"),
    ),
    "辐射拓扑": (
        (("卡",), "card"),
    ),
    # G-48：交互族逐图定制（shape 形态说明 → 纯 CSS 新形态）
    "交互": (
        (("标签页", "选项卡", "tab"), "tabs"),
        (("翻面", "翻转", "翻卡"), "flip"),
        (("清单", "勾选", "自查", "核对"), "checklist"),
        (("手风琴", "多段折叠", "折叠", "展开"), "fold"),
        (("切换", "开关"), "toggle"),
        (("提示", "气泡", "悬停"), "hint"),
    ),
}

# 通用变体层：任意族命中即生效（专属变体优先）——
# 保证「给了 shape 就有可观察的版式差异」，不得静默忽略 shape。
GENERIC_SHAPE_MODS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("竖排", "纵向", "垂直"), "vertical"),
    (("横向", "水平"), "horizontal"),
    (("分组", "归组", "成组"), "group"),
    (("强调", "高亮", "重点"), "emphasis"),
    (("并列", "并排", "并行"), "parallel"),
    (("递进", "阶梯", "渐进"), "ladder"),
    (("镜像", "对置", "对称"), "mirror"),
)

# 新契约图元的 SVG 硬编码色 → token（V16：figure 块内不得留硬编码色值）。
# 老图元不走这张表（逐字保留原值 ⇒ 老输出零变化）。
_PAINT_TOKENS = {
    "#ffffff": "var(--ldp-on-accent)",
    "#1a4480": "var(--ldp-accent)",
    "#003070": "var(--ldp-accent-strong)",
    "#eef4fb": "var(--ldp-tint-a)",
    "#f4f8fd": "var(--ldp-tint-b)",
    "#9fb6d0": "var(--ldp-line-strong)",
    "#7f9dc4": "var(--ldp-node-line)",
    "#c3d0e0": "var(--ldp-axis)",
    "#b8860b": "var(--ldp-steel)",
    "#5a6b7f": "var(--ldp-muted)",
    "#6b7c90": "var(--ldp-muted-soft)",
    "#333333": "var(--ldp-ink)",
    "#333": "var(--ldp-ink)",
}

# 主题预设名（token 层取值的差异只落在这几套预设里）
THEME_NAMES = ("default", "industrial", "aviation", "warm")


def split_shape(type_text: str) -> tuple[str, str]:
    """把「族名｜形态说明」拆成 (族名, 形态说明)；没有 ｜ 时形态为空串。"""
    text = str(type_text or "").strip()
    if SHAPE_SEP in text:
        fam, _, design = text.partition(SHAPE_SEP)
        return fam.strip(), design.strip()
    return text, ""


def is_v2_spec(spec: dict) -> bool:
    """新契约图元 = type 带形态说明（等价于 data-visual-design 非空）。"""
    return bool(split_shape(spec.get("data-visual-type", ""))[1])


def resolve_variant(family: str, design: str) -> str:
    """形态说明 → 变体名。

    专属变体优先，其次通用变体层；都没命中 ⇒ ``custom``（仍产出可观察差异）。

    v5.11：**无变体族**（``NO_VARIANT_FAMILIES``）返回空串 —— 该族有自己的专属 builder，
    版式差异已由 builder 提供，再套通用变体只会带上**通用变体的装饰**（如 ``custom`` 的
    虚线强调边 + 左缩进）。实测：总览图（头部信息图）被套 ``fig-v-custom`` 后，左侧多出一条
    贯穿全高的竖虚线，对头部信息图纯属多余装饰。
    """
    if family in NO_VARIANT_FAMILIES:
        return ""
    text = str(design or "").strip()
    if not text:
        return ""
    for keys, name in SHAPE_VARIANTS.get(family, ()):
        if any(k in text for k in keys):
            return name
    for keys, name in GENERIC_SHAPE_MODS:
        if any(k in text for k in keys):
            return name
    return "custom"


def _tokenize_paint(html: str) -> str:
    """把 SVG 里的硬编码色值换成 token（只对新契约图元调用）。"""
    for legacy, token in _PAINT_TOKENS.items():
        html = html.replace(f'"{legacy}"', f'"{token}"')
    return html


# 数值型单元格（用于账本铭牌识别）
_NUM_RE = re.compile(
    r"^[¥￥$]?\s*-?[\d,]+(?:\.\d+)?\s*(?:%|％|万|亿|元|人|家|天|个月|年|月|倍|次|台|件|家|元)?$"
)

# 时间标记：2024年 / 2024 年 / 29岁
_TIME_RE = re.compile(r"(\d{4}\s*年|\d{1,3}\s*岁)")

# 注意：必须用**非捕获**分组 —— `re.split` 带捕获组会把分隔符本身也切出来（箭头变成"步骤"）
_ARROW_RE = re.compile(r"(?:→|->|=>|⇒|➜|➡)")

_STOP_PUNCT = "，。、；：,.;:!?！？)）」》"

# 交互族支持的 kind（纯 CSS：折叠 / 切换 / 提示）——零脚本红线下的全部能力
INTERACTIVE_KINDS = ("折叠", "切换", "提示")
# G-48：shape 形态说明可推导的定制形态（纯 CSS；不改 INTERACTIVE_KINDS 三元组）
INTERACTIVE_EXT_KINDS = ("标签页", "翻面", "清单")
INTERACTIVE_ALL_KINDS = INTERACTIVE_KINDS + INTERACTIVE_EXT_KINDS
INTERACTIVE_VARIANT_KINDS = {
    "fold": "折叠", "toggle": "切换", "hint": "提示",
    "tabs": "标签页", "flip": "翻面", "checklist": "清单",
}

# 「标签：说明」形态（标签 2–16 字）——情境卡 / 账本铭牌 / 分层架构 共用
_LABEL_COLON_RE = re.compile(r"^([^：:]{2,16})\s*[：:]\s*(.+)$", re.S)
# 层式短标签（≤8 字，以「层 / 梯队 / 层级」收尾）——分层架构判定
_LAYER_LABEL_RE = re.compile(r"^.{1,8}(?:梯队|层级|层)$")
# 序号推进标记（流程族）
_ORDER_RE = re.compile(r"首先|其次|再次|然后|接着|最后|接下来|第[一二三四五六七八九十]+步")
# 对照句：A vs B
_CMP_VS_RE = re.compile(
    r"([^\s，。；：、,;:（）()【】\[\]]{2,12}?)\s*(?:vs\.?|对比)\s*([^\s，。；：、,;:（）()【】\[\]]{2,12})",
    re.I,
)
# 对照句：A 与 B 的差别 / 区别 / 差异
_CMP_DIFF_RE = re.compile(
    r"([^\s，。；：、,;:（）()【】\[\]]{2,12}?)\s*[与和跟]\s*([^\s，。；：、,;:（）()【】\[\]]{2,12}?)\s*的?\s*"
    r"(?:差别|区别|差异|不同点|不同)"
)
# 左 / 右 对照句（多栏裁定）
_CMP_LR_RE = re.compile(r"左[侧边][^。；\n]{2,60}?[，,、]?\s*右[侧边]")
# 圆圈序号（①②③…）
_CIRCLED_RE = re.compile(r"[①②③④⑤⑥⑦⑧⑨⑩]")
# 加粗要点：**要点**：说明（值到下一个 ** 或行尾为止，避免贪婪吃掉后续要点）
_BOLD_COLON_RE = re.compile(r"\*\*([^*]{2,24}?)\*\*\s*[：:]\s*([^*\n]{1,120})")
# 原始 HTML 块（<figure …> / <details …> / <svg …>）——不是散文，不参与字数与探测
_RAW_HTML_RE = re.compile(r"^<[a-zA-Z][a-zA-Z0-9-]*")

# 密度下限默认参数（Q12=A：每 800 字 ≥1 图元）
DEFAULT_MIN_FIGURES_PER_CHARS = 800
# --max-figures 未显式指定时的兜底上限
DEFAULT_MAX_FIGURES = 12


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
    """时间线：横向轴 + 节点；按文本像素宽度自适应槽位/折行，防重叠与出画布（v5.7）。"""
    nodes = spec["data"]["nodes"]
    n = max(1, len(nodes))
    time_fs = 19.0
    label_fs = 15.0
    edge_pad = 24.0
    gap = 28.0
    max_text_w = 198.0
    time_lh = time_fs * 1.18
    label_lh = 22.0

    items: list[dict] = []
    for nd in nodes:
        t = str(nd.get("time", "")).strip()
        lbl = str(nd.get("label", "")).strip()
        t_lines = wrap_by_px(t, max_text_w, time_fs) or [""]
        l_lines = wrap_by_px(lbl, max_text_w, label_fs) or [""]
        w = max(
            [estimate_text_width(x, time_fs) for x in t_lines]
            + [estimate_text_width(x, label_fs) for x in l_lines]
            + [48.0]
        )
        items.append({"t": t_lines, "l": l_lines, "w": w})

    if n == 1:
        width = 900.0
        centers = [450.0]
    else:
        d_req = max(
            (items[i]["w"] + items[i + 1]["w"]) / 2.0 + gap for i in range(n - 1)
        )
        natural = (
            edge_pad * 2
            + items[0]["w"] / 2.0
            + items[-1]["w"] / 2.0
            + d_req * (n - 1)
        )
        if natural <= 900.0:
            width = 900.0
            usable = width - edge_pad * 2 - items[0]["w"] / 2.0 - items[-1]["w"] / 2.0
            d = max(d_req, usable / (n - 1))
        else:
            width = float(math.ceil(natural))
            d = d_req
        centers = [edge_pad + items[0]["w"] / 2.0]
        for _ in range(1, n):
            centers.append(centers[-1] + d)

    max_t_lines = max(len(it["t"]) for it in items)
    max_l_lines = max(len(it["l"]) for it in items)
    axis_y = 14.0 + max_t_lines * time_lh + 24.0
    label_top = axis_y + 30.0
    height = label_top + (max_l_lines - 1) * label_lh + label_fs * 0.8 + 16.0

    out = [_svg_open(f"0 0 {width:.0f} {height:.0f}", spec.get("title", "时间线"))]
    out.append(
        f'<line x1="{centers[0] - 16:.1f}" y1="{axis_y:.1f}" '
        f'x2="{centers[-1] + 16:.1f}" y2="{axis_y:.1f}" '
        f'stroke="#c3d0e0" stroke-width="3"/>'
    )
    for i, (node, it) in enumerate(zip(nodes, items)):
        x = centers[i]
        out.append(f'<circle cx="{x:.1f}" cy="{axis_y:.1f}" r="9" fill="#1a4480"/>')
        t_lines = it["t"]
        for j, ln in enumerate(t_lines):
            y = axis_y - 26.0 - (len(t_lines) - 1 - j) * time_lh
            out.append(
                f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" '
                f'font-size="{int(time_fs)}" font-weight="700" fill="#003070">{esc(ln)}</text>'
            )
        for j, ln in enumerate(it["l"]):
            y = label_top + j * label_lh
            out.append(
                f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" '
                f'font-size="{int(label_fs)}" fill="#333">{esc(ln)}</text>'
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
    """关系机制：节点-连线图（单排布局，连线带关系标签）。

    v5.7：跨节点边（隔了中间节点）改走上方弧线，不再穿过中间节点框；
    边标签按层（track）错开，避免多条边中点相同（如 b→c 与 a→d 中点重合）
    导致两段 <text> bbox 相交（V20 判红）。
    """
    nodes = spec["data"]["nodes"]
    edges = spec["data"]["edges"]
    n = max(1, len(nodes))
    width = 900
    pad = 110
    span = (width - 2 * pad) / max(1, n - 1) if n > 1 else 0
    id2i = {nd.get("id", str(i)): i for i, nd in enumerate(nodes)}
    label_fs = 12

    # 第一遍：为每条边定标签层（相对 cy 的坐标，检测 bbox 相交）
    rel_items: list[tuple[float, float, str, bool, int]] = []
    placed_boxes: list[tuple[float, float, float, float]] = []
    for edge in edges:
        try:
            a, b = edge[0], edge[1]
            label = edge[2] if len(edge) > 2 else ""
        except Exception:
            continue
        if a not in id2i or b not in id2i:
            continue
        ia, ib = sorted((id2i[a], id2i[b]))
        x1 = pad + ia * span
        x2 = pad + ib * span
        long_edge = (ib - ia) > 1
        track = 0
        if label:
            mid = (x1 + x2) / 2.0
            for t in range(8):
                rel_y = -(67 + 22 * t) if long_edge else (42 + 20 * t)
                bb = text_bbox(label, mid, rel_y, label_fs, "middle")
                if not any(boxes_overlap(bb, p, tol=2.0) for p in placed_boxes):
                    placed_boxes.append(bb)
                    track = t
                    break
            else:
                track = 7
        rel_items.append((x1, x2, label, long_edge, track))

    # 依据最高层把节点行整体下移，保证最上方文字 bbox 仍在 viewBox 内；
    # 短边标签放在节点框**下方**（cy+42 起），避开节点框带与跨节点弧线。
    top_need = 0.0
    bottom_need = 0.0
    for _x1, _x2, label, long_edge, track in rel_items:
        if not label:
            continue
        if long_edge:
            rel_y = -(67 + 22 * track)
            top_need = max(top_need, -rel_y + 0.82 * label_fs + 10)
        else:
            rel_y = 42 + 20 * track
            bottom_need = max(bottom_need, rel_y + 0.82 * label_fs + 12)
    cy = max(96.0, top_need)
    height = int(round(max(cy + 94, cy + bottom_need)))

    out = [_svg_open(f"0 0 {width} {height}", spec.get("title", "关系机制"))]
    node_parts: list[str] = []
    for i, nd in enumerate(nodes):
        x = pad + i * span
        w = 118
        node_parts.append(
            f'<rect x="{x - w / 2:.1f}" y="{cy - 26:.1f}" width="{w}" height="52" rx="10" '
            f'fill="#eef4fb" stroke="#7f9dc4" stroke-width="1.5"/>'
        )
        for j, ln in enumerate(_wrap(nd.get("label", ""), 6, max_lines=2)):
            node_parts.append(
                f'<text x="{x:.1f}" y="{cy - 2 + j * 19:.1f}" text-anchor="middle" '
                f'font-size="14" font-weight="600" fill="#003070">{esc(ln)}</text>'
            )
    # v4.32：**连线先画、节点后画** —— 连线压在节点框后面，不盖住框与框内文字。
    edge_parts: list[str] = []
    for x1, x2, label, long_edge, track in rel_items:
        mid = (x1 + x2) / 2.0
        if long_edge:
            top = cy - 28
            label_y = cy - (67 + 22 * track)
            apex = label_y + 10  # 弧线顶点在标签下方
            ctrl = 2 * apex - top
            edge_parts.append(
                f'<path d="M{x1:.1f} {top:.1f} Q{mid:.1f} {ctrl:.1f} {x2:.1f} {top:.1f}" '
                f'stroke="#1a4480" stroke-width="2" fill="none" marker-end="url(#ldpArrow2)"/>'
            )
            if label:
                edge_parts.append(
                    f'<text x="{mid:.1f}" y="{label_y:.1f}" text-anchor="middle" '
                    f'font-size="{label_fs}" fill="#5a6b7f">{esc(label)}</text>'
                )
        else:
            edge_parts.append(
                f'<path d="M{x1 + 60:.1f} {cy:.1f} L{x2 - 60:.1f} {cy:.1f}" stroke="#1a4480" '
                f'stroke-width="2" marker-end="url(#ldpArrow2)"/>'
            )
            if label:
                ly = cy + 42 + 20 * track
                edge_parts.append(
                    f'<text x="{mid:.1f}" y="{ly:.1f}" text-anchor="middle" '
                    f'font-size="{label_fs}" fill="#5a6b7f">{esc(label)}</text>'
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


def interactive_kind(spec: dict) -> str:
    """交互族的形态：显式 data.kind 优先；缺省时由 shape 形态说明推导（G-48）。

    形态说明既没命中专属关键词也没命中通用词（custom）⇒ 空串（validate 会拒绝）。
    """
    d = spec.get("data") or {}
    kind = str(d.get("kind") or "").strip()
    if kind:
        return kind
    family, design = split_shape(spec.get("data-visual-type", ""))
    if family != "交互" or not design:
        return ""
    return INTERACTIVE_VARIANT_KINDS.get(resolve_variant("交互", design), "")


def html_interactive(spec: dict) -> str:
    """交互族：纯 CSS 形态（折叠 / 切换 / 提示 + shape 定制的标签页 / 翻面 / 清单）——零脚本。

    红线（check_recap.py R5/R8）：不得出现 <script> / on*= / javascript:。
    本 builder 只用 <details>、<input type=checkbox|radio>+<label>、:hover/:focus-within。
    """
    d = spec.get("data") or {}
    kind = interactive_kind(spec)
    uid = slugify(spec.get("data-visual-id", "") or "fig")
    if kind == "折叠":
        return _inter_fold(spec, d, uid)
    if kind == "切换":
        return _inter_toggle(spec, d, uid)
    if kind == "提示":
        return _inter_hint(spec, d, uid)
    if kind == "标签页":
        return _inter_tabs(spec, d, uid)
    if kind == "翻面":
        return _inter_flip(spec, d, uid)
    if kind == "清单":
        return _inter_checklist(spec, d, uid)
    return ""


def _inter_fold(spec: dict, d: dict, uid: str) -> str:
    """折叠：<details> + <summary>（原生 HTML，零 CSS 依赖也能用）。"""
    summary = d.get("summary") or d.get("title") or spec.get("data-visual-title", "")
    parts = ['<details class="fig-inter-fold">']
    parts.append(f'<summary>{esc(summary)}</summary>')
    parts.append('<div class="fig-inter-body">')
    for item in d.get("items") or []:
        if isinstance(item, dict):
            title = item.get("title", "")
            text = item.get("text", "")
            inner = f'<div class="fig-inter-t">{esc(title)}</div>' if title else ""
            if text:
                inner += f'<div class="fig-inter-x">{esc(text)}</div>'
        else:
            inner = f'<div class="fig-inter-x">{esc(item)}</div>'
        parts.append(f'<div class="fig-inter-item">{inner}</div>')
    if d.get("content"):
        parts.append(f'<div class="fig-inter-item"><div class="fig-inter-x">{esc(d["content"])}</div></div>')
    parts.append("</div></details>")
    return "".join(parts)


def _inter_toggle(spec: dict, d: dict, uid: str) -> str:
    """切换：checkbox + label + :checked ~ 兄弟选择器（无 JS、无 :has()）。"""
    label = d.get("label") or d.get("title") or spec.get("data-visual-title", "")
    off = d.get("off", "")
    on = d.get("on", "")
    cid = f"fig-inter-{uid}-switch"
    parts = ['<div class="fig-inter fig-inter-toggle">']
    parts.append(f'<input type="checkbox" id="{esc(cid)}" class="fig-inter-switch">')
    parts.append(f'<label class="fig-inter-switch-label" for="{esc(cid)}">{esc(label)}</label>')
    parts.append(f'<div class="tg-off">{esc(off)}</div>')
    parts.append(f'<div class="tg-on">{esc(on)}</div>')
    parts.append("</div>")
    return "".join(parts)


def _inter_hint(spec: dict, d: dict, uid: str) -> str:
    """提示：:hover / :focus-within 展开的纯 CSS 气泡。"""
    tips = d.get("tips") or []
    parts = ['<div class="fig-inter fig-inter-hint">']
    if not tips and d.get("label"):
        tips = [{"label": d.get("label", ""), "text": d.get("text", "")}]
    for tip in tips:
        if not isinstance(tip, dict):
            tip = {"label": str(tip), "text": ""}
        label = tip.get("label", "")
        text = tip.get("text", "")
        parts.append(
            f'<span class="fig-inter-tip" tabindex="0">{esc(label)}'
            f'<span class="fig-inter-tip-body" role="note">{esc(text)}</span></span>'
        )
    parts.append("</div>")
    return "".join(parts)


def _inter_tabs(spec: dict, d: dict, uid: str) -> str:
    """标签页（G-48）：radio + label + panel 三元成组，纯 CSS `:checked + label + panel`。"""
    tabs = d.get("tabs") or []
    name = f"fig-inter-{uid}-tab"
    parts = ['<div class="fig-inter fig-inter-tabs">']
    for i, tab in enumerate(tabs):
        if not isinstance(tab, dict):
            tab = {"label": str(tab), "text": ""}
        tid = f"{name}-{i}"
        checked = " checked" if i == 0 else ""
        parts.append(f'<input type="radio" name="{esc(name)}" id="{esc(tid)}" class="fig-tab-r"{checked}>')
        parts.append(f'<label class="fig-tab-l" for="{esc(tid)}">{esc(tab.get("label", ""))}</label>')
        parts.append(f'<div class="fig-tab-panel">{esc(tab.get("text", ""))}</div>')
    parts.append("</div>")
    return "".join(parts)


def _inter_flip(spec: dict, d: dict, uid: str) -> str:
    """翻面卡（G-48）：checkbox + label 包裹正反两面，纯 CSS 切换显示。"""
    cid = f"fig-inter-{uid}-flip"
    parts = ['<div class="fig-inter fig-inter-flip">']
    parts.append(f'<input type="checkbox" id="{esc(cid)}" class="fig-flip-toggle">')
    parts.append(f'<label class="fig-flip-card" for="{esc(cid)}">')
    parts.append(
        f'<span class="fig-flip-front"><span class="fig-flip-tag">'
        f'{esc(d.get("front_label") or "正面")}</span>{esc(d.get("front", ""))}</span>'
    )
    parts.append(
        f'<span class="fig-flip-back"><span class="fig-flip-tag">'
        f'{esc(d.get("back_label") or "反面")}</span>{esc(d.get("back", ""))}</span>'
    )
    parts.append("</label>")
    if d.get("hint"):
        parts.append(f'<div class="fig-flip-hint">{esc(d["hint"])}</div>')
    parts.append("</div>")
    return "".join(parts)


def _inter_checklist(spec: dict, d: dict, uid: str) -> str:
    """自查清单（G-48）：checkbox 勾选（纯 CSS 划线/着色），零脚本。"""
    parts = ['<div class="fig-inter fig-inter-check">']
    for item in d.get("items") or []:
        if isinstance(item, dict):
            label = item.get("label") or item.get("title") or item.get("text") or ""
            note = item.get("note") or item.get("desc") or ""
            done = " checked" if item.get("checked") or item.get("done") else ""
        else:
            label, note, done = str(item), "", ""
        parts.append('<label class="fig-check-row">')
        parts.append(f'<input type="checkbox" class="fig-check-box"{done}>')
        parts.append(f'<span class="fig-check-l">{esc(label)}</span>')
        if note:
            parts.append(f'<span class="fig-check-d">{esc(note)}</span>')
        parts.append("</label>")
    parts.append("</div>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# v4.34 P3 新增 8 族（版式补齐 · gap-matrix G-11/12/13/14/15/17/18/19）
#
# 共同约束：
#  · **零脚本 / 零位图**：只用 <div> / inline SVG / 内联 style，无 <script>、无 <img>；
#  · **语义色角色**（G-05）：主强调 / 次强调 / 正面 / 负面 / 中性弱化，每族至少用 2 个角色；
#  · **溯源逐字**：`data-visual-source` 由调用方给定，必须是源文逐字连续子串；
#  · 几何比例只写进 **内联 style**（不写进正文）⇒ 不污染 V7「数值须在原文出现」判定。
# ---------------------------------------------------------------------------

# 中文数字（实比柱取值用）——「几」「两三」等模糊量一律判为**不可解析**
_CN_DIGITS = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
              "六": 6, "七": 7, "八": 8, "九": 9}
_CN_UNITS = {"十": 10, "百": 100, "千": 1000}
_CN_SCALE = {"万": 10 ** 4, "亿": 10 ** 8}
_AR_NUM_RE = re.compile(r"^\s*[-+]?\d[\d,]*(?:\.\d+)?")
_CN_NUM_RE = re.compile(r"^[零一二两三四五六七八九十百千万亿]+$")
# 模糊量标记：出现即判「不可解析」（真实比例不能靠猜）
_CN_FUZZY_TOKENS = ("几", "数", "余", "若干", "好几")
# 连续两个「纯数字」字（两三 / 三五）⇒ 区间表述，不是确定值
_CN_RANGE_RE = re.compile(r"[零一二两三四五六七八九][零一二两三四五六七八九]")

# 上下文块的 kind → 图上标签（结构性图例，不描述内容）
_CTX_KIND_LABEL = {"repeat": "重复上下文", "new": "新增输入"}
# 路径链的 kind → 语义角色类名
_PATH_KIND_CLASS = {
    "case": "case", "案例": "case",
    "res": "res", "资源": "res",
    "node": "node", "节点": "node",
}


def parse_figure_number(value) -> float | None:
    """把图元里的数值串解析成 float；**解析不出就返回 None**（宁缺毋滥，绝不猜）。"""
    s = str(value or "").strip()
    if not s:
        return None
    m = _AR_NUM_RE.match(s)
    if m:
        try:
            num = float(m.group(0).replace(",", ""))
        except ValueError:
            return None
        tail = s[m.end():].strip()
        for scale in ("亿", "万", "千", "百"):
            if tail.startswith(scale):
                return num * _CN_SCALE[scale]
        return num
    if not _CN_NUM_RE.match(s):
        return None
    # 模糊量（几千万 / 两三百万 / 数十万）⇒ 一律不可解析：真实比例不能靠猜
    if any(tok in s for tok in _CN_FUZZY_TOKENS) or _CN_RANGE_RE.search(s):
        return None
    total = 0.0
    section = 0.0
    digit = None
    for ch in s:
        if ch in _CN_DIGITS:
            digit = _CN_DIGITS[ch]
        elif ch in _CN_UNITS:
            section += (digit if digit is not None else 1) * _CN_UNITS[ch]
            digit = None
        elif ch in _CN_SCALE:
            section = (section + (digit or 0)) * _CN_SCALE[ch]
            total += section
            section = 0.0
            digit = None
        else:
            return None
    return total + section + (digit or 0)


def _edge_pairs(edges):
    """把 edges 统一成 (from, to, label) 三元组（容忍残缺条目）。"""
    for edge in edges or []:
        try:
            a, b = edge[0], edge[1]
        except Exception:
            continue
        yield a, b, (edge[2] if len(edge) > 2 else "")


def _has_reciprocal(edges) -> bool:
    """是否存在互为反向的一对边（闭环的最低证据）。"""
    pairs = {(str(a), str(b)) for a, b, _ in _edge_pairs(edges)}
    return any((b, a) in pairs for a, b in pairs)


def _has_converging(nodes, edges) -> bool:
    """是否存在「≥2 个不同来源汇入同一终点」（汇流机制的最低证据）。"""
    ids = {str(n.get("id", "")) for n in nodes or []}
    incoming: dict[str, set] = {}
    for a, b, _ in _edge_pairs(edges):
        if str(a) in ids and str(b) in ids:
            incoming.setdefault(str(b), set()).add(str(a))
    return any(len(v) >= 2 for v in incoming.values())


def html_stair(spec: dict) -> str:
    """阶梯递进：台阶由低到高、宽度递进（gap G-11）。"""
    steps = spec["data"]["steps"]
    n = max(1, len(steps))
    parts = ['<div class="fig-stair">']
    for i, s in enumerate(steps):
        pct = (i + 1) / n * 100.0
        parts.append('<div class="fig-stair-step">')
        if s.get("value"):
            parts.append(f'<div class="fig-stair-val">{esc(s["value"])}</div>')
        parts.append(
            '<div class="fig-stair-track">'
            f'<div class="fig-stair-bar" style="height:{pct:.1f}%;width:{pct:.1f}%"></div>'
            "</div>"
        )
        if s.get("label"):
            parts.append(f'<div class="fig-stair-label">{esc(s["label"])}</div>')
        if s.get("note"):
            parts.append(f'<div class="fig-stair-note">{esc(s["note"])}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_loop(spec: dict) -> str:
    """闭环流程：节点 + 双向箭头 + 闭环标注（gap G-12）。"""
    d = spec["data"]
    nodes = d["nodes"]
    edges = d["edges"]
    n = max(1, len(nodes))
    width, pad = 900, 120
    span = (width - 2 * pad) / max(1, n - 1)
    cy = 92
    node_w, node_h = 118, 60
    pos = {}
    for i, nd in enumerate(nodes):
        pos[str(nd.get("id", i))] = pad + i * span

    out = [_svg_open(f"0 0 {width} 276", spec.get("data-visual-title") or "闭环流程")]
    out.append(
        "<defs>"
        '<marker id="ldpArrow" markerWidth="9" markerHeight="9" refX="7" refY="4.5" '
        'orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="#1a4480"/></marker>'
        '<marker id="ldpArrow2" markerWidth="9" markerHeight="9" refX="7" refY="4.5" '
        'orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="#b8860b"/></marker>'
        "</defs>"
    )
    # 边先画（压在节点框后面）
    for a, b, label in _edge_pairs(edges):
        x1, x2 = pos.get(str(a)), pos.get(str(b))
        if x1 is None or x2 is None or x1 == x2:
            continue
        if x2 > x1:
            out.append(
                f'<path class="fig-loop-edge" d="M{x1 + node_w / 2:.1f} {cy} '
                f'L{x2 - node_w / 2:.1f} {cy}" marker-end="url(#ldpArrow)"/>'
            )
            ly = cy - 16
        else:
            out.append(
                f'<path class="fig-loop-back" d="M{x1 - node_w / 2:.1f} {cy} '
                f'C{x1 - node_w / 2:.1f} 208,{x2:.1f} 208,{x2:.1f} {cy + node_h / 2:.1f}" '
                'marker-end="url(#ldpArrow2)"/>'
            )
            ly = 222
        if label:
            mid = (x1 + x2) / 2
            for j, ln in enumerate(_wrap(label, 12, max_lines=1)):
                out.append(
                    f'<text class="fig-loop-elabel" x="{mid:.1f}" y="{ly + j * 18}" '
                    f'text-anchor="middle" font-size="12">{esc(ln)}</text>'
                )
    # 节点后画
    for i, nd in enumerate(nodes):
        x = pad + i * span
        out.append(
            f'<rect class="fig-loop-node" x="{x - node_w / 2:.1f}" y="{cy - node_h / 2:.1f}" '
            f'width="{node_w}" height="{node_h}" rx="10"/>'
        )
        for j, ln in enumerate(_wrap(nd.get("label", ""), 8, max_lines=2)):
            out.append(
                f'<text class="fig-loop-label" x="{x:.1f}" y="{cy - 2 + j * 19}" '
                f'text-anchor="middle" font-size="14">{esc(ln)}</text>'
            )
    out.append(
        f'<text class="fig-loop-badge" x="{width / 2:.1f}" y="266" text-anchor="middle" '
        'font-size="12">闭环</text>'
    )
    out.append("</svg>")
    return "".join(out)


def html_confluence(spec: dict) -> str:
    """汇流机制：多分支箭头汇入单一终点（gap G-13）。"""
    d = spec["data"]
    nodes = d["nodes"]
    edges = d["edges"]
    width, height = 900, 278
    ids = [str(nd.get("id", i)) for i, nd in enumerate(nodes)]
    incoming: dict[str, set] = {}
    for a, b, _ in _edge_pairs(edges):
        incoming.setdefault(str(b), set()).add(str(a))
    sink_id = None
    for nid in ids:
        if len(incoming.get(nid, ())) >= 2:
            sink_id = nid
            break
    if sink_id is None:
        sink_id = ids[-1] if ids else None
    sources = [nid for nid in ids if nid != sink_id]
    pad = 112
    top_y = 72
    sink_y = 208
    sx = width / 2
    pos = {}
    for i, nid in enumerate(sources):
        pos[nid] = (pad + i * ((width - 2 * pad) / max(1, len(sources) - 1))) if len(sources) > 1 else sx
    pos[sink_id] = sx
    by_id = {str(nd.get("id", i)): nd for i, nd in enumerate(nodes)}

    out = [_svg_open(f"0 0 {width} {height}", spec.get("data-visual-title") or "汇流机制")]
    out.append(
        '<defs><marker id="ldpArrow" markerWidth="9" markerHeight="9" refX="7" refY="4.5" '
        'orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="#1a4480"/></marker></defs>'
    )
    for a, b, label in _edge_pairs(edges):
        x1, x2 = pos.get(str(a)), pos.get(str(b))
        if x1 is None or x2 is None or x1 == x2:
            continue
        if str(b) == str(sink_id):
            out.append(
                f'<path class="fig-conf-edge" d="M{x1:.1f} {top_y + 30:.1f} '
                f'C{x1:.1f} 156,{x2:.1f} 156,{x2:.1f} {sink_y - 31:.1f}" '
                'marker-end="url(#ldpArrow)"/>'
            )
            lx, ly = (x1 + x2) / 2, 132
        else:
            out.append(
                f'<path class="fig-conf-edge" d="M{x1:.1f} {top_y - 30:.1f} '
                f'C{x1:.1f} 18,{x2:.1f} 18,{x2:.1f} {top_y - 30:.1f}" '
                'marker-end="url(#ldpArrow)"/>'
            )
            lx, ly = (x1 + x2) / 2, 16
        if label:
            for j, ln in enumerate(_wrap(label, 12, max_lines=1)):
                out.append(
                    f'<text class="fig-conf-elabel" x="{lx:.1f}" y="{ly + j * 18}" '
                    f'text-anchor="middle" font-size="12">{esc(ln)}</text>'
                )
    for nid in sources:
        x = pos[nid]
        out.append(
            f'<rect class="fig-conf-src" x="{x - 66:.1f}" y="{top_y - 30:.1f}" '
            'width="132" height="60" rx="10"/>'
        )
        for j, ln in enumerate(_wrap(by_id[nid].get("label", ""), 8, max_lines=2)):
            out.append(
                f'<text class="fig-conf-label" x="{x:.1f}" y="{top_y - 2 + j * 19}" '
                f'text-anchor="middle" font-size="14">{esc(ln)}</text>'
            )
    sink_node = by_id.get(sink_id) or {}
    tone = sink_node.get("tone", "")
    scls = "fig-conf-sink" + (f" {tone}" if tone in ("ok", "bad") else "")
    out.append(
        f'<rect class="{scls}" x="{sx - 84:.1f}" y="{sink_y - 31:.1f}" '
        'width="168" height="62" rx="11"/>'
    )
    for j, ln in enumerate(_wrap(sink_node.get("label", ""), 9, max_lines=2)):
        out.append(
            f'<text class="fig-conf-sink-label" x="{sx:.1f}" y="{sink_y - 2 + j * 20}" '
            f'text-anchor="middle" font-size="15">{esc(ln)}</text>'
        )
    out.append("</svg>")
    return "".join(out)


def html_hub(spec: dict) -> str:
    """辐射拓扑：中心 + 辐射叶 + 分层标签（gap G-14）。"""
    d = spec["data"]
    center = d.get("center") or {}
    spokes = d.get("spokes") or []
    width, height = 900, 400
    cx, cy, r = 450, 190, 160
    n = max(1, len(spokes))
    out = [_svg_open(f"0 0 {width} {height}", spec.get("data-visual-title") or "辐射拓扑")]
    out.append(
        '<defs><marker id="ldpArrow" markerWidth="9" markerHeight="9" refX="7" refY="4.5" '
        'orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="#1a4480"/></marker></defs>'
    )
    pts = []
    for i in range(n):
        ang = -math.pi / 2 + i * 2 * math.pi / n
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    for px, py in pts:
        out.append(
            f'<line class="fig-hub-line" x1="{cx:.1f}" y1="{cy:.1f}" '
            f'x2="{px:.1f}" y2="{py:.1f}"/>'
        )
    for i, sp in enumerate(spokes):
        px, py = pts[i]
        w, h = 132, 56
        out.append(
            f'<rect class="fig-hub-spoke" x="{px - w / 2:.1f}" y="{py - h / 2:.1f}" '
            f'width="{w}" height="{h}" rx="9"/>'
        )
        lines = _wrap(sp.get("label", ""), 9, max_lines=2)
        tag = sp.get("tag")
        # 标签与分层标签都放进框内 ⇒ 不会被辐射线压住
        base = py - 14 if tag else py - (len(lines) - 1) * 8.5
        for j, ln in enumerate(lines):
            out.append(
                f'<text class="fig-hub-spoke-label" x="{px:.1f}" y="{base + j * 17:.1f}" '
                f'text-anchor="middle" font-size="13">{esc(ln)}</text>'
            )
        if tag:
            out.append(
                f'<text class="fig-hub-tag" x="{px:.1f}" y="{py + 20:.1f}" '
                f'text-anchor="middle" font-size="11">{esc(tag)}</text>'
            )
    w, h = 176, 64
    out.append(
        f'<rect class="fig-hub-core" x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" '
        f'width="{w}" height="{h}" rx="12"/>'
    )
    for j, ln in enumerate(_wrap(center.get("label", ""), 9, max_lines=2)):
        out.append(
            f'<text class="fig-hub-core-label" x="{cx:.1f}" y="{cy - 2 + j * 20}" '
            f'text-anchor="middle" font-size="15">{esc(ln)}</text>'
        )
    out.append("</svg>")
    return "".join(out)


def html_cards(spec: dict) -> str:
    """卡片矩阵：网格卡片（适用性维度，gap G-15）。"""
    cards = spec["data"]["cards"]
    parts = ['<div class="fig-cards">']
    for c in cards:
        tone = c.get("tone", "")
        cls = "fig-card" + (f" {tone}" if tone in ("ok", "bad") else "")
        parts.append(f'<div class="{cls}">')
        if c.get("icon"):
            parts.append(f'<span class="fig-card-ico">{esc(c["icon"])}</span>')
        if c.get("title"):
            parts.append(f'<div class="fig-card-title">{esc(c["title"])}</div>')
        if c.get("note"):
            parts.append(f'<div class="fig-card-note">{esc(c["note"])}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_rbar(spec: dict) -> str:
    """实比柱：按**数值真实比例**定高度（gap G-17，补「比例柱」三档高度的短板）。"""
    bars = spec["data"]["bars"]
    vals = [parse_figure_number(b.get("value")) for b in bars]
    peak = max([v for v in vals if v is not None] or [0.0]) or 1.0
    parts = ['<div class="fig-rbars">']
    for b, v in zip(bars, vals):
        pct = max(6.0, ((v or 0.0) / peak) * 100.0)
        cls = "fig-rbar" + (" peak" if (v is not None and v >= peak) else "")
        parts.append(f'<div class="{cls}">')
        value = str(b.get("value", ""))
        unit = str(b.get("unit", "") or "")
        parts.append(f'<div class="fig-rbar-val">{esc(value)}')
        if unit and not value.endswith(unit):
            parts.append(f'<span class="fig-rbar-unit">{esc(unit)}</span>')
        parts.append("</div>")
        parts.append(
            '<div class="fig-rbar-track">'
            f'<div class="fig-rbar-fill" style="height:{pct:.1f}%"></div>'
            "</div>"
        )
        if b.get("label"):
            parts.append(f'<div class="fig-rbar-label">{esc(b["label"])}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_context(spec: dict) -> str:
    """上下文块：宽块=重复上下文，窄块=新增输入（gap G-18）。"""
    blocks = spec["data"]["blocks"]
    ratios = []
    total = 0.0
    for b in blocks:
        r = parse_figure_number(b.get("ratio"))
        r = r if (r is not None and r > 0) else 1.0
        ratios.append(r)
        total += r
    parts = ['<div class="fig-ctxblocks">']
    for b, r in zip(blocks, ratios):
        kind = b.get("kind") if b.get("kind") in ("repeat", "new") else "new"
        pct = (r / total) * 100.0 if total else 0.0
        parts.append(f'<div class="fig-ctxblock {kind}" style="width:{pct:.1f}%">')
        parts.append(
            '<span class="fig-ctxblock-kind">'
            f'{esc(b.get("tag") or _CTX_KIND_LABEL[kind])}</span>'
        )
        if b.get("label"):
            parts.append(f'<span class="fig-ctxblock-label">{esc(b["label"])}</span>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_path(spec: dict) -> str:
    """路径链：链式节点 + 资源分叉（gap G-19）。"""
    path = spec["data"]["path"]
    n = max(1, len(path))
    width, pad = 900, 120
    span = (width - 2 * pad) / max(1, n - 1)
    cy = 118
    node_w, node_h = 138, 60
    out = [_svg_open(f"0 0 {width} 202", spec.get("data-visual-title") or "路径链")]
    out.append(
        '<defs><marker id="ldpArrow" markerWidth="9" markerHeight="9" refX="7" refY="4.5" '
        'orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="#1a4480"/></marker></defs>'
    )
    for i in range(n - 1):
        x1 = pad + i * span
        x2 = pad + (i + 1) * span
        out.append(
            f'<path class="fig-path-edge" d="M{x1 + node_w / 2:.1f} {cy} '
            f'L{x2 - node_w / 2:.1f} {cy}" marker-end="url(#ldpArrow)"/>'
        )
    for i, item in enumerate(path):
        x = pad + i * span
        kind = str(item.get("kind", "") or "")
        kcls = _PATH_KIND_CLASS.get(kind, "res")
        out.append(f'<g class="fig-path-item {kcls}">')
        out.append(
            f'<rect class="fig-path-node" x="{x - node_w / 2:.1f}" y="{cy - node_h / 2:.1f}" '
            f'width="{node_w}" height="{node_h}" rx="10"/>'
        )
        for j, ln in enumerate(_wrap(item.get("label", ""), 9, max_lines=2)):
            out.append(
                f'<text class="fig-path-label" x="{x:.1f}" y="{cy - 2 + j * 18}" '
                f'text-anchor="middle" font-size="13">{esc(ln)}</text>'
            )
        if kind:
            out.append(
                f'<text class="fig-path-kind" x="{x:.1f}" y="{cy - node_h / 2 - 12:.1f}" '
                f'text-anchor="middle" font-size="11">{esc(kind)}</text>'
            )
        out.append("</g>")
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------------------
# 总览（v5.11 · 全文版头部信息图）
# ---------------------------------------------------------------------------


def svg_overview(spec: dict) -> str:
    """总览：四层要点卡（L1 结论条 / L2 数字带 / L3 要点卡 / L4 主线路径）。

    v5.11：全文版笔记头部的「全文要点总览」信息图。
    - 几何全部用 fig_layout_geom 估算（与 V20 同一套算法）⇒ 不出画布、不重叠；
    - 颜色只走 ``var(--ldp-*)`` token（V16 零硬编码色值 + 暗色主题自适应）；
    - 图内不出现原文没有的数字（V7 数值一致）——所有数字都来自 spec 的原文条目。
    """
    d = spec.get("data") or {}
    thesis = d.get("thesis") or {}
    metrics = [m for m in (d.get("metrics") or []) if isinstance(m, dict)]
    items = [i for i in (d.get("items") or []) if isinstance(i, dict)]
    path = [p for p in (d.get("path") or []) if isinstance(p, dict)]

    W = 900.0
    PAD = 30.0
    CW = W - 2 * PAD
    GAP = 18.0
    out: list[str] = []
    y = PAD

    # ---------- L1 结论条 ----------
    t_text = str(thesis.get("text") or "").strip()
    t_fs = 19.0
    t_lh = t_fs * 1.18
    t_lines = wrap_by_px(t_text, CW - 44, t_fs) if t_text else []
    if t_lines:
        box_h = 20 + len(t_lines) * t_lh + 16
        out.append(
            f'<rect x="{PAD:.1f}" y="{y:.1f}" width="{CW:.1f}" height="{box_h:.1f}" '
            f'rx="10" fill="var(--ldp-accent-soft)" stroke="var(--ldp-line-accent)"/>'
        )
        ty = y + 20 + t_fs * 0.82
        for ln in t_lines:
            out.append(
                f'<text x="{W / 2:.1f}" y="{ty:.1f}" text-anchor="middle" '
                f'font-size="{t_fs:.0f}" font-weight="600" fill="var(--ldp-text)">'
                f"{esc(ln)}</text>"
            )
            ty += t_lh
        y += box_h + GAP

    # ---------- L2 数字带 ----------
    n = len(metrics)
    if n:
        cgap = 14.0
        cw = (CW - cgap * (n - 1)) / n
        avail = cw - 22.0
        v_fs = 26.0
        widest = max(
            (estimate_text_width(str(m.get("value") or ""), v_fs) for m in metrics), default=0.0
        )
        if widest > avail > 0:
            v_fs = max(13.0, v_fs * avail / widest)
        l_fs = 13.0
        l_lh = l_fs * 1.18
        lab_lines = [
            wrap_by_px(str(m.get("label") or ""), avail, l_fs, max_lines=2) or [""]
            for m in metrics
        ]
        lab_rows = max(len(x) for x in lab_lines)
        card_h = 16 + v_fs * 1.18 + 8 + lab_rows * l_lh + 14
        for i, m in enumerate(metrics):
            x = PAD + i * (cw + cgap)
            out.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{card_h:.1f}" '
                f'rx="9" fill="var(--ldp-surface-2)" stroke="var(--ldp-line)"/>'
            )
            vy = y + 16 + v_fs * 0.82
            out.append(
                f'<text x="{x + cw / 2:.1f}" y="{vy:.1f}" text-anchor="middle" '
                f'font-size="{v_fs:.0f}" font-weight="700" fill="var(--ldp-accent)">'
                f'{esc(str(m.get("value") or ""))}</text>'
            )
            ly = vy + v_fs * 0.24 + 8 + l_fs * 0.82
            for ln in lab_lines[i]:
                out.append(
                    f'<text x="{x + cw / 2:.1f}" y="{ly:.1f}" text-anchor="middle" '
                    f'font-size="{l_fs:.0f}" fill="var(--ldp-muted)">{esc(ln)}</text>'
                )
                ly += l_lh
        y += card_h + GAP

    # ---------- L3 要点卡 ----------
    if items:
        cols = 2
        cgap = 18.0
        cw = (CW - cgap * (cols - 1)) / cols
        iw = cw - 26.0
        ti_fs = 15.0
        tx_fs = 13.0
        tx_lh = tx_fs * 1.18
        cells = []
        for it in items:
            ti_lines = wrap_by_px(str(it.get("title") or ""), iw, ti_fs, max_lines=2) or [""]
            tx_lines = wrap_by_px(str(it.get("text") or ""), iw, tx_fs, max_lines=3) or [""]
            cells.append((ti_lines, tx_lines))
        ti_rows = max(len(a) for a, _b in cells)
        tx_rows = max(len(b) for _a, b in cells)
        row_h = 12 + ti_rows * ti_fs * 1.18 + 8 + tx_rows * tx_lh + 12
        for k, (ti_lines, tx_lines) in enumerate(cells):
            r, c = divmod(k, cols)
            x = PAD + c * (cw + cgap)
            yy = y + r * (row_h + 14)
            out.append(
                f'<rect x="{x:.1f}" y="{yy:.1f}" width="{cw:.1f}" height="{row_h:.1f}" '
                f'rx="9" fill="var(--ldp-surface)" stroke="var(--ldp-line-soft)"/>'
            )
            ty = yy + 12 + ti_fs * 0.82
            for ln in ti_lines:
                out.append(
                    f'<text x="{x + 13:.1f}" y="{ty:.1f}" font-size="{ti_fs:.0f}" '
                    f'font-weight="600" fill="var(--ldp-text-mid)">{esc(ln)}</text>'
                )
                ty += ti_fs * 1.18
            ty2 = ty + 8 + tx_fs * 0.82
            for ln in tx_lines:
                out.append(
                    f'<text x="{x + 13:.1f}" y="{ty2:.1f}" font-size="{tx_fs:.0f}" '
                    f'fill="var(--ldp-text-soft)">{esc(ln)}</text>'
                )
                ty2 += tx_lh
        rows = (len(cells) + cols - 1) // cols
        y += rows * row_h + (rows - 1) * 14 + GAP

    # ---------- L4 主线路径 ----------
    if path:
        n = len(path)
        agap = 34.0
        nw = (CW - agap * (n - 1)) / n
        p_fs = 15.0
        p_lh = p_fs * 1.18
        plines = [
            wrap_by_px(str(p.get("label") or ""), nw - 18.0, p_fs, max_lines=2) or [""]
            for p in path
        ]
        prows = max(len(x) for x in plines)
        node_h = 16 + prows * p_lh + 14
        for i, p in enumerate(path):
            x = PAD + i * (nw + agap)
            out.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{nw:.1f}" height="{node_h:.1f}" '
                f'rx="9" fill="var(--ldp-tint-a)" stroke="var(--ldp-line-strong)"/>'
            )
            ty = y + 16 + p_fs * 0.82
            for ln in plines[i]:
                out.append(
                    f'<text x="{x + nw / 2:.1f}" y="{ty:.1f}" text-anchor="middle" '
                    f'font-size="{p_fs:.0f}" fill="var(--ldp-text-mid)">{esc(ln)}</text>'
                )
                ty += p_lh
            if i < n - 1:
                ax1 = x + nw + 8.0
                ax2 = x + nw + agap - 8.0
                ay = y + node_h / 2.0
                out.append(
                    f'<line x1="{ax1:.1f}" y1="{ay:.1f}" x2="{ax2 - 7:.1f}" y2="{ay:.1f}" '
                    f'stroke="var(--ldp-line-strong)" stroke-width="2"/>'
                )
                out.append(
                    f'<polygon points="{ax2:.1f},{ay:.1f} {ax2 - 8:.1f},{ay - 5:.1f} '
                    f'{ax2 - 8:.1f},{ay + 5:.1f}" fill="var(--ldp-line-strong)"/>'
                )
        y += node_h

    height = y + PAD
    parts = [_svg_open(f"0 0 {W:.0f} {height:.0f}", spec.get("data-visual-title") or "总览")]
    parts.extend(out)
    parts.append("</svg>")
    return "".join(parts)


BUILDERS = {
    "时间线": svg_timeline,
    "总览": svg_overview,
    "流程": svg_flow,
    "关系机制": svg_mechanism,
    "对照": html_compare,
    "账本铭牌": html_ledger,
    "分层架构": html_layers,
    "叙事块": html_narrative,
    "交互": html_interactive,
    "配速条": html_pace,
    "并置对比": html_para,
    "多栏裁定": html_ms,
    "比例柱": html_cbar,
    "步骤卡": html_steps,
    "话术拆解": html_rev,
    "情境卡": html_ctx,
    "分支卡": html_br,
    # v4.34 P3 新增 8 族
    "阶梯递进": html_stair,
    "闭环流程": html_loop,
    "汇流机制": html_confluence,
    "辐射拓扑": html_hub,
    "卡片矩阵": html_cards,
    "实比柱": html_rbar,
    "上下文块": html_context,
    "路径链": html_path,
}


# ---------------------------------------------------------------------------
# figure 装配
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# 形态变体 builder（shape → 版式变体）
#
# 约定：变体只改**版式**（几何 / 节点顺序 / 强调方式），不改任何可见标签内容
#       —— 标签仍逐字取自 spec.data，不新增、不改写。
# ---------------------------------------------------------------------------


def svg_timeline_scale(spec: dict) -> str:
    """时间线·刻度尺变体：等距刻度 + 下方标签（无节点圆点）。"""
    nodes = spec["data"]["nodes"]
    n = len(nodes)
    width = 900
    pad = 80
    axis_y = 70
    span = (width - 2 * pad) / max(1, n - 1)
    label_lines = max((len(_wrap(nd.get("label", ""), 12)) for nd in nodes), default=1)
    height = axis_y + 40 + label_lines * 22 + 18

    out = [_svg_open(f"0 0 {width} {height}", spec.get("title", "时间线"))]
    out.append(
        f'<line x1="{pad - 40}" y1="{axis_y}" x2="{width - pad + 40}" y2="{axis_y}" '
        f'stroke="#c3d0e0" stroke-width="2"/>'
    )
    for i, node in enumerate(nodes):
        x = pad + i * span
        out.append(
            f'<line x1="{x:.1f}" y1="{axis_y - 12}" x2="{x:.1f}" y2="{axis_y + 12}" '
            f'stroke="#9fb6d0" stroke-width="2"/>'
        )
        out.append(
            f'<text x="{x:.1f}" y="{axis_y + 32}" text-anchor="middle" '
            f'font-size="14" font-weight="600" fill="#5a6b7f">{esc(node.get("time", ""))}</text>'
        )
        for j, ln in enumerate(_wrap(node.get("label", ""), 12)):
            out.append(
                f'<text x="{x:.1f}" y="{axis_y + 56 + j * 22}" text-anchor="middle" '
                f'font-size="15" fill="#333">{esc(ln)}</text>'
            )
    out.append("</svg>")
    return "".join(out)


def svg_timeline_milestone(spec: dict) -> str:
    """时间线·里程碑变体：竖杆 + 菱形旗标（时间在轴下方）。"""
    nodes = spec["data"]["nodes"]
    n = len(nodes)
    width = 900
    pad = 90
    axis_y = 150
    span = (width - 2 * pad) / max(1, n - 1)
    label_lines = max((len(_wrap(nd.get("label", ""), 10)) for nd in nodes), default=1)
    height = axis_y + 42 + label_lines * 22 + 18

    out = [_svg_open(f"0 0 {width} {height}", spec.get("title", "时间线"))]
    out.append(
        f'<line x1="{pad - 50}" y1="{axis_y}" x2="{width - pad + 50}" y2="{axis_y}" '
        f'stroke="#c3d0e0" stroke-width="2"/>'
    )
    for i, node in enumerate(nodes):
        x = pad + i * span
        out.append(
            f'<line x1="{x:.1f}" y1="{axis_y - 54}" x2="{x:.1f}" y2="{axis_y}" '
            f'stroke="#7f9dc4" stroke-width="2"/>'
        )
        out.append(
            f'<polygon points="{x:.1f},{axis_y - 64} {x + 11:.1f},{axis_y - 51} '
            f'{x:.1f},{axis_y - 38} {x - 11:.1f},{axis_y - 51}" fill="#1a4480"/>'
        )
        out.append(
            f'<text x="{x:.1f}" y="{axis_y + 30}" text-anchor="middle" '
            f'font-size="16" font-weight="700" fill="#003070">{esc(node.get("time", ""))}</text>'
        )
        for j, ln in enumerate(_wrap(node.get("label", ""), 10)):
            out.append(
                f'<text x="{x:.1f}" y="{axis_y + 54 + j * 22}" text-anchor="middle" '
                f'font-size="14" fill="#333">{esc(ln)}</text>'
            )
    out.append("</svg>")
    return "".join(out)


def svg_timeline_stage(spec: dict) -> str:
    """时间线·阶段变体：分段色带（阶段块高度递增，取代节点圆点）。"""
    nodes = spec["data"]["nodes"]
    n = len(nodes)
    width = 900
    pad = 70
    base_y = 190
    span = (width - 2 * pad) / max(1, n)
    label_lines = max((len(_wrap(nd.get("label", ""), 10)) for nd in nodes), default=1)
    height = base_y + 36 + label_lines * 22 + 18

    out = [_svg_open(f"0 0 {width} {height}", spec.get("title", "时间线"))]
    for i, node in enumerate(nodes):
        x = pad + i * span
        w = span * 0.72
        h = 26 + i * 22
        out.append(
            f'<rect x="{x:.1f}" y="{base_y - h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="6" '
            f'fill="#eef4fb" stroke="#1a4480" stroke-width="1.6"/>'
        )
        out.append(
            f'<text x="{x + w / 2:.1f}" y="{base_y - h / 2:.1f}" text-anchor="middle" '
            f'font-size="13" font-weight="600" fill="#003070">{esc(node.get("time", ""))}</text>'
        )
        for j, ln in enumerate(_wrap(node.get("label", ""), 10)):
            out.append(
                f'<text x="{x + w / 2:.1f}" y="{base_y + 28 + j * 22}" text-anchor="middle" '
                f'font-size="14" fill="#333">{esc(ln)}</text>'
            )
    out.append(
        f'<line x1="{pad - 30}" y1="{base_y}" x2="{width - pad + 30}" y2="{base_y}" '
        f'stroke="#c3d0e0" stroke-width="2"/>'
    )
    out.append("</svg>")
    return "".join(out)


def html_compare_twocol(spec: dict) -> str:
    """对照·两栏变体：两列有序清单（列式排布，取代默认的条目块）。"""
    left = spec["data"]["left"]
    right = spec["data"]["right"]
    parts = ['<div class="fig-two fig-cmp-col">']
    for side in (left, right):
        parts.append("<div>")
        if side.get("title"):
            parts.append(f'<h4 class="fig-cmp-h">{esc(side["title"])}</h4>')
        items = side.get("items", [])
        if items:
            parts.append("<ol>")
            for it in items:
                parts.append(f"<li>{esc(it)}</li>")
            parts.append("</ol>")
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_compare_groups(spec: dict) -> str:
    """对照·逐条变体：左右逐条并排成对（行式排布）。"""
    left = spec["data"]["left"]
    right = spec["data"]["right"]
    li = list(left.get("items", []))
    ri = list(right.get("items", []))
    rows = max(len(li), len(ri))
    parts = ['<div class="fig-cmp-groups">']
    if left.get("title") or right.get("title"):
        parts.append(
            f'<div class="fig-cmp-head"><span>{esc(left.get("title", ""))}</span>'
            f'<span>{esc(right.get("title", ""))}</span></div>'
        )
    for i in range(rows):
        l = li[i] if i < len(li) else ""
        r = ri[i] if i < len(ri) else ""
        parts.append(
            f'<div class="fig-cmp-row"><span class="l">{esc(l)}</span>'
            f'<span class="r">{esc(r)}</span></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def html_cbar_bar(spec: dict) -> str:
    """比例柱 / 实比柱·横条变体：横向条（宽度按数值比例）。"""
    bars = spec["data"]["bars"]
    levels = {"low": 33.0, "mid": 66.0, "high": 100.0}
    vals: list[float] = []
    for b in bars:
        num = parse_figure_number(b.get("value"))
        if num is not None:
            vals.append(float(num))
        else:
            vals.append(levels.get(b.get("level", ""), 0.0))
    top = max(vals) if vals else 0.0
    parts = ['<div class="fig-hbars">']
    for b, v in zip(bars, vals):
        pct = (v / top * 100) if top else 100.0
        parts.append(
            f'<div class="fig-hbar"><span class="fig-hbar-lbl">{esc(b.get("label", ""))}</span>'
            f'<span class="fig-hbar-track"><span class="fig-hbar-fill" '
            f'style="width:{pct:.1f}%"></span></span>'
            f'<span class="fig-hbar-val">{esc(b.get("value", ""))}</span></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def svg_flow_numbered(spec: dict) -> str:
    """流程·编号变体：编号方块（无箭头连线）。"""
    steps = spec["data"]["steps"]
    per_row = 4 if len(steps) > 4 else max(1, len(steps))
    rows = [steps[i : i + per_row] for i in range(0, len(steps), per_row)]

    box_w, box_h, gap = 172, 78, 46
    width = per_row * box_w + (per_row - 1) * gap + 40
    row_h = box_h + 46
    height = len(rows) * row_h + 16

    out = [_svg_open(f"0 0 {width} {height}", spec.get("title", "流程"))]
    for r, row in enumerate(rows):
        y = 14 + r * row_h
        for c, step in enumerate(row):
            x = 20 + c * (box_w + gap)
            out.append(
                f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="10" '
                f'fill="#f4f8fd" stroke="#9fb6d0" stroke-width="1.5"/>'
            )
            out.append(
                f'<circle cx="{x + 24}" cy="{y + box_h / 2:.1f}" r="14" fill="#1a4480"/>'
            )
            out.append(
                f'<text x="{x + 24}" y="{y + box_h / 2 + 5:.1f}" text-anchor="middle" '
                f'font-size="14" font-weight="700" fill="#ffffff">'
                f"{c + 1 + r * per_row}</text>"
            )
            label = step.get("label", "") if isinstance(step, dict) else str(step)
            hint = step.get("hint", "") if isinstance(step, dict) else ""
            for j, ln in enumerate(_wrap(label, 10, max_lines=2)):
                out.append(
                    f'<text x="{x + 46}" y="{y + box_h / 2 - 6 + j * 21:.1f}" '
                    f'font-size="15" font-weight="600" fill="#003070">{esc(ln)}</text>'
                )
            if hint:
                out.append(
                    f'<text x="{x + 46}" y="{y + box_h / 2 + 24:.1f}" '
                    f'font-size="12" fill="#6b7c90">{esc(hint)}</text>'
                )
    out.append("</svg>")
    return "".join(out)


def html_steps_numbered(spec: dict) -> str:
    """步骤卡·编号变体：编号行（竖排，取代默认的圆点列表）。"""
    steps = spec["data"]["steps"]
    parts = ['<div class="fig-steps-num">']
    for i, s in enumerate(steps):
        title = s.get("title", "") if isinstance(s, dict) else str(s)
        detail = s.get("detail", "") if isinstance(s, dict) else ""
        parts.append(
            f'<div class="fig-steps-num-row"><span class="no">{i + 1}</span>'
            f'<span class="tx">{esc(title)}</span>'
            + (f'<span class="dt">{esc(detail)}</span>' if detail else "")
            + "</div>"
        )
    parts.append("</div>")
    return "".join(parts)


def html_ledger_clause(spec: dict) -> str:
    """账本铭牌·条款变体：逐条列示（取代默认的指标卡阵列）。"""
    plaques = spec["data"]["plaques"]
    parts = ['<div class="fig-plaques">']
    for p in plaques:
        parts.append('<div class="fig-plaque-clause">')
        if p.get("label"):
            parts.append(f'<div class="lb">{esc(p["label"])}</div>')
        if p.get("value"):
            parts.append(f'<div class="vl">{esc(p["value"])}</div>')
        if p.get("note"):
            parts.append(f'<div class="nt">{esc(p["note"])}</div>')
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


def html_ledger_numeric(spec: dict) -> str:
    """账本铭牌·数值变体：纯数值大排（标签降级为脚注）。"""
    plaques = spec["data"]["plaques"]
    parts = ['<div class="fig-numbers">']
    for p in plaques:
        parts.append(
            f'<div class="fig-num"><div class="v">{esc(p.get("value", ""))}</div>'
            f'<div class="l">{esc(p.get("label", ""))}</div></div>'
        )
    parts.append("</div>")
    return "".join(parts)


# 专属变体：(族, 变体) → builder；数据不兼容时由 render_figure 回落到该族默认 builder
VARIANT_BUILDERS: dict[tuple[str, str], object] = {
    ("时间线", "scale"): svg_timeline_scale,
    ("时间线", "milestone"): svg_timeline_milestone,
    ("时间线", "stage"): svg_timeline_stage,
    ("对照", "dualcard"): html_compare,
    ("对照", "twocol"): html_compare_twocol,
    ("对照", "group"): html_compare_groups,
    ("比例柱", "bar"): html_cbar_bar,
    ("实比柱", "bar"): html_cbar_bar,
    ("流程", "numbered"): svg_flow_numbered,
    ("步骤卡", "numbered"): html_steps_numbered,
    ("账本铭牌", "clause"): html_ledger_clause,
    ("账本铭牌", "policy"): html_ledger_clause,
    ("账本铭牌", "numeric"): html_ledger_numeric,
    ("关系机制", "conf"): html_confluence,
    ("关系机制", "loop"): html_loop,
}


_TIMELINE_SENTENCEISH_RE = re.compile(
    r"[。？！?!；;，,]|(?:了|吗|呢|吧|啊|我们|你们|他们|这个|那个|因为|所以|可以|应该|如何|怎么|什么)"
)


def _timeline_time_problem(t: str) -> str:
    """时间线节点的 time 必须是短的时间点/阶段名（v5.7），不得是整句或口语残句。"""
    raw = str(t or "").strip()
    plain = re.sub(r"\s+", "", raw)
    if not plain:
        return "time 为空"
    if re.search(r"[。？！?!；;]", raw):
        return f"time 不得是整句（含句末标点）：{raw[:20]}"
    has_digit = bool(re.search(r"\d", plain))
    if len(plain) > 12 or (len(plain) > 8 and not has_digit):
        return f"time 过长（{len(plain)} 字符，应 ≤8 汉字或 ≤12 含数字）：{raw[:20]}"
    if re.search(r"[，,、]", raw) and not has_digit:
        return f"time 不得是整句：{raw[:20]}"
    if _TIMELINE_SENTENCEISH_RE.search(raw):
        return f"time 疑似口语残句：{raw[:20]}"
    return ""


def validate_spec(spec: dict) -> str:
    """返回空串表示合法，否则返回错误原因。"""
    for attr in DATA_ATTRS:
        if not spec.get(attr):
            return f"missing {attr}"
    # v5.2 K1：逐图主题必须是 THEME_NAMES 里的预设名（空 = 继承整篇/默认）
    theme = str(spec.get("theme") or "").strip()
    if theme and theme not in THEME_NAMES:
        return f"unknown theme: {theme}"
    ftype, _design = split_shape(spec.get("data-visual-type", ""))
    if ftype not in FIG_TYPES:
        return f"unknown type: {spec.get('data-visual-type', '')}"
    data = spec.get("data") or {}
    for key in REQUIRED_DATA[ftype]:
        # G-48：交互族的 kind 可由 shape 形态说明推导 ⇒ 仅当推导不出时才强制 data.kind
        if ftype == "交互" and key == "kind" and interactive_kind(spec):
            continue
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
    if ftype == "交互":
        kind = interactive_kind(spec)
        if kind not in INTERACTIVE_ALL_KINDS:
            return f"interactive kind unsupported: {kind or '(空)'}"
        if kind == "折叠":
            if not (data.get("items") or data.get("content") or data.get("summary")):
                return "interactive fold needs items/content/summary"
        elif kind == "切换":
            if not (data.get("off") and data.get("on")):
                return "interactive toggle needs both off and on states"
        elif kind == "提示":
            if not (data.get("tips") or (data.get("label") and data.get("text"))):
                return "interactive hint needs tips"
        elif kind == "标签页":
            tabs = data.get("tabs") or []
            if len(tabs) < 2 or not all(
                isinstance(t, dict) and t.get("label") and t.get("text") for t in tabs
            ):
                return "interactive tabs needs >= 2 tabs with label and text"
        elif kind == "翻面":
            if not (data.get("front") and data.get("back")):
                return "interactive flip needs both front and back"
        elif kind == "清单":
            if not data.get("items"):
                return "interactive checklist needs items"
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
    # v4.34 P3 新增 8 族的最小规模门槛 + 结构门槛
    if ftype == "阶梯递进" and len(data["steps"]) < 3:
        return "stair needs >= 3 steps"
    if ftype == "闭环流程":
        if len(data["nodes"]) < 2:
            return "loop needs >= 2 nodes"
        if not _has_reciprocal(data["edges"]):
            return "loop needs a reciprocal edge pair（双向闭环）"
    if ftype == "汇流机制":
        if len(data["nodes"]) < 3:
            return "confluence needs >= 3 nodes"
        if not _has_converging(data["nodes"], data["edges"]):
            return "confluence needs >= 2 sources converging into one target"
    if ftype == "辐射拓扑":
        if not (data.get("center") or {}).get("label"):
            return "hub needs a center label"
        if len(data.get("spokes") or []) < 3:
            return "hub needs >= 3 spokes"
    if ftype == "卡片矩阵" and len(data["cards"]) < 3:
        return "cards needs >= 3 cards"
    if ftype == "实比柱":
        if len(data["bars"]) < 2:
            return "rbar needs >= 2 bars"
        for bar in data["bars"]:
            if parse_figure_number(bar.get("value")) is None:
                return "rbar needs numeric values（真实比例不能靠模糊量）"
    if ftype == "上下文块":
        if len(data["blocks"]) < 2:
            return "ctxblock needs >= 2 blocks"
        for blk in data["blocks"]:
            if blk.get("kind") not in ("repeat", "new"):
                return "ctxblock kind must be repeat/new"
    if ftype == "路径链" and len(data["path"]) < 3:
        return "path needs >= 3 nodes"
    # ---- v5.11：总览（聚合图元）最小规模门槛 ----
    if ftype == "总览":
        if not str((data.get("thesis") or {}).get("text") or "").strip():
            return "overview needs thesis.text"
        if len(data.get("metrics") or []) < 3:
            return "overview needs >= 3 metrics"
        if len(data.get("items") or []) < 3:
            return "overview needs >= 3 items"
        if len(data.get("path") or []) < 3:
            return "overview needs >= 3 path nodes"
    # ---- v5.7：图注 / 结论段去过程化（与 V19 同源策略）----
    if spec.get("caption") is not None:
        probs = note_problems(str(spec.get("caption") or ""))
        if probs:
            return "caption 含笔记处理过程话术（" + "/".join(probs[:4]) + "）"
    if spec.get("insight") is not None and str(spec.get("insight") or "").strip():
        probs = note_problems(str(spec.get("insight") or ""))
        if probs:
            return "insight 含笔记处理过程话术（" + "/".join(probs[:4]) + "）"
    # ---- v5.7：时间线数据契约（短标签 + 不得整句）----
    if ftype == "时间线":
        nodes = data.get("nodes") or []
        if len(nodes) > 6:
            return "timeline supports 3–6 nodes（超过 6 个节点请拆图或改用流程族）"
        for i, nd in enumerate(nodes, 1):
            time_raw = str((nd or {}).get("time") or "").strip()
            err = _timeline_time_problem(time_raw)
            if err:
                return f"timeline node#{i} {err}"
            lab = str((nd or {}).get("label") or "").strip()
            if len(re.sub(r"\s+", "", lab)) > 18:
                return f"timeline node#{i} label 过长（应 ≤18 汉字）"
    return ""


def render_figure(spec: dict) -> str:
    """装配成完整的 <figure> 块（单行式可解析，块内无空行）。

    P4-1：**安全查表** —— 族没有 builder 时返回空串（不抛 KeyError、不中断整篇渲染）；
    跳过原因由 build_output 写进 `--report`。

    v5.1 W1 · 契约 v2：
    - ``data-visual-type`` 承载「族名｜形态说明」，另出 ``data-visual-design``（尾串）；
    - 形态说明命中形态变体（专属变体优先 ⇒ 通用变体层），产出**可观察的版式差异**；
    - 新契约图元的 SVG 走 token 层（V16：块内不留硬编码色值）；
    - ``insight`` 渲染成 ``<div class="fig-insight">``（结论段），图注仍只出一份。
    老图元（无 shape）输出与改动前逐字一致。
    """
    raw_type = spec.get("data-visual-type", "")
    family, design = split_shape(raw_type)
    builder = BUILDERS.get(family)
    if builder is None:
        return ""
    variant = resolve_variant(family, design)
    vbuilder = VARIANT_BUILDERS.get((family, variant))
    inner = (vbuilder or builder)(spec)
    uid = slugify(spec.get("data-visual-id", "") or "fig")
    inner = re.sub(r"ldpArrow2\b", f"ldpArrow2-{uid}", inner)
    inner = re.sub(r"ldpArrow\b", f"ldpArrow-{uid}", inner)
    if design:
        # 新契约图元：SVG 走 token 层 + 变体包裹层（版式差异可观察）
        inner = _tokenize_paint(inner)
        # v5.11：无变体族（总览）不套包裹层 —— 避免通用变体的装饰（如 custom 虚线强调边）
        if variant:
            inner = f'<div class="fig-v-{esc(variant)}">{inner}</div>'
    # v5.2 K1：逐图主题（figure 级 token 预设作用域；缺省 / default ⇒ 不加 class）
    theme = str(spec.get("theme") or "").strip()
    theme_cls = f" ldp-theme-{theme}" if theme in THEME_NAMES and theme != "default" else ""
    # v5.2 K2：图号（仅编号模式注入 _number；缺省不输出，旧产物逐字不变）
    number = spec.get("_number")
    num_attrs = ""
    if number:
        n = int(number)
        num_attrs = f' id="fig-{n}" data-figure-number="{n}"'
    attrs = " ".join(f'{a}="{esc(spec[a])}"' for a in DATA_ATTRS)
    # design 是**额外属性**（不进 DATA_ATTRS：老图元的 5 属性校验不能被撑破）
    attrs += f' data-visual-design="{esc(design)}"'
    if design and variant:
        attrs += f' data-visual-variant="{esc(variant)}"'
    # v5.11：聚合图元（role="overview"）额外输出 role / basis 两个属性
    #   —— basis 是逐条依据的 JSON 序列化，供 V21「聚合图元逐项有据」判定。
    role = str(spec.get("role") or "").strip()
    if role:
        attrs += f' data-visual-role="{esc(role)}"'
    basis_payload = spec.get("_basis")
    if basis_payload:
        attrs += f' data-visual-basis="{esc(basis_payload)}"'
    # 图注回落链：caption → note → relation → title（caption 是可选新字段，向后兼容）
    # 显式 caption="" ⇒ 作者主动不要图注：输出空 figcaption[hidden]（V3 仍见 <figcaption> 标签）
    if "caption" in spec:
        note = str(spec.get("caption") or "").strip()
    else:
        note = (
            spec.get("note")
            or spec.get("data-visual-relation")
            or spec.get("data-visual-title")
        )
    insight = str(spec.get("insight") or "").strip()
    insight_html = f'<div class="fig-insight">{esc(insight)}</div>' if insight else ""
    note_html = (
        f'<figcaption class="fig-note">{esc(note)}</figcaption>'
        if note
        else '<figcaption class="fig-note" hidden></figcaption>'
    )
    return (
        f'<figure class="figbox{theme_cls}"{num_attrs} {attrs}>'
        f"{inner}"
        f"{insight_html}"
        f"{note_html}"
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
    """有序列表 ⇒ 流程（带箭头）/ 分层架构（层式短标签）/ 步骤卡（兜底）。"""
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
    # 拆「标签：说明 / 标签——说明」
    titles: list[str] = []
    details: list[str] = []
    for body in items:
        title, detail = body, ""
        m2 = _LABEL_COLON_RE.match(body)
        if m2 and len(m2.group(1)) <= 24:
            title, detail = m2.group(1).strip(), m2.group(2).strip()
        else:
            m3 = re.match(r"^(.{2,24}?)\s*——\s*(.+)$", body)
            if m3:
                title, detail = m3.group(1).strip(), m3.group(2).strip()
        titles.append(title)
        details.append(detail)
    # 分层架构：每条都是「层式短标签（≤8 字，以「层/梯队/层级」收尾）：说明」
    if (
        details
        and all(details)
        and all(_LAYER_LABEL_RE.match(t) for t in titles)
        and len(titles) == len(items)
    ):
        layers = [{"name": t, "items": [d]} for t, d in zip(titles, details)]
        return {
            "data-visual-type": "分层架构",
            "data-visual-title": titles[0],
            "data-visual-relation": " / ".join(titles[:5]),
            "data-visual-source": block[0].strip(),
            "data": {"layers": layers},
            "_anchor": index,
        }
    # v4.33：无箭头 ⇒ 步骤卡（标题：说明 / 标题——说明）
    cards = [
        {"title": t[:40], "detail": d[:90]} for t, d in zip(titles, details)
    ]
    return {
        "data-visual-type": "步骤卡",
        "data-visual-title": "步骤",
        "data-visual-relation": " / ".join(c["title"] for c in cards[:5]),
        "data-visual-source": block[0].strip(),
        "data": {"steps": cards},
        "_anchor": index,
    }


def _parse_bullet_items(block: list[str]) -> list[dict] | None:
    """把 bullet 块拆成条目（支持多行条目：缩进续行并入上一条）。"""
    items: list[dict] = []
    for line in block:
        m = re.match(r"^\s*[-*+]\s+(.*)$", line)
        if m:
            items.append({"raw": line, "body": m.group(1).strip()})
        elif items and line.strip():
            # 多行条目：续行并入上一条（正文里「要点：说明」常折行）
            items[-1]["raw"] += "\n" + line
            items[-1]["body"] = (items[-1]["body"] + " " + line.strip()).strip()
        else:
            return None
    return items or None


def _detect_from_bullets(
    block: list[str], index: int, min_hits: int = 3, intro: str = ""
) -> dict | None:
    """无序列表 ⇒ 账本铭牌（指标：数值）/ 情境卡（标签：说明）/ 分支卡（纯清单）。

    v4.33 旧行为：全部条目都是「标签：说明」且 ≥3 条 ⇒ 情境卡。
    P2-3 放宽：**部分命中也用**（≥min_hits 条命中即可），未命中的条目不硬凑。
    """
    items = _parse_bullet_items(block)
    if not items or len(items) < 2:
        return None
    hits: list[dict] = []
    num_hits: list[dict] = []
    for it in items:
        m2 = _LABEL_COLON_RE.match(it["body"])
        if not m2:
            continue
        label, val = m2.group(1).strip(), m2.group(2).strip()
        rec = {"raw": it["raw"], "label": label, "value": val}
        hits.append(rec)
        if _is_numberish(val):
            num_hits.append(rec)
    # 账本铭牌：全部条目都是「指标：数值」且 ≥3 条
    if len(num_hits) == len(items) and len(num_hits) >= 3:
        plaques = [{"value": h["value"], "label": h["label"], "note": ""} for h in num_hits]
        return {
            "data-visual-type": "账本铭牌",
            "data-visual-title": intro or num_hits[0]["label"],
            "data-visual-relation": " / ".join(h["label"] for h in num_hits[:5]),
            "data-visual-source": num_hits[0]["raw"].splitlines()[0].strip(),
            "data": {"plaques": plaques},
            "_anchor": index,
        }
    # 情境卡：命中「标签：说明」的条目 ≥min_hits（部分命中亦可）
    if len(hits) >= min_hits:
        chips = [{"label": h["label"], "text": h["value"][:70]} for h in hits]
        return {
            "data-visual-type": "情境卡",
            "data-visual-title": intro or "情境",
            "data-visual-relation": " / ".join(c["label"] for c in chips[:5]),
            "data-visual-source": hits[0]["raw"].splitlines()[0].strip(),
            "data": {"chips": chips},
            "_anchor": index,
        }
    # 分支卡：纯清单（无「标签：说明」形态）≥3 条 —— 并列选项，不伪造次序
    if len(items) >= 3:
        cards = []
        for it in items:
            title, desc = it["body"], ""
            m2 = _LABEL_COLON_RE.match(it["body"])
            if m2:
                title, desc = m2.group(1).strip(), m2.group(2).strip()
            cards.append({"title": title[:40], "desc": desc[:90]})
        return {
            "data-visual-type": "分支卡",
            "data-visual-title": intro or "清单",
            "data-visual-relation": " / ".join(c["title"] for c in cards[:5]),
            "data-visual-source": items[0]["raw"].splitlines()[0].strip(),
            "data": {"cards": cards},
            "_anchor": index,
        }
    return None


def _head_snippet(text: str, limit: int = 60) -> str:
    """取首段前 ≤limit 字符的前缀，且**尽量切在自然边界**（句读）。

    v4.34 D3：写溯源串时硬截 60 字会把**半个词**带进图元
    （recap 门禁 R11 判红；真实产物里出现过 7 处）。
    ⇒ 规则：只在**首行内**切（绝不跨行 ⇒ 溯源串仍是原文的连续逐字子串），
    且优先切在句读（。！？；：）后面；首行内没有可用句读就照旧截断（由 R11 兜底）。
    """
    s = (text or "").strip()
    if "\n" in s[: limit + 1]:
        return s[:limit]  # 跨行 ⇒ 保持原样（_verbatim_source 会退回整行）
    if len(s) <= limit:
        return s
    head = s[:limit]
    idx = max(head.rfind(ch) for ch in "。！？；：")
    if idx >= 12:
        return head[: idx + 1].strip()
    return head


def _verbatim_source(sentence: str, raw: list[str] | None) -> str:
    """挑一个**在原文里逐字出现**的溯源串：优先句子本身，其次整段原文行。

    红线（v4.29 修）：返回值必须是原文的**连续、逐字、未加工**子串 ⇒
    **绝不返回跨行拼接串**（join 之后不再是原文子串：换行符不同 / 行不连续都会失配）。
    兜底取 raw 里最长的一行原样（单行 ⇒ 必定是原文连续子串）。
    """
    s = (sentence or "").strip()
    if not raw:
        return s
    joined = "\n".join(raw)
    if s and s in joined:
        return s
    for ln in raw:
        if s and s in ln:
            return ln.strip()
    return max(raw, key=len).strip()


def _clauses(text: str) -> list[str]:
    """把段落切成短句（句号/分号/换行/逗号级），每条都逐字来自原文。"""
    out: list[str] = []
    for part in re.split(r"[；;。！？!?\n]", text):
        for sub in re.split(r"[，,]", part):
            s = sub.strip()
            if s:
                out.append(s)
    return out


def _detect_from_paragraph(text: str, index: int, raw: list[str] | None = None) -> dict | None:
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
        "data-visual-source": _verbatim_source(sentence, raw),
        "data": {"nodes": nodes},
        "_anchor": index,
    }


def _quote_source_line(block: list[str]) -> str:
    """引用块的逐字溯源串：取**第一段非空正文行**（去掉 `> ` 前缀）。

    红线：溯源串必须是源文本里**连续、逐字、未加工**的子串。跨行拼接（join）
    会破坏连续性 ⇒ 不用；取不到正文行就返回空串（宁缺毋滥 ⇒ 不出这个图元）。
    """
    for ln in block:
        t = re.sub(r"^\s*>\s?", "", ln).strip()
        if t:
            return t
    return ""


def _detect_from_quote(block: list[str], index: int) -> dict | None:
    """引用块（`>` 开头）⇒ 叙事块（引述 + 归属 + 要点）。

    v4.34（红线·溯源逐字）：**编者批注块**（`> [!insight]` / `> [!quote]` /
    `> [!note]` 等 `[!xxx]` 标记）是 recap 的语义标注层、属改写产物，**不是原文引述**
    —— 它的正文不可能在原始长文里逐字出现。⇒ 整块跳过，不出图元
    （宁缺毋滥 > 密度）。纯引述块（无 `[!...]` 标记）才产出叙事块。
    """
    if any(re.match(r"^\s*>\s*\[!", ln) for ln in block):
        return None
    texts = []
    for line in block:
        t = re.sub(r"^\s*>\s?", "", line).strip()
        if t:
            texts.append(t)
    if not texts:
        return None
    attribution = ""
    # 归属：末行形如「—— 王振」
    if len(texts) >= 2:
        m = re.match(r"^[—–\-]{1,2}\s*(\S.{0,19})$", texts[-1])
        if m:
            attribution = m.group(1).strip()
            texts = texts[:-1]
    quote = " ".join(texts)
    if not attribution:
        m = re.search(r"[—–]\s*([^\s，。；：、]{1,12})[。.]?$", quote)
        if m:
            attribution = m.group(1)
            quote = quote[: m.start()].strip()
    # 要点：块内形如「要点：…」「结论：…」的行
    point = ""
    for t in texts[1:]:
        m2 = re.match(r"^(要点|结论|观点|小结|启示)\s*[：:]\s*(.+)$", t)
        if m2:
            point = m2.group(2).strip()
            break
    if len(quote) < 8:
        return None
    return {
        "data-visual-type": "叙事块",
        "data-visual-title": attribution or "引述",
        "data-visual-relation": point or attribution or quote[:20],
        "data-visual-source": _quote_source_line(block),
        "data": {"quote": quote, "attribution": attribution, "point": point},
        "_anchor": index,
    }


def _detect_from_ordinal(text: str, index: int, raw: list[str] | None = None) -> dict | None:
    """段落里的「首先…其次…最后…」序号推进 ⇒ 流程。"""
    marks: list[tuple[int, int]] = []
    for m in _ORDER_RE.finditer(text):
        s = m.start()
        if s > 0 and text[s - 1] not in " 　，,。；;、\n":
            continue  # 标记必须位于句首或分隔符之后（「最后悔」不算序号）
        marks.append((s, m.end()))
    if len(marks) < 3:
        return None
    steps: list[dict] = []
    for i, (_s, e) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        body = text[e:end].strip(" 　，,。.、;；:：")
        if len(body) < 2:
            continue
        steps.append({"label": body[:40]})
    if len(steps) < 3:
        return None
    return {
        "data-visual-type": "流程",
        "data-visual-title": "流程",
        "data-visual-relation": " -> ".join(s["label"][:12] for s in steps[:5]),
        "data-visual-source": _verbatim_source(_head_snippet(text), raw),
        "data": {"steps": steps},
        "_anchor": index,
    }


def _detect_from_compare(text: str, index: int, raw: list[str] | None = None) -> dict | None:
    """「A vs B / A 与 B 的差别」对照句 ⇒ 对照（各 ≥2 条）/ 多栏裁定（各 ≥1 条）。"""
    m = _CMP_VS_RE.search(text) or _CMP_DIFF_RE.search(text)
    if not m:
        return None
    a, b = m.group(1).strip(), m.group(2).strip()
    pronouns = {"它", "他", "她", "这", "那", "此", "该", "其", "他们", "它们"}
    if not a or not b or a == b or a in pronouns or b in pronouns:
        return None
    left: list[str] = []
    right: list[str] = []
    for c in _clauses(text):
        ha, hb = a in c, b in c
        if ha and hb:
            continue
        if ha or "前者" in c:
            left.append(c)
        elif hb or "后者" in c:
            right.append(c)
    source = _verbatim_source(_head_snippet(text), raw)
    if len(left) >= 2 and len(right) >= 2:
        return {
            "data-visual-type": "对照",
            "data-visual-title": f"{a} vs {b}",
            "data-visual-relation": f"{a} / {b}",
            "data-visual-source": source,
            "data": {
                "left": {"title": a, "items": left[:6]},
                "right": {"title": b, "items": right[:6]},
            },
            "_anchor": index,
        }
    if left and right:
        return {
            "data-visual-type": "多栏裁定",
            "data-visual-title": f"{a} vs {b}",
            "data-visual-relation": f"{a} / {b}",
            "data-visual-source": source,
            "data": {
                "left": {"tag": a, "items": left[:6]},
                "right": {"tag": b, "items": right[:6]},
            },
            "_anchor": index,
        }
    return None


def _detect_from_left_right(text: str, index: int, raw: list[str] | None = None) -> dict | None:
    """「左侧是…，右侧是…」对照句 ⇒ 多栏裁定。"""
    if not _CMP_LR_RE.search(text):
        return None
    left: list[str] = []
    right: list[str] = []
    for c in _clauses(text):
        hl = bool(re.search(r"左[侧边]", c))
        hr = bool(re.search(r"右[侧边]", c))
        if hl and not hr:
            left.append(c)
        elif hr and not hl:
            right.append(c)
    if not left or not right:
        return None
    return {
        "data-visual-type": "多栏裁定",
        "data-visual-title": "左右对照",
        "data-visual-relation": "左 / 右",
        "data-visual-source": _verbatim_source(_head_snippet(text), raw),
        "data": {
            "left": {"tag": "左侧", "items": left[:6]},
            "right": {"tag": "右侧", "items": right[:6]},
        },
        "_anchor": index,
    }


def _detect_from_circled(text: str, index: int, raw: list[str] | None = None) -> dict | None:
    """段落里的「①②③」圆圈序号 ⇒ 步骤卡。"""
    if not _CIRCLED_RE.search(text):
        return None
    parts = re.split(r"[①②③④⑤⑥⑦⑧⑨⑩]", text)
    steps: list[dict] = []
    for p in parts[1:]:
        s = p.strip(" 　，,。.、;；:：")
        if len(s) >= 2:
            steps.append({"title": s[:40]})
    if len(steps) < 3:
        return None
    return {
        "data-visual-type": "步骤卡",
        "data-visual-title": "步骤",
        "data-visual-relation": " / ".join(s["title"][:12] for s in steps[:5]),
        "data-visual-source": _verbatim_source(_head_snippet(text), raw),
        "data": {"steps": steps},
        "_anchor": index,
    }


def _detect_from_bold(text: str, index: int, raw: list[str] | None = None) -> dict | None:
    """段落里的「**加粗要点**：说明」⇒ 情境卡（≥2 条）。"""
    chips = []
    for m in _BOLD_COLON_RE.finditer(text):
        chips.append({"label": m.group(1).strip(), "text": m.group(2).strip()[:70]})
    if len(chips) < 2:
        return None
    return {
        "data-visual-type": "情境卡",
        "data-visual-title": "要点",
        "data-visual-relation": " / ".join(c["label"] for c in chips[:5]),
        "data-visual-source": _verbatim_source(_head_snippet(text), raw),
        "data": {"chips": chips},
        "_anchor": index,
    }


def _detect_from_terms(text: str, index: int, raw: list[str] | None = None) -> dict | None:
    """密度补齐档：段落里多行「术语：解释」⇒ 情境卡。"""
    chips = []
    for c in _clauses(text):
        m = _LABEL_COLON_RE.match(c)
        if m:
            chips.append({"label": m.group(1).strip(), "text": m.group(2).strip()[:70]})
    if len(chips) < 3:
        return None
    return {
        "data-visual-type": "情境卡",
        "data-visual-title": "术语",
        "data-visual-relation": " / ".join(c["label"] for c in chips[:5]),
        "data-visual-source": _verbatim_source(_head_snippet(text), raw),
        "data": {"chips": chips},
        "_anchor": index,
    }


def _detect_from_table_boost(block: list[str], index: int) -> dict | None:
    """密度补齐档：恰好 2 行 2 列的表 ⇒ 对照（两侧各 2 条）。"""
    header, body = _parse_table(block)
    if len(body) != 2:
        return None
    cols = max(len(r) for r in body)
    if cols != 2:
        return None
    left_items = [r[0] for r in body if r and r[0].strip()]
    right_items = [r[1] for r in body if len(r) > 1 and r[1].strip()]
    if len(left_items) < 2 or len(right_items) < 2:
        return None
    return {
        "data-visual-type": "对照",
        "data-visual-title": header[0] if header else "对照",
        "data-visual-relation": "左右对照",
        "data-visual-source": block[0].strip(),
        "data": {
            "left": {"title": header[0] if header else "", "items": left_items},
            "right": {"title": header[1] if len(header) > 1 else "", "items": right_items},
        },
        "_anchor": index,
    }


def _is_raw_html(line: str) -> bool:
    return bool(_RAW_HTML_RE.match(line.strip()))


def _bullet_block_end(lines: list[str], start: int) -> int:
    """无序列表块的结束行号（不含）：含缩进续行（多行条目）。"""
    j = start
    n = len(lines)
    while j < n:
        if re.match(r"^\s*[-*+]\s+", lines[j]):
            j += 1
            continue
        if (
            lines[j].strip()
            and re.match(r"^\s{2,}\S", lines[j])
            and not lines[j].strip().startswith("|")
            and not _is_raw_html(lines[j])
        ):
            j += 1  # 多行条目的续行
            continue
        break
    return j


def _next_is_figure(lines: list[str], j: int) -> bool:
    """块后面（跳过空行）是不是已有图元 ⇒ 幂等保护（不重复出图）。"""
    k = j
    n = len(lines)
    while k < n and not lines[k].strip():
        k += 1
    return k < n and lines[k].strip().startswith("<figure")


def _iter_blocks(lines: list[str]) -> list[dict]:
    """把 Markdown 切成块：表格 / 有序列表 / 无序列表 / 引用块 / 段落。"""
    blocks: list[dict] = []
    n = len(lines)
    first_nonempty = next((i for i, l in enumerate(lines) if l.strip()), -1)
    i = 0
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if _is_raw_html(lines[i]):
            i += 1
            continue
        if s.startswith("```"):
            j = i + 1
            while j < n and not lines[j].strip().startswith("```"):
                j += 1
            i = j + 1
            continue
        if s.startswith("|"):
            j = i
            while j < n and lines[j].strip().startswith("|"):
                j += 1
            kind = "table"
        elif re.match(r"^\s*\d+\.\s+", lines[i]):
            j = i
            while j < n and re.match(r"^\s*\d+\.\s+", lines[j]):
                j += 1
            kind = "ol"
        elif re.match(r"^\s*[-*+]\s+", lines[i]):
            j = _bullet_block_end(lines, i)
            kind = "ul"
        elif s.startswith(">"):
            j = i
            while j < n and lines[j].strip().startswith(">"):
                j += 1
            kind = "quote"
        elif s.startswith("#") or s.startswith("!"):
            i += 1
            continue
        else:
            j = i
            while j < n:
                t = lines[j].strip()
                if (
                    not t
                    or t.startswith("|")
                    or t.startswith(">")
                    or t.startswith("#")
                    or t.startswith("```")
                    or t.startswith("!")
                    or _is_raw_html(lines[j])
                    or re.match(r"^\s*\d+\.\s+", lines[j])
                    or re.match(r"^\s*[-*+]\s+", lines[j])
                ):
                    break
                j += 1
            kind = "para"
        blocks.append(
            {
                "kind": kind,
                "start": i,
                "end": j,
                "lines": lines[i:j],
                "is_doc_head": (i == first_nonempty),
                "has_figure": _next_is_figure(lines, j),
            }
        )
        i = j
    return blocks


def _detect_block(blk: dict, boost: bool = False) -> dict | None:
    """对一个块做探测（同一块只出一个图元）。"""
    if blk.get("has_figure"):
        return None  # 已有图元 ⇒ 幂等，不重复出图
    kind = blk["kind"]
    lines = blk["lines"]
    if kind == "table":
        spec = _detect_from_table(lines, blk["start"])
        if spec is None and boost:
            spec = _detect_from_table_boost(lines, blk["start"])
        return spec
    if kind == "ol":
        return _detect_from_list(lines, blk["start"])
    if kind == "ul":
        intro = _leading_intro(blk.get("prev", ""), "")
        return _detect_from_bullets(
            lines, blk["start"], min_hits=2 if boost else 3, intro=intro
        )
    if kind == "quote":
        if blk.get("is_doc_head"):
            return None  # 文档首行的引用块 = recap 场景标签（kicker），不做图元
        return _detect_from_quote(lines, blk["start"])
    # 段落
    text_flat = " ".join(x.strip() for x in lines).strip()
    text_raw = "\n".join(lines)
    spec = _detect_from_paragraph(text_flat, blk["start"], lines)
    if spec:
        return spec
    spec = _detect_from_ordinal(text_flat, blk["start"], lines)
    if spec:
        return spec
    spec = _detect_from_compare(text_raw, blk["start"], lines)
    if spec:
        return spec
    spec = _detect_from_left_right(text_raw, blk["start"], lines)
    if spec:
        return spec
    spec = _detect_from_circled(text_flat, blk["start"], lines)
    if spec:
        return spec
    spec = _detect_from_bold(text_flat, blk["start"], lines)
    if spec:
        return spec
    if boost:
        spec = _detect_from_terms(text_raw, blk["start"], lines)
        if spec:
            return spec
    return None


def _leading_intro(prev: str, _unused: str = "") -> str:
    """块前面紧邻的引导句（以「：」结尾）⇒ 图标题；没有就返回空串。"""
    s = (prev or "").strip()
    if not s or not s.endswith(("：", ":")):
        return ""
    if _is_raw_html(s) or s.startswith(("|", "#", ">", "-", "*", "+")):
        return ""
    return s.rstrip("：:").strip()


def detect_candidates(
    md: str, boost: bool = False, skip: set | None = None
) -> list[dict]:
    """扫描 Markdown，返回图元候选（按出现顺序）。

    boost=True ⇒ 启用「密度补齐档」探测器（更弱的结构，仅在密度下限时启用）。
    skip     ⇒ 已占用的块集合（(start, end)），补齐档不再重复认领。
    """
    lines = md.splitlines()
    blocks = _iter_blocks(lines)
    out: list[dict] = []
    for blk in blocks:
        if skip and (blk["start"], blk["end"]) in skip:
            continue
        # 给 ul 块补上「引导句」上下文
        prev = ""
        k = blk["start"] - 1
        while k >= 0 and not lines[k].strip():
            k -= 1
        if k >= 0:
            prev = lines[k]
        blk["prev"] = prev
        spec = _detect_block(blk, boost=boost)
        if spec:
            spec["_anchor"] = blk["start"]
            spec["_end"] = blk["end"]
            out.append(spec)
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
    """整串逐字出现在输入 md 中（老口径：单串溯源，行为不变）。"""
    return bool(source) and source in md


def _sources_in_md(segments: list[str], md: str) -> bool:
    """多片段溯源：每段各自逐字出现在输入 md 中（V17 口径）。

    与整串口径的关系：整串在 md 中 ⇒ 每段也在；本函数额外允许
    「各段都在、连接串不在」的情况（契约用 sources 数组时）。
    """
    segs = [str(s).strip() for s in segments if str(s).strip()]
    return bool(segs) and all(s in md for s in segs)


def _inject_meta_frontmatter(md: str, meta: dict) -> str:
    """把顶层 theme / design_direction 写进 YAML frontmatter。

    只有新契约显式给了这两个字段才写；否则**逐字返回原文本**（老输出零变化）。
    已存在的 frontmatter 走合并（同名键替换，不重复追加）。
    """
    theme = str((meta or {}).get("theme") or "").strip()
    direction = str((meta or {}).get("design_direction") or "").strip()
    if not theme and not direction:
        return md
    new_lines: list[str] = []
    if theme:
        new_lines.append(f"theme: {theme}")
    if direction:
        new_lines.append(f"design_direction: {direction}")
    lines = md.splitlines(keepends=True)
    if lines and lines[0].startswith("---"):
        end = None
        for i in range(1, len(lines)):
            if lines[i].startswith("---"):
                end = i
                break
        if end is not None:
            kept = [
                ln
                for ln in lines[1:end]
                if not ln.strip().startswith("theme:")
                and not ln.strip().startswith("design_direction:")
            ]
            head = ["---\n"] + kept + new_lines + ["---\n"]
            return "".join(head) + "".join(lines[end + 1 :])
    return "---\n" + "\n".join(new_lines) + "\n---\n" + md


def _block_end(lines: list[str], start: int) -> int:
    """返回锚点所在块结束后的行号（不含）。

    表格 / 有序列表 / 无序列表 / 引用块 / 段落五种块；
    边界与 detect_candidates 的判定保持一致（含多行条目与原始 HTML 行）。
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
        return _bullet_block_end(lines, start)
    if line.strip().startswith(">"):
        j = start
        while j < len(lines) and lines[j].strip().startswith(">"):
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
            or _is_raw_html(lines[j])
            or re.match(r"^\s*[-*+]\s+", lines[j])
            or re.match(r"^\s*\d+\.\s+", lines[j])
        ):
            break
        j += 1
    return j


def head_insert_index(lines: list[str]) -> int:
    """头部图元（总览）的插入位置：**H1 标题行之后、第一个 ``## `` 章节之前**。

    找不到 H1 时退到第一个 ``## `` 之前；再不行退到 YAML front matter 之后。
    """
    for i, ln in enumerate(lines):
        if re.match(r"^#\s+\S", ln):
            return i + 1
    for i, ln in enumerate(lines):
        if re.match(r"^##\s+\S", ln):
            return i
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return i + 1
    return 0


def build_output(
    md: str, specs: list[dict], replace: bool, number_figures: bool = False
) -> tuple[str, list[dict]]:
    """把图元块插入到源块**之后**（replace=True 则替换整个源块）。

    两种锚定模式：
      · 自动发现（``_auto``）⇒ 锚点 = 块首，插入在整块之后 / 替换整块。
      · 显式 ``--spec`` ⇒ 锚点 = 源句所在行，插入在该行之后；
        正文默认保留（仅当整行内容与源句完全一致且开了 ``--replace`` 时才移除），
        这样同一段里的多个图元不会互相吞掉。

    v5.2 K2：``number_figures=True`` 时按**输出顺序**给成功渲染的图元编号 1..M
    （``id="fig-N"`` + ``data-figure-number="N"``）；缺省 False ⇒ 旧输出逐字不变。
    """
    lines = md.splitlines()
    report: list[dict] = []
    out: list[str] = []
    by_anchor: dict[int, list[dict]] = {}
    # v5.11：头部图元（placement="head"，即全文版总览）单独处理 —— 插到 H1 标题行
    # 之后、第一个 ## 章节之前，且**不参与图号编号**（正文 15 图号零位移）。
    head_specs = [s for s in specs if str(s.get("placement") or "").strip() == "head"]
    body_specs = [s for s in specs if str(s.get("placement") or "").strip() != "head"]
    for spec in body_specs:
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

    _counter = [0]

    def _render(spec: dict) -> str:
        """渲染单个图元；编号模式按输出顺序占号（仅成功渲染者占号）。"""
        if not number_figures:
            return render_figure(spec)
        n = _counter[0] + 1
        numbered = dict(spec)
        numbered["_number"] = n
        html = render_figure(numbered)
        if html:
            _counter[0] = n
        return html

    idx = 0
    head_parts: list[str] = []
    for spec in head_specs:
        html = render_figure(spec)  # 不带 _number ⇒ 不占图号，正文图号零位移
        if not html:
            report.append(
                {
                    "id": spec.get("data-visual-id", ""),
                    "status": "SKIP_NO_BUILDER",
                    "reason": f"族 {spec.get('data-visual-type', '?')} 无 builder，已跳过",
                }
            )
            continue
        head_parts.append(html)
        report.append({"id": spec["data-visual-id"], "status": "OK"})
    head_html = "\n".join(head_parts)
    head_at = head_insert_index(lines) if head_html else -1

    while idx < len(lines):
        if head_at >= 0 and idx >= head_at:
            out.append(head_html)
            head_at = -1
        specs_here = by_anchor.get(idx)
        if specs_here:
            if any(s.get("_auto") for s in specs_here):
                end = _block_end(lines, idx)
                if not replace:
                    for k in range(idx, end):
                        out.append(lines[k])
                for spec in specs_here:
                    html = _render(spec)
                    if not html:
                        report.append(
                            {
                                "id": spec.get("data-visual-id", ""),
                                "status": "SKIP_NO_BUILDER",
                                "reason": (
                                    f"族 {spec.get('data-visual-type', '?')} 无 builder，已跳过"
                                ),
                            }
                        )
                        continue
                    out.append(html)
                    report.append({"id": spec["data-visual-id"], "status": "OK"})
                idx = end
                continue
            for spec in specs_here:
                src = str(spec.get("data-visual-source", "")).strip()
                if not (replace and lines[idx].strip() == src):
                    out.append(lines[idx])
                html = _render(spec)
                if not html:
                    report.append(
                        {
                            "id": spec.get("data-visual-id", ""),
                            "status": "SKIP_NO_BUILDER",
                            "reason": (
                                f"族 {spec.get('data-visual-type', '?')} 无 builder，已跳过"
                            ),
                        }
                    )
                    idx += 1
                    continue
                out.append(html)
                report.append({"id": spec["data-visual-id"], "status": "OK"})
            idx += 1
            continue
        out.append(lines[idx])
        idx += 1
    return "\n".join(out) + "\n", report


def overview_basis_payload(data: dict) -> dict:
    """总览图元的**逐条依据**（thesis / metrics / items / path）。

    序列化进 ``data-visual-basis`` 属性，供 V21「聚合图元逐项有据」判定：
    每条都带「可见文字 + 逐字依据」，门禁据此核对数字漂移与逐字命中。
    """
    thesis = data.get("thesis") or {}
    return {
        "thesis": {
            "text": str(thesis.get("text") or ""),
            "basis": str(thesis.get("basis") or ""),
        },
        "metrics": [
            {
                "value": str(m.get("value") or ""),
                "label": str(m.get("label") or ""),
                "basis": str(m.get("basis") or ""),
            }
            for m in (data.get("metrics") or [])
            if isinstance(m, dict)
        ],
        "items": [
            {
                "title": str(i.get("title") or ""),
                "text": str(i.get("text") or ""),
                "basis": str(i.get("basis") or ""),
            }
            for i in (data.get("items") or [])
            if isinstance(i, dict)
        ],
        "path": [
            {
                "label": str(p.get("label") or ""),
                "basis": str(p.get("basis") or ""),
            }
            for p in (data.get("path") or [])
            if isinstance(p, dict)
        ],
    }


def _build_specs(items: list, md: str) -> list[dict]:
    """契约条目 → 内部 spec 列表。

    v5.1 W1 · 契约 v2 字段口径：
    - 族名：``type`` 或 ``family``（二者兼容）；
    - ``shape``：固定「族名｜形态说明」；无 ｜ 时按「族名｜shape」补全；
    - 溯源：``source``（单串）与 ``sources``（数组）双写，数组用 " / " 连接，
      各段须各自逐字出现在输入 md 中；
    - ``insight``：结论段（渲染成 ``<div class="fig-insight">``）。
    """
    md_lines = md.splitlines()
    specs = []
    for item in items:
        family = str(item.get("type") or item.get("family") or "").strip()
        shape = str(item.get("shape") or "").strip()
        shape_family, _shape_design = split_shape(shape)
        fam = family or shape_family
        if shape:
            type_text = shape if SHAPE_SEP in shape else f"{fam}{SHAPE_SEP}{shape}"
        else:
            type_text = fam
        raw_sources = item.get("sources")
        if isinstance(raw_sources, (list, tuple)):
            segments = [str(s).strip() for s in raw_sources if str(s).strip()]
        else:
            segments = []
        source_text = " / ".join(segments) if segments else str(item.get("source") or "")
        # v5.11：聚合图元（总览）的四层数据放在**顶层**（thesis / metrics / items / path），
        # data 缺省时在此收拢成标准 data 契约（其余族不受影响）。
        data = item.get("data")
        if not isinstance(data, dict) or not data:
            data = {k: item.get(k) for k in ("thesis", "metrics", "items", "path") if k in item}
        spec = {
            "data-visual-id": item.get("id", ""),
            "data-visual-type": type_text,
            "data-visual-title": item.get("title", ""),
            "data-visual-relation": item.get("relation", ""),
            "data-visual-source": source_text,
            "data": data,
            "note": item.get("note", ""),
            # caption 是可选字段（图注口径提示，如「单位：万元」），缺省时按
            # caption -> note -> relation -> title 回落（向后兼容）
            "caption": item.get("caption", ""),
            # insight 是可选字段（结论段 / 深提炼）；缺失时不渲染 fig-insight
            "insight": item.get("insight", ""),
            # theme 是可选的逐图主题（token 预设名）
            "theme": item.get("theme", ""),
            # v5.11：role（overview）与 placement（head）是聚合图元专用字段
            "role": str(item.get("role") or "").strip(),
            "placement": str(item.get("placement") or "").strip(),
        }
        if any(k in data for k in ("thesis", "metrics", "items", "path")):
            spec["_basis"] = json.dumps(
                overview_basis_payload(data), ensure_ascii=False, separators=(",", ":")
            )
        if segments:
            spec["_sources"] = segments
        anchor = item.get("anchor")
        if anchor:
            target = str(anchor).strip().lstrip("#").strip()
            for i, line in enumerate(md_lines):
                if line.strip().lstrip("#").strip() == target:
                    spec["_anchor"] = i
                    break
        if "_anchor" not in spec:
            # 回退：按 source 逐字子串定位所在行；定位不到 ⇒ 标记为无锚点
            # （多片段溯源用第一段定位，" / " 连接串本身未必逐字出现）
            probe = segments[0] if segments else source_text
            pos = md.find(probe) if probe else -1
            if pos >= 0:
                spec["_anchor"] = md[:pos].count("\n")
            else:
                spec["_anchor"] = None
        specs.append(spec)
    return specs


def load_spec_document(path: Path, md: str) -> tuple[list[dict], dict]:
    """读契约文件，返回 (图元列表, 顶层元信息)。

    顶层元信息：``theme``（token 预设名）/ ``design_direction``（设计方向文案）。
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        items = raw.get("figures", []) or []
        meta = {
            "theme": str(raw.get("theme") or "").strip(),
            "design_direction": str(raw.get("design_direction") or "").strip(),
            "number_figures": bool(raw.get("number_figures")),
        }
    else:
        items = raw or []
        meta = {"theme": "", "design_direction": "", "number_figures": False}
    return _build_specs(items, md), meta


def load_spec_file(path: Path, md: str) -> list[dict]:
    """读契约文件（只取图元；顶层元信息走 load_spec_document）。"""
    specs, _meta = load_spec_document(path, md)
    return specs


def _count_figures(text: str) -> int:
    """文本里的图元块数量（<figure ...>）。"""
    return len(re.findall(r"<figure\b", text, re.I))


def count_body_chars(md: str) -> int:
    """正文字数：非空白字符数，剔除原始 HTML 行（含 <figure> 块行）、代码围栏内容
    与文档开头的 YAML frontmatter（frontmatter 不是正文）。

    口径唯一来源：门禁侧必须复用本函数（``render_figures.count_body_chars``），
    否则密度下限与实际图元数不可比。
    """
    total = 0
    in_fence = False
    in_front = False
    for idx, line in enumerate(md.splitlines()):
        s = line.strip()
        if in_front:
            if s.startswith("---"):
                in_front = False
            continue
        if idx == 0 and not in_fence and s.startswith("---"):
            in_front = True
            continue
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if _is_raw_html(line):
            continue
        total += sum(1 for ch in line if not ch.isspace())
    return total


def density_requirement(md: str, per_chars: int = DEFAULT_MIN_FIGURES_PER_CHARS) -> dict:
    """长文图元密度下限：每 ``per_chars`` 个正文字符至少 1 个图元。

    返回 ``{"chars", "per_chars", "required", "enabled"}``；
    ``per_chars <= 0`` ⇒ 关闭检查（``required`` 为 0）。
    """
    chars = count_body_chars(md)
    per = int(per_chars or 0)
    if per <= 0:
        return {"chars": chars, "per_chars": per, "required": 0, "enabled": False}
    return {
        "chars": chars,
        "per_chars": per,
        "required": math.ceil(chars / per),
        "enabled": True,
    }


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--spec", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--replace", action="store_true")
    ap.add_argument(
        "--min-figures-per-800-chars",
        type=int,
        default=DEFAULT_MIN_FIGURES_PER_CHARS,
        help="长文图元密度下限：每 N 个正文字符至少 1 个图元（N<=0 关闭检查）",
    )
    ap.add_argument(
        "--max-figures",
        type=int,
        default=None,
        help="生成图元上限；未显式指定时自动放宽为 max(12, 密度下限)",
    )
    ap.add_argument(
        "--number-figures",
        action="store_true",
        help="图元按输出顺序编号（id=fig-N / data-figure-number=N），供正文「图N」互链",
    )
    args = ap.parse_args(argv[1:])

    src = Path(args.input)
    if not src.exists():
        print(f"[ERROR] input not found: {src}", file=sys.stderr)
        return 2
    md = src.read_text(encoding="utf-8")

    density = density_requirement(md, args.min_figures_per_800_chars)
    existing = _count_figures(md)

    if args.spec:
        base_all, spec_meta = load_spec_document(Path(args.spec), md)
        auto_mode = False
    else:
        base_all = detect_candidates(md)
        auto_mode = True
        spec_meta = {"theme": "", "design_direction": ""}

    accepted_raw: list[dict] = []
    rejected: list[dict] = []

    def _screen(cands: list[dict]) -> list[dict]:
        ok: list[dict] = []
        for spec in cands:
            _fill_defaults(spec)
            err = validate_spec(spec)
            if err:
                rejected.append({"id": spec.get("data-visual-id", "?"), "reason": err})
                continue
            segments = spec.get("_sources")
            src_ok = (
                _sources_in_md(segments, md)
                if segments
                else _source_in_md(spec["data-visual-source"], md)
            )
            if not src_ok:
                rejected.append(
                    {
                        "id": spec.get("data-visual-id", "?"),
                        "reason": "data-visual-source is not a verbatim substring of input",
                    }
                )
                continue
            ok.append(spec)
        return ok

    accepted_raw = _screen(base_all)

    # 密度补齐档：基础档不足下限时启用更弱的结构探测器
    # （只提升命中率，不放宽溯源标准；已被基础档认领的块不再重复认领）
    boost_used = 0
    if auto_mode and density["enabled"] and density["required"] > 0:
        need = density["required"] - existing - len(accepted_raw)
        if need > 0:
            claimed = {
                (s["_anchor"], s["_end"])
                for s in base_all
                if "_anchor" in s and "_end" in s
            }
            extra = _screen(detect_candidates(md, boost=True, skip=claimed))
            boost_used = len(extra)
            accepted_raw.extend(extra)

    # 上限：未显式指定 --max-figures ⇒ 自动放宽为 max(12, 密度下限)
    cap_explicit = args.max_figures is not None
    if not cap_explicit:
        cap = max(DEFAULT_MAX_FIGURES, density["required"] if density["enabled"] else 0)
        cap_note = f"自动 max({DEFAULT_MAX_FIGURES}, 密度下限)"
    else:
        cap = args.max_figures
        cap_note = f"显式 {args.max_figures}"
    accepted = _dedupe_ids(accepted_raw)[:cap]
    for spec in accepted_raw[cap:]:
        rejected.append(
            {
                "id": spec["data-visual-id"],
                "reason": f"exceeds --max-figures ({cap})",
            }
        )

    numbering = bool(args.number_figures or spec_meta.get("number_figures"))
    out_md, placed = build_output(md, accepted, args.replace, number_figures=numbering)
    out_md = _inject_meta_frontmatter(out_md, spec_meta)
    dst = Path(args.output)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out_md, encoding="utf-8", newline="\n")

    out_figs = _count_figures(out_md)
    skipped = [item for item in placed if item.get("status") != "OK"]
    ok_count = len(placed) - len(skipped)
    verdict = density_verdict(density, out_figs, cap, cap_explicit)
    gap = verdict["gap"]

    if args.report:
        rep = ["# render_figures 报告", "", f"- 输入：`{src}`", f"- 输出：`{dst}`", ""]
        rep.append(f"## 采纳（{ok_count}）")
        rep.append("")
        for item in placed:
            if item.get("status") == "OK":
                rep.append(f"- `{item['id']}` — OK")
        rep.append("")
        rep.append(f"## 跳过（{len(skipped)}）")
        rep.append("")
        for item in skipped:
            rep.append(f"- `{item['id']}` — {item.get('status')}: {item.get('reason', '')}")
        rep.append("")
        rep.append(f"## 拒绝（{len(rejected)}）")
        rep.append("")
        for item in rejected:
            rep.append(f"- `{item['id']}` — {item['reason']}")
        rep.append("")
        rep.append("## 密度下限")
        rep.append("")
        if density["enabled"]:
            rep.append(f"- 正文字数（剔除原始 HTML 行）：{density['chars']}")
            rep.append(f"- 口径：每 {density['per_chars']} 字至少 1 个图元")
            rep.append(f"- 下限：{density['required']}")
        else:
            rep.append("- 密度检查：已关闭（--min-figures-per-800-chars <= 0）")
        rep.append(f"- 输入自带图元：{existing}")
        rep.append(f"- 本次生成图元：{ok_count}（其中密度补齐档 {boost_used}）")
        rep.append(f"- 输出图元合计：{out_figs}")
        rep.append(f"- 上限：{cap}（{cap_note}）")
        rep.append(f"- 缺口：{gap}" + ("（未达下限）" if gap else "（已达标）"))
        rep.append("- 口径：report-only（不进入门禁判定、不改变退出码；密度缺口只报告）")
        if verdict["cap_conflict"]:
            rep.append(
                f"- 上限冲突：显式上限 {cap} < 密度下限 {verdict['required']}"
                " ⇒ 以上限为准（report-only，不判红）"
            )
        elif gap:
            rep.append(f"- 判定：{verdict['status']}（补齐档已启用，缺口仅报告）")
        else:
            rep.append(f"- 判定：{verdict['status']}")
        Path(args.report).write_text("\n".join(rep) + "\n", encoding="utf-8", newline="\n")

    print(f"[OK] figures={ok_count} rejected={len(rejected)} -> {dst}")
    if density["enabled"]:
        tail = " report-only"
        if verdict["cap_conflict"]:
            tail += (
                f" cap_conflict(explicit cap {cap} < required {verdict['required']})"
            )
        print(
            f"[INFO] density: chars={density['chars']} per={density['per_chars']} "
            f"required={density['required']} existing={existing} "
            f"generated={ok_count} total={out_figs} gap={gap} cap={cap} ({cap_note}){tail}"
        )
    else:
        print("[INFO] density: disabled (--min-figures-per-800-chars <= 0)")
    return 0


def density_verdict(
    density: dict, out_figs: int, cap: int, cap_explicit: bool
) -> dict:
    """P1-3（v5.4）：密度下限是 report-only 指标，不是门禁判据。

    - 关闭（density["enabled"] 为假）⇒ status="disabled"、gap=0；
    - 达标（out_figs >= required）⇒ status="met"；
    - 显式 --max-figures 小于密度下限 ⇒ 上限是硬约束、以它为准，
      status="cap_conflict_report_only" 且 cap_conflict=True；
    - 其余缺口 ⇒ status="gap_report_only"。
    恒带 report_only=True —— 不进入门禁判定、不改变退出码。
    """
    cap = int(cap)
    cap_explicit = bool(cap_explicit)
    if not density.get("enabled"):
        return {
            "status": "disabled",
            "gap": 0,
            "required": 0,
            "cap": cap,
            "cap_explicit": cap_explicit,
            "cap_conflict": False,
            "report_only": True,
        }
    required = int(density.get("required", 0) or 0)
    gap = max(0, required - int(out_figs))
    cap_conflict = bool(cap_explicit and required > cap)
    if gap == 0:
        status = "met"
    elif cap_conflict:
        status = "cap_conflict_report_only"
    else:
        status = "gap_report_only"
    return {
        "status": status,
        "gap": gap,
        "required": required,
        "cap": cap,
        "cap_explicit": cap_explicit,
        "cap_conflict": cap_conflict,
        "report_only": True,
    }


if __name__ == "__main__":
    sys.exit(main(sys.argv))
