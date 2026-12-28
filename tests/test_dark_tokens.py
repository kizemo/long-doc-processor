# -*- coding: utf-8 -*-
"""V22「页面级暗色 token 层」回归（v5.11 · P2 方案①）。

红线：
  * 长文页必须声明明暗两态（``<meta name="color-scheme" content="light dark">`` + CSS
    ``color-scheme: light dark``）；
  * 暗色块作用域必须隔离到长文页（每条选择器都带 ``body:not(.recap)``）
    ⇒ recap 页的 ``#rc-theme`` 手动开关不受影响；
  * 暗色 token 集合必须与亮色 ``:root`` **完全一致**（不缺、不多）；
  * 亮色 CSS 里所有带硬编码色的选择器，暗色块必须逐条覆盖；
  * 概览渲染器**不写死颜色**（全部走 ``var(--ldp-*)``）⇒ 暗色自动跟随，渲染器零改动。
"""
from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import dark_token_gate as DTG  # noqa: E402
import markdown_to_html as M2H  # noqa: E402
import render_figures as RF  # noqa: E402

CSS = M2H.CSS
RULES = DTG.parse_css(CSS)
DARK_RULES = [r for r in RULES if DTG._is_dark(r)]

MD = """# 测试文档

这是一段正文，用于验证暗色层不影响正文渲染。

## 1. 小节

- 列表项一
- 列表项二
"""


def _long_page() -> str:
    return M2H.render(MD, "测试文档")


def _recap_page() -> str:
    return M2H.render(MD, "测试文档", recap=True)


# ---------------------------------------------------------------- 作用域
def test_dark_block_exists():
    assert DARK_RULES, "CSS 里必须有 @media (prefers-color-scheme: dark) 暗色块"


def test_dark_selectors_all_scoped_to_long_page():
    for r in DARK_RULES:
        for s in DTG._split_selectors(r["selector"]):
            assert DTG.SCOPE_RE.search(s), f"暗色选择器未隔离到长文页：{s}"


def test_dark_block_after_theme_presets():
    presets = [r["order"] for r in RULES
               if "ldp-theme-" in r["selector"] and not DTG._is_dark(r)]
    assert presets, "CSS 里必须有主题预设（ldp-theme-*）"
    assert min(r["order"] for r in DARK_RULES) > max(presets), \
        "暗色块必须在源序上晚于主题预设"


def test_dark_token_rule_covers_figure_level_theme():
    sel = " ".join(s for r in DARK_RULES for s in DTG._split_selectors(r["selector"]))
    assert "figure" in sel and "ldp-theme-" in sel, \
        "暗色 token 规则必须同时命中 figure 级主题预设"


# ---------------------------------------------------------------- token 齐套
def test_dark_tokens_match_light_root_exactly():
    light = {t for t in DTG.light_root_tokens(RULES) if t.startswith(DTG.TOKEN_FAMILIES)}
    dark = {t for t in DTG.dark_tokens(RULES) if t.startswith(DTG.TOKEN_FAMILIES)}
    assert light, ":root 里必须有 token"
    assert dark == light, f"暗色 token 与亮色不一致：缺 {sorted(light - dark)} 多 {sorted(dark - light)}"


def test_dark_block_has_no_custom_variables():
    odd = sorted(t for t in DTG.dark_tokens(RULES) if not t.startswith(DTG.TOKEN_FAMILIES))
    assert not odd, f"暗色块出现 token 层之外的自造变量：{odd}"


# ---------------------------------------------------------------- 硬编码色覆盖
def test_all_hardcoded_selectors_covered_by_dark_block():
    need = DTG.hardcoded_selectors(RULES)
    have = DTG.dark_covered_selectors(RULES)
    assert need, "亮色 CSS 里应该有硬编码色规则（页面骨架 / 交互族）"
    missing = sorted(need - have)
    assert not missing, f"暗色块未覆盖的硬编码色选择器：{missing}"


# ---------------------------------------------------------------- 页面声明
def test_long_page_declares_color_scheme_meta():
    html = _long_page()
    assert '<meta name="color-scheme" content="light dark">' in html
    assert "color-scheme: light dark" in html


def test_recap_page_has_no_color_scheme_meta():
    html = _recap_page()
    assert "color-scheme" not in html.split("<style>")[0], \
        "recap 页不该声明 color-scheme（它有 #rc-theme 手动开关）"
    assert DTG.is_recap_page(html)


def test_recap_page_dark_block_does_not_match():
    """recap 页 body 带 .recap ⇒ 暗色块的选择器一条都命中不了它。"""
    html = _recap_page()
    for r in DARK_RULES:
        for s in DTG._split_selectors(r["selector"]):
            assert DTG.SCOPE_RE.search(s), f"暗色选择器可能命中 recap：{s}"


# ---------------------------------------------------------------- 整体判定
def test_audit_passes_on_generated_long_page():
    reasons = DTG.audit_dark_theme(_long_page())
    assert reasons == [], f"长文页暗色层不通过：{reasons}"
    assert DTG.dark_summary(_long_page()).startswith("V22 dark token layer: OK")


def test_audit_passes_on_generated_recap_page():
    reasons = DTG.audit_dark_theme(_recap_page())
    assert reasons == [], f"recap 页暗色层不通过：{reasons}"


def test_audit_flags_missing_dark_token():
    html = _long_page().replace("    --ldp-steel-line: #4a4128;", "")
    reasons = DTG.audit_dark_theme(html)
    assert any("缺 token" in r for r in reasons), reasons


def test_audit_flags_broken_scope():
    html = _long_page().replace("body:not(.recap) h1 {", "h1 {")
    reasons = DTG.audit_dark_theme(html)
    assert any("未隔离到长文页" in r for r in reasons), reasons


def test_audit_flags_missing_meta():
    html = _long_page().replace('<meta name="color-scheme" content="light dark">', "")
    reasons = DTG.audit_dark_theme(html)
    assert any("color-scheme" in r for r in reasons), reasons


def test_audit_flags_missing_dark_block():
    html = _long_page().replace("@media (prefers-color-scheme: dark) {", "@media (min-width: 99999px) {")
    reasons = DTG.audit_dark_theme(html)
    assert any("暗色块" in r for r in reasons), reasons


# ---------------------------------------------------------------- 渲染器零改动
def test_overview_renderer_has_no_hardcoded_color():
    """概览渲染器只写 var(--ldp-*) ⇒ 页面给暗色 token 即自动适配。"""
    src = inspect.getsource(RF.svg_overview)
    assert "var(--ldp-" in src, "概览渲染器应使用 var(--ldp-*) 上色"
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src), "概览渲染器不应写死颜色"
