# -*- coding: utf-8 -*-
"""窄屏可读性守卫 · recap 侧（棒 7）。

背景
----
recap 页的两个 SVG 图元（rc-01 866×140 / rc-05 900×190）是固定 viewBox 的
等比缩放 SVG：视口越窄，图内文字被压得越小。棒 6 实测 375px 视口下
recap 的 SVG 渲染宽度仅 276.63px ⇒ 有效字号 3.7px / 4.8px（不可读）。

修法（与长文页一致）
--------------------
recap 侧补一个 `@media screen and (max-width: 768px)` 块：
容器横向滚动 + SVG 宽度下限 900px ⇒ 两个图元缩放 ≥1（有效字号 ≥12px）。

守卫口径
--------
① recap 侧窄屏块存在，且是 screen 媒体查询（打印不受影响）；
② 规则只作用于 recap 页（body.recap），不误伤长文页；
③ SVG 下限 = 900px（= 最宽图元固有宽 ⇒ 缩放 ≥1）；
④ 窄屏块内零脚本；
⑤ recap 窄屏块不得声明 color-scheme、不得改 --rc-* 颜色变量、
   不得触碰 #rc-theme 手动开关（约束 B 的解除边界：手动开关机制不动）。
"""
from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "scripts" / "markdown_to_html.py"

NARROW_MQ = "@media screen and (max-width: 768px)"


def _recap_css() -> str:
    text = SRC.read_text(encoding="utf-8")
    m = re.search(r'RECAP_CSS = """(.*?)"""', text, re.S)
    assert m, "RECAP_CSS 常量未找到"
    return m.group(1)


def _narrow_block(css: str) -> str:
    m = re.search(r"@media screen and \(max-width: 768px\)\s*\{(.*?)\n\}", css, re.S)
    assert m, "recap 侧窄屏 768px 块未找到"
    return m.group(1)


def test_recap_has_narrow_screen_block():
    css = _recap_css()
    assert NARROW_MQ in css, "recap 侧缺窄屏媒体查询"


def test_recap_narrow_rules_scoped_to_recap():
    block = _narrow_block(_recap_css())
    rules = [r.strip() for r in block.split("}") if "{" in r]
    assert rules, "窄屏块内没有规则"
    for rule in rules:
        assert "body.recap" in rule, "recap 窄屏规则未限定 body.recap：%s" % rule
    assert "body:not(.recap)" not in block, "recap 窄屏块不应含长文页选择器"


def test_recap_narrow_rules_content():
    block = _narrow_block(_recap_css())
    assert "body.recap .fig-v-custom { overflow-x: auto; }" in block
    assert "body.recap .figbox .figsvg { min-width: 900px; }" in block


def test_recap_narrow_block_no_script():
    block = _narrow_block(_recap_css())
    assert "<script" not in block
    assert "javascript:" not in block
    assert "onclick" not in block


def test_recap_narrow_block_keeps_theme_mechanism_intact():
    css = _recap_css()
    block = _narrow_block(css)
    assert "color-scheme" not in block
    assert "--rc-" not in block
    assert "rc-theme" not in block
    # 手动开关本体必须仍在
    assert ".rc-theme-input" in css
    assert ".rc-theme-btn" in css
