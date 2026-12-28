# -*- coding: utf-8 -*-
"""V21「聚合图元逐项有据」+ V18 概览角色豁免（棒 3）回归。

红线：
  * 概览图元每一条内容都必须带 basis，且 basis **逐字命中源文**；
  * 条目里的数字必须出现在自己的 basis 内（数字漂移 ⇒ 判红）；
  * 概览图元豁免 V18 的「未编号图元」与「必须被正文引用」两条；
  * 反向约束：全文概览图元**有且仅有 1 个**，且必须在第一个 <h2> 之前。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import overview_gate as OG  # noqa: E402
import check_visual_diversity as CVD  # noqa: E402
import render_figures as RF  # noqa: E402

ORIGIN = (
    "用客户数、客单价、转化率和利润同步增长识别真实增长。"
    "人群资产442.7万人，待经营人群66.8万人。"
    "转化率达到3.5%即可盈亏平衡。"
    "按成交人群成本选择并放大渠道。综合评判引流、转化与利润。"
    "结合价格带、场景与需求匹配。控制属性数量并减少库存损失。"
    "核算利润，选择渠道，经营资产。"
)

MD = f"""# 测试文档

## 1. 利润生死线

{ORIGIN}

## 2. 推广引流

梳理推广与运营的职责边界。
"""


def _basis_payload(**over):
    payload = {
        "thesis": {"text": "增长不能只看规模，还要看利润", "basis": ORIGIN},
        "metrics": [
            {"value": "442.7万人", "label": "人群资产", "basis": "人群资产442.7万人"},
            {"value": "66.8万人", "label": "待经营人群", "basis": "待经营人群66.8万人"},
            {"value": "3.5%", "label": "盈亏平衡转化", "basis": "转化率达到3.5%"},
        ],
        "items": [
            {"title": "利润增长线", "text": "客户、客单、转化与利润同步增长", "basis": ORIGIN},
            {"title": "人群成本", "text": "按成交人群成本选择并放大渠道", "basis": "按成交人群成本选择并放大渠道"},
            {"title": "渠道模型", "text": "综合评判引流、转化与利润", "basis": "综合评判引流、转化与利润"},
            {"title": "价格覆盖", "text": "结合价格带、场景与需求匹配", "basis": "结合价格带、场景与需求匹配"},
            {"title": "需求覆盖", "text": "控制属性数量并减少库存损失", "basis": "控制属性数量并减少库存损失"},
        ],
        "path": [
            {"label": "核算利润", "basis": "核算利润"},
            {"label": "选择渠道", "basis": "选择渠道"},
            {"label": "经营资产", "basis": "经营资产"},
        ],
    }
    payload.update(over)
    return payload


def _attrs(**over):
    attrs = {
        "data-visual-role": "overview",
        "data-visual-basis": json.dumps(_basis_payload(), ensure_ascii=False),
    }
    attrs.update(over)
    return attrs


# ---------------------------------------------------------------------------
# overview_gate 单体判定
# ---------------------------------------------------------------------------

def test_valid_overview_passes():
    assert OG.audit_overview_figure(_attrs(), "单位：万人、%", "增长不能只追求规模", ORIGIN) == []


def test_missing_basis_attribute_is_red():
    attrs = _attrs()
    attrs.pop("data-visual-basis")
    reasons = OG.audit_overview_figure(attrs, "", "", ORIGIN)
    assert any("data-visual-basis" in r for r in reasons), reasons


def test_broken_basis_json_is_red():
    attrs = _attrs(**{"data-visual-basis": "{不是 JSON"})
    reasons = OG.audit_overview_figure(attrs, "", "", ORIGIN)
    assert any("JSON" in r for r in reasons), reasons


def test_basis_not_verbatim_is_red():
    payload = _basis_payload()
    payload["items"][0]["basis"] = "这句话根本不在原文里"
    attrs = _attrs(**{"data-visual-basis": json.dumps(payload, ensure_ascii=False)})
    reasons = OG.audit_overview_figure(attrs, "", "", ORIGIN)
    assert any("不是原文逐字子串" in r for r in reasons), reasons


def test_digit_drift_is_red():
    payload = _basis_payload()
    payload["metrics"][0]["value"] = "442.7万人"
    payload["metrics"][0]["basis"] = "待经营人群66.8万人"
    attrs = _attrs(**{"data-visual-basis": json.dumps(payload, ensure_ascii=False)})
    reasons = OG.audit_overview_figure(attrs, "", "", ORIGIN)
    assert any("数字漂移" in r for r in reasons), reasons


def test_empty_group_is_red():
    payload = _basis_payload(path=[])
    attrs = _attrs(**{"data-visual-basis": json.dumps(payload, ensure_ascii=False)})
    reasons = OG.audit_overview_figure(attrs, "", "", ORIGIN)
    assert any("path 条目数为 0" in r for r in reasons), reasons


def test_group_over_limit_is_red():
    payload = _basis_payload()
    payload["items"] = payload["items"] * 3  # 15 条 > 上限 8
    attrs = _attrs(**{"data-visual-basis": json.dumps(payload, ensure_ascii=False)})
    reasons = OG.audit_overview_figure(attrs, "", "", ORIGIN)
    assert any("items 条目数" in r and "超出" in r for r in reasons), reasons


def test_process_wording_in_caption_is_red():
    reasons = OG.audit_overview_figure(_attrs(), "口径：数据时间范围为10月", "", ORIGIN)
    assert any("caption" in r for r in reasons), reasons


def test_process_wording_in_insight_is_red():
    reasons = OG.audit_overview_figure(_attrs(), "", "把原文原句拆成结构，便于对照理解", ORIGIN)
    assert any("insight" in r for r in reasons), reasons


def test_no_source_skips_verbatim_check_but_keeps_structure():
    attrs = _attrs()
    attrs.pop("data-visual-basis")
    reasons = OG.audit_overview_figure(attrs, "", "", None)
    assert reasons  # 结构问题仍然判红
    payload = _basis_payload()
    payload["items"][0]["basis"] = "不在原文"
    attrs2 = _attrs(**{"data-visual-basis": json.dumps(payload, ensure_ascii=False)})
    assert OG.audit_overview_figure(attrs2, "", "", None) == []  # 无 --source ⇒ 跳过逐字比对


def test_thresholds_come_from_generator_single_source():
    from figspec_overview import LIMITS as GEN_LIMITS

    assert OG.LIMITS["items_max"] == GEN_LIMITS["items_max"]
    assert OG.LIMITS["metrics_min"] == GEN_LIMITS["metrics_min"]
    assert OG.LIMITS["path_max"] == GEN_LIMITS["path_max"]


# ---------------------------------------------------------------------------
# 唯一性与位置约束
# ---------------------------------------------------------------------------

def _fig_info(start, role="overview"):
    return {"start": start, "attrs": {"data-visual-role": role}}


def test_single_overview_is_ok():
    html = "<h1>t</h1><figure data-visual-role=\"overview\"></figure><h2>a</h2>"
    infos = [{"start": html.index("<figure"), "attrs": {"data-visual-role": "overview"}}]
    assert OG.audit_overview_placement(infos, html) == []


def test_two_overviews_is_red():
    html = '<figure data-visual-role="overview"></figure><figure data-visual-role="overview"></figure>'
    infos = [
        {"start": 0, "attrs": {"data-visual-role": "overview"}},
        {"start": 10, "attrs": {"data-visual-role": "overview"}},
    ]
    issues = OG.audit_overview_placement(infos, html)
    assert any("有且仅有" in i for i in issues), issues


def test_overview_after_first_h2_is_red():
    html = "<h1>t</h1><h2>a</h2><figure data-visual-role=\"overview\"></figure>"
    infos = [{"start": html.index("<figure"), "attrs": {"data-visual-role": "overview"}}]
    issues = OG.audit_overview_placement(infos, html)
    assert any("第一个 <h2>" in i for i in issues), issues


def test_no_overview_is_not_flagged():
    html = "<h1>t</h1><h2>a</h2>"
    assert OG.audit_overview_placement([], html) == []


# ---------------------------------------------------------------------------
# V18 豁免（文档级）
# ---------------------------------------------------------------------------

OVERVIEW_FIG = (
    '<figure class="figbox" data-visual-id="ov-01" data-visual-type="总览｜四层要点卡版式" '
    'data-visual-title="全文要点总览" data-visual-relation="以利润质量为起点贯通人群与货品" '
    'data-visual-source="用客户数、客单价、转化率和利润同步增长识别真实增长" '
    'data-visual-role="overview"><figcaption class="fig-note">单位：万人</figcaption></figure>'
)
BODY_FIG = (
    '<figure class="figbox" id="fig-1" data-figure-number="1" data-visual-id="lf-01" '
    'data-visual-type="叙事块｜原话引用卡片版式" data-visual-title="原话摘录" '
    'data-visual-relation="这段表述点出了本节要处理的核心问题" '
    'data-visual-source="用客户数、客单价、转化率和利润同步增长识别真实增长" '
    '><figcaption class="fig-note">单位：元</figcaption></figure>'
)


def test_overview_is_exempt_from_unnumbered_figure_rule():
    html = f"<h1>t</h1>{OVERVIEW_FIG}<h2>一</h2>{BODY_FIG}"
    issues, _lines = CVD.audit_figure_refs(html)
    assert not any("未编号图元" in i for i in issues), issues


def test_other_unnumbered_figure_is_still_red():
    other = (
        '<figure class="figbox" data-visual-id="lf-02" data-visual-type="叙事块｜原话引用卡片版式" '
        'data-visual-title="x" data-visual-relation="y" data-visual-source="z"></figure>'
    )
    html = f"<h1>t</h1>{OVERVIEW_FIG}<h2>一</h2>{BODY_FIG}{other}"
    issues, _lines = CVD.audit_figure_refs(html)
    assert any("未编号图元" in i for i in issues), issues


def test_overview_position_rule_fires_in_v18():
    html = f"<h1>t</h1><h2>一</h2>{OVERVIEW_FIG}{BODY_FIG}"
    issues, _lines = CVD.audit_figure_refs(html)
    assert any("第一个 <h2>" in i for i in issues), issues


# ---------------------------------------------------------------------------
# V21 挂载（audit_figures 层）
# ---------------------------------------------------------------------------

def _render_overview_html(basis_payload=None, note="单位：万人、%", insight="增长不能只追求规模"):
    item = {
        "id": "ov-01",
        "role": "overview",
        "placement": "head",
        "type": "总览",
        "shape": "总览｜四层要点卡版式",
        "title": "全文要点总览",
        "relation": "以利润质量为起点，贯通人群、货品与复盘的增长路径",
        "caption": note,
        "insight": insight,
        "source": ORIGIN,
        "thesis": {"text": "增长不能只看规模，还要看利润", "basis": ORIGIN},
        "metrics": [
            {"value": "442.7万人", "label": "人群资产", "basis": "人群资产442.7万人"},
            {"value": "66.8万人", "label": "待经营人群", "basis": "待经营人群66.8万人"},
            {"value": "3.5%", "label": "盈亏平衡转化", "basis": "转化率达到3.5%"},
        ],
        "items": [
            {"title": "利润增长线", "text": "客户、客单、转化与利润同步增长", "basis": ORIGIN},
            {"title": "人群成本", "text": "按成交人群成本选择并放大渠道", "basis": "按成交人群成本选择并放大渠道"},
            {"title": "渠道模型", "text": "综合评判引流、转化与利润", "basis": "综合评判引流、转化与利润"},
            {"title": "价格覆盖", "text": "结合价格带、场景与需求匹配", "basis": "结合价格带、场景与需求匹配"},
            {"title": "需求覆盖", "text": "控制属性数量并减少库存损失", "basis": "控制属性数量并减少库存损失"},
        ],
        "path": [
            {"label": "核算利润", "basis": "核算利润"},
            {"label": "选择渠道", "basis": "选择渠道"},
            {"label": "经营资产", "basis": "经营资产"},
        ],
    }
    spec = RF._build_specs([item], MD)[0]
    html = RF.render_figure(spec)
    if basis_payload is not None:
        html = html.replace(
            'data-visual-basis="', 'data-visual-basis="' + "", 1
        )
        # 直接换掉 basis 属性值（转义后的 JSON）
        import html as _html
        import re as _re

        payload = json.dumps(basis_payload, ensure_ascii=False, separators=(",", ":"))
        escaped = _html.escape(payload, quote=True)
        html = _re.sub(r'data-visual-basis="[^"]*"', f'data-visual-basis="{escaped}"', html, count=1)
    return html


def test_audit_figures_reports_v21_on_bad_basis():
    payload = _basis_payload()
    payload["items"][0]["basis"] = "不在原文的句子"
    html = _render_overview_html(basis_payload=payload)
    problems = CVD.audit_figures(html, ORIGIN)
    rules = {r for p in problems for r in p["rules"]}
    assert "V21" in rules, problems


def test_audit_figures_passes_v21_on_good_payload():
    html = _render_overview_html()
    problems = CVD.audit_figures(html, ORIGIN)
    rules = {r for p in problems for r in p["rules"]}
    assert "V21" not in rules, problems
