# -*- coding: utf-8 -*-
"""总览图元渲染（棒 2）回归：builder / 头部注入 / 不占图号 / 门禁 V1·V13·V16·V20。

红线上：概览图元**不分配图号**（无 id="fig-N" / data-figure-number），
正文 15 个图元的编号与顺序必须与加概览前**逐字相同**。
"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import render_figures as rf  # noqa: E402
import check_visual_diversity as cvd  # noqa: E402

SOURCE = "用客户数、客单价、转化率和利润同步增长识别真实增长"

MD = """---
type: long-article
title: 测试文档
---
# 测试文档：增长与利润

国内品牌增长不能只看规模，还要看利润、转化与经营质量。

## 1. 利润生死线

用客户数、客单价、转化率和利润同步增长识别真实增长

## 2. 推广引流

梳理推广与运营的职责边界。
"""

OVERVIEW_ITEM = {
    "id": "ov-01",
    "role": "overview",
    "placement": "head",
    "type": "总览",
    "shape": "总览｜四层要点卡版式",
    "title": "全文要点总览",
    "relation": "以利润质量为起点，贯通人群、货品与复盘的增长路径",
    "caption": "单位：万人、%",
    "insight": "增长不能只追求规模，应同步提升利润、转化与经营质量。",
    "source": SOURCE,
    "thesis": {
        "text": "增长不能只看规模，还要看利润与经营质量",
        "basis": SOURCE,
    },
    "metrics": [
        {"value": "442.7万人", "label": "人群资产", "basis": "人群资产442.7万人"},
        {"value": "66.8万人", "label": "待经营人群", "basis": "待经营人群66.8万人"},
        {"value": "3.5%", "label": "盈亏平衡转化", "basis": "转化率达到3.5%"},
    ],
    "items": [
        {"title": "利润增长线", "text": "客户、客单、转化与利润同步增长", "basis": SOURCE},
        {"title": "人群成本", "text": "按成交人群成本选择并放大渠道", "basis": "按成交人群成本选择并放大渠道"},
        {"title": "渠道模型", "text": "综合评判引流、转化与利润", "basis": "综合评判引流、转化与利润"},
    ],
    "path": [
        {"label": "核算利润", "basis": "核算利润"},
        {"label": "选择渠道", "basis": "选择渠道"},
        {"label": "经营资产", "basis": "经营资产"},
    ],
}

BODY_ITEM = {
    "id": "bf-01",
    "type": "叙事块",
    "shape": "叙事块｜原话引用卡片版式",
    "title": "原话摘录",
    "relation": "这段表述点出了本节要处理的核心问题与判断依据",
    "caption": "",
    "insight": "增长质量的判断标准写在这一句里",
    "source": SOURCE,
    "anchor": "1. 利润生死线",
    "data": {"quote": SOURCE},
}


def _overview_spec(item=None):
    return rf._build_specs([item or OVERVIEW_ITEM], MD)[0]


def _render_overview(item=None):
    spec = _overview_spec(item)
    assert not rf.validate_spec(spec), rf.validate_spec(spec)
    return rf.render_figure(spec)


# ---------------------------------------------------------------------------
# builder
# ---------------------------------------------------------------------------

def test_overview_family_registered():
    assert "总览" in rf.FIG_TYPES
    assert "总览" in rf.BUILDERS
    assert "总览" in rf.REQUIRED_DATA


def test_overview_renders_svg_with_viewbox():
    html = _render_overview()
    assert html.startswith("<figure")
    assert "<svg" in html and "viewBox=" in html
    assert "fig-insight" in html
    assert "<figcaption" in html


def test_overview_has_no_hardcoded_hex_colors():
    html = _render_overview()
    assert "#" not in html.split("<svg", 1)[1], "SVG 内不得出现硬编码色值"
    assert "var(--ldp-" in html


def test_overview_emits_role_and_basis_attributes():
    html = _render_overview()
    assert 'data-visual-role="overview"' in html
    assert "data-visual-basis=" in html
    assert "data-visual-design=" in html


def test_overview_is_not_numbered():
    html = _render_overview()
    assert "id=\"fig-" not in html
    assert "data-figure-number" not in html


def test_overview_gates_v1_v13_v16_v20_ok():
    html = _render_overview()
    origin = MD
    problems = cvd.audit_figures(html, origin)
    rules = {r for p in problems for r in p["rules"]}
    assert not (rules & {"V1", "V13", "V16", "V20"}), problems
    issues, summary = cvd.audit_layout_overflow(html)
    assert not issues, (issues, summary)


def test_validate_spec_rejects_incomplete_overview():
    bad = dict(OVERVIEW_ITEM)
    bad["metrics"] = bad["metrics"][:2]
    spec = rf._build_specs([bad], MD)[0]
    assert "overview needs >= 3 metrics" in rf.validate_spec(spec)

    bad2 = dict(OVERVIEW_ITEM)
    bad2["thesis"] = {"text": "", "basis": SOURCE}
    spec2 = rf._build_specs([bad2], MD)[0]
    assert "overview needs thesis.text" in rf.validate_spec(spec2)


def test_data_falls_back_to_top_level_layers():
    spec = _overview_spec()
    assert set(("thesis", "metrics", "items", "path")) <= set(spec["data"])
    assert spec["role"] == "overview"
    assert spec["placement"] == "head"


# ---------------------------------------------------------------------------
# 头部注入 + 不占图号
# ---------------------------------------------------------------------------

def test_head_placement_lands_after_h1_before_first_h2():
    specs = rf._build_specs([OVERVIEW_ITEM, BODY_ITEM], MD)
    out, report = rf.build_output(MD, specs, replace=False, number_figures=True)
    lines = out.splitlines()
    h1 = next(i for i, ln in enumerate(lines) if ln.startswith("# "))
    h2 = next(i for i, ln in enumerate(lines) if ln.startswith("## "))
    ov = next(i for i, ln in enumerate(lines) if ln.startswith("<figure") and "overview" in ln)
    assert h1 < ov < h2, (h1, ov, h2)
    assert any(r["status"] == "OK" for r in report)


def test_body_figure_numbers_are_unchanged_by_overview():
    specs = rf._build_specs([OVERVIEW_ITEM, BODY_ITEM], MD)
    out, _report = rf.build_output(MD, specs, replace=False, number_figures=True)
    assert 'data-figure-number="1"' in out
    assert 'data-figure-number="2"' not in out
    # 概览图元不得带图号
    ov_line = next(ln for ln in out.splitlines() if "data-visual-role=" in ln)
    assert "data-figure-number" not in ov_line
    assert "id=\"fig-" not in ov_line


def test_overview_has_no_generic_variant_wrapper():
    """总览族**不套**通用变体包裹层（v5.11 Edge 验收修复）。

    实测缺陷：通用兜底变体 ``custom`` 的 CSS 带「虚线强调边 + 左缩进」，
    总览图被套上后左侧出现一条贯穿全高的竖虚线 —— 对头部信息图纯属多余装饰。
    """
    html = _render_overview()
    assert "fig-v-custom" not in html
    assert 'class="fig-v-' not in html
    assert "data-visual-variant" not in html
    assert rf.resolve_variant("总览", "四层要点卡版式") == ""


def test_other_families_keep_variant_wrapper():
    """其它族仍走通用变体（本次改动不得波及正文图元）。"""
    assert rf.resolve_variant("叙事块", "原话引用卡片版式") == "custom"
    body_html = rf.render_figure(rf._build_specs([BODY_ITEM], MD)[0])
    assert "fig-v-custom" in body_html
    assert 'data-visual-variant="custom"' in body_html


def test_output_without_overview_is_byte_identical():
    """加概览前后，正文部分必须逐字相同（只多出头部那一块）。"""
    specs = rf._build_specs([BODY_ITEM], MD)
    out_no, _ = rf.build_output(MD, specs, replace=False, number_figures=True)
    specs2 = rf._build_specs([OVERVIEW_ITEM, BODY_ITEM], MD)
    out_yes, _ = rf.build_output(MD, specs2, replace=False, number_figures=True)
    a = [ln for ln in out_no.splitlines() if not ln.startswith("<figure")]
    b = [ln for ln in out_yes.splitlines() if not ln.startswith("<figure")]
    assert a == b
    assert out_no.count("<figure") == 1 and out_yes.count("<figure") == 2
