# -*- coding: utf-8 -*-
"""窄屏图元可读性（v5.13）静态守卫。

背景：概览图元是固定 viewBox 的等比缩放 SVG，视口越窄图内文字被压得越小
（375px 视口实测 ≈6px，不可读）。v5.13 起窄屏改为「容器横向滚动 + SVG 保持固有宽度」。

本文件只做**静态守卫**（不跑浏览器）：
  1. 窄屏规则存在，且是 screen-only 媒体查询（打印不受影响）；
  2. 概览 SVG 在窄屏下保持 900px 固有宽度（= 其 viewBox 宽）；
  3. 通用 SVG 下限 900px（= 最宽图元固有宽 ⇒ 任何图元 SVG 都不被缩小，最小有效字号 ≥12px）；
  4. 所有窄屏新规则都必须带 body:not(.recap) 作用域（recap 页手动开关机制不动）；
  5. 横向滚动只允许出现在窄屏媒体查询内（宽屏不得出现；窄屏块共两块：长文页 + recap 页）；
  6. 窄屏块内不得引入任何脚本（零脚本红线）。
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "scripts" / "markdown_to_html.py"

NARROW_QUERY = "@media screen and (max-width: 768px)"


def _src() -> str:
    return SRC.read_text(encoding="utf-8")


def _narrow_span():
    """窄屏媒体查询块在源码中的 (起, 止) 偏移，按大括号配平。"""
    src = _src()
    i = src.index(NARROW_QUERY)
    j = src.index("{", i)
    depth, k = 0, j
    while True:
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                break
        k += 1
    return i, k + 1


def _narrow_block() -> str:
    src = _src()
    i, j = _narrow_span()
    return src[i:j]


def test_narrow_query_exists_and_is_screen_only():
    src = _src()
    assert NARROW_QUERY in src, "窄屏媒体查询缺失"
    assert "@media (max-width: 768px)" not in src, "窄屏规则必须带 screen 限定（否则打印受影响）"


def test_overview_svg_keeps_intrinsic_width_900():
    src = _src()
    m = re.search(
        r'body:not\(\.recap\) \.figbox\[data-visual-role="overview"\] \.figsvg \{ min-width: (\d+)px; \}',
        src,
    )
    assert m, "概览窄屏 min-width 规则缺失"
    assert int(m.group(1)) == 900, "概览固有宽度应为 900（= viewBox 宽）"


def test_generic_svg_floor_is_900():
    src = _src()
    m = re.search(r"body:not\(\.recap\) \.figbox \.figsvg \{ min-width: (\d+)px; \}", src)
    assert m, "通用 SVG 窄屏下限规则缺失"
    assert int(m.group(1)) == 900, "窄屏下限必须是 900（= 最宽图元固有宽，任何 SVG 都不被缩小）"


def test_all_new_narrow_rules_scoped_to_long_doc():
    block = _narrow_block()
    inner = block[block.index("{") + 1:]
    rules = [ln.strip() for ln in inner.splitlines() if "{" in ln]
    assert len(rules) >= 4, "窄屏块内规则数异常：%s" % rules
    for r in rules:
        assert "body:not(.recap)" in r, "窄屏新规则必须限定长文页作用域：%s" % r
    assert "body.recap" not in block, "不得给 recap 页新增窄屏规则"


def _all_narrow_spans():
    """所有窄屏媒体查询块在源码中的 (起, 止) 偏移。

    窄屏块共两块：共享 CSS 的长文页块（body:not(.recap)）与 RECAP_CSS 的 recap 页块
    （body.recap，v5.14 新增）⇒ 两块内都允许图元横向滚动。
    """
    src = _src()
    spans = []
    pos = 0
    while True:
        i = src.find(NARROW_QUERY, pos)
        if i < 0:
            break
        j = src.index("{", i)
        depth, k = 0, j
        while True:
            if src[k] == "{":
                depth += 1
            elif src[k] == "}":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        spans.append((j, k + 1))
        pos = k + 1
    return spans


def test_overflow_x_only_inside_narrow_block():
    """图元（figure / .fig*）不得在宽屏下横向滚动。

    宽屏下允许存在既有的横向滚动容器（代码块 pre），那是 2026-12 之前就有的规则，
    与图元可读性无关；本守卫只禁止「图元」在窄屏媒体查询之外出现 overflow-x: auto。
    """
    src = _src()
    spans = _all_narrow_spans()
    hits = list(re.finditer(r"overflow-x: auto", src))
    assert hits, "窄屏滚动规则缺失"
    inside_block = 0
    for m in hits:
        if any(s <= m.start() < e for s, e in spans):
            inside_block += 1
            continue
        line_start = src.rfind("\n", 0, m.start()) + 1
        line_end = src.find("\n", m.start())
        line = src[line_start:line_end]
        assert ".fig" not in line, "宽屏下图元不得横向滚动：%s" % line.strip()
    assert inside_block >= 2, "窄屏块内同时覆盖正文图与概览图的滚动容器"
    start, end = spans[0]
    block = src[start:end]
    assert ".fig-v-custom" in block, "窄屏块缺少正文图滚动容器"
    assert 'data-visual-role="overview"' in block, "窄屏块缺少概览图滚动容器"


def test_narrow_block_has_no_script():
    block = _narrow_block().lower()
    assert "<script" not in block
    assert "javascript:" not in block
    assert "onclick" not in block
