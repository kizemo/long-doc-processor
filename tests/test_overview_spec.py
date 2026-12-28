# -*- coding: utf-8 -*-
"""figspec_overview 回归：basis 逐字命中 / 数字漂移 / 过程话术与套话 / 数量长度上限 /
basis 回填接地 / 确定性兜底 / 端到端（假 LLM，不联网）。

收口判据：任何路径产出的图元，**每条 basis 都必须逐字命中源文**。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import figspec_overview as FO  # noqa: E402

FIXTURE = """---
type: long-article
title: 测试文档
---
# 测试文档：增长与利润

## 1. 利润生死线：增长质量与经营成果
国内品牌增长不能只看规模，还要看利润、转化与经营质量。

#### 1.1.1 品牌增长表现
部分品牌增长幅度较高：两个品牌实现增长，平均增幅约为 600%。

## 2. 推广引流与转化结果考核
梳理推广与运营的职责边界，明确推广负责引流。

#### 2.1.1 用 2,190 换算人群资产消耗
用这里的 217 万，除以这边的 2,190，等于 9.78%。

## 18. 总结与行动建议

### 18.1 核心回顾与行动决策
回顾全文核心要点，整理可执行行动清单。

#### 18.1.1 全文要点回顾

- **1. 利润生死线：增长质量与经营成果**：用客户数、客单价、转化率和利润同步增长识别真实增长
- **2. 推广引流与转化结果考核**：用三张地图拆解半年度目标，以资产引入、转化、留存推动增长
- **3. 人群推广的时机与成本核算**：按获取L2到L5成交人群的单个成本选择并放大渠道
- **4. 成本、投入与成交逻辑**：用最小代价获取最准确的L3、L5人群并核算成交效率
- **5. 渠道选择与转化模型**：渠道应以低成本引流、转化和利润结果综合评判
- **6. 价格带覆盖与成交测算**：通过对接人获取价格带结果，按场景、价格与FAB匹配需求

#### 18.1.2 可执行行动清单

| 阶段 | 关键动作 | 量化指标 |
|---|---|---|
| 1. 利润生死线：增长质量与经营成果 | 复盘客户、转化、客单价与利润，定位下滑原因 | 至少70%的店铺实现增长，且利润同步改善 |
| 2. 推广引流与转化结果考核 | 按月度与品类拆解人群资产 | 流转效率由2.85升至2.11，人群资产442.7万人 |
| 3. 人群推广的时机与成本核算 | 统一口径测算各渠道成交人群成本 | 低于1.59元可放大，优先最低成本渠道 |
"""


def _counts(**kw):
    base = dict(FO.DEFAULT_COUNTS)
    base.update(kw)
    return base


def _raw(**kw):
    raw = {
        "title": "全文要点总览",
        "relation": "增长质量的判断标准与从流量到利润的转化链路",
        "caption": "单位：万人；时间：2026 年 8 月至 10 月",
        "insight": "把规模增长拆成客户数、客单价、转化率三条线，再按利润结果排序接受度",
        "thesis": {
            "text": "增长不能只看规模，还要看利润、转化与经营质量",
            "basis": "国内品牌增长不能只看规模，还要看利润、转化与经营质量。",
        },
        "metrics": [
            {"value": "442.7 万", "label": "人群资产",
             "basis": "流转效率由2.85升至2.11，人群资产442.7万人"},
            {"value": "70%", "label": "店铺增长",
             "basis": "至少70%的店铺实现增长，且利润同步改善"},
            {"value": "1.59 元", "label": "引流成本",
             "basis": "低于1.59元可放大，优先最低成本渠道"},
        ],
        "items": [
            {"title": "利润生死线", "text": "用客户数、客单价、转化率和利润同步增长识别真实增长",
             "basis": "用客户数、客单价、转化率和利润同步增长识别真实增长"},
            {"title": "推广引流", "text": "用三张地图拆解半年度目标，以资产引入、转化、留存推动增长",
             "basis": "用三张地图拆解半年度目标，以资产引入、转化、留存推动增长"},
            {"title": "人群推广", "text": "按获取L2到L5成交人群的单个成本选择并放大渠道",
             "basis": "按获取L2到L5成交人群的单个成本选择并放大渠道"},
            {"title": "成本成交", "text": "用最小代价获取最准确的L3、L5人群并核算成交效率",
             "basis": "用最小代价获取最准确的L3、L5人群并核算成交效率"},
            {"title": "渠道转化", "text": "渠道应以低成本引流、转化和利润结果综合评判",
             "basis": "渠道应以低成本引流、转化和利润结果综合评判"},
        ],
        "path": [
            {"label": "利润生死线", "basis": "1. 利润生死线：增长质量与经营成果"},
            {"label": "推广引流考核", "basis": "2. 推广引流与转化结果考核"},
            {"label": "人群推广时机", "basis": "3. 人群推广的时机与成本核算"},
        ],
    }
    raw.update(kw)
    return raw


# ---------------------------------------------------------------------------
# §3 校验：basis 逐字 / 数字漂移
# ---------------------------------------------------------------------------

def test_basis_must_be_literal_substring():
    fig = FO.normalize_figure(_raw(), _counts(), [])
    errs = FO.validate_figure(fig, FIXTURE)
    assert not errs, errs
    assert FO.verify_basis(fig, FIXTURE)["all_hit"]


def test_basis_not_in_source_is_rejected():
    raw = _raw()
    raw["thesis"]["basis"] = "这句话根本不在原文里出现过"
    fig = FO.normalize_figure(raw, _counts(), [])
    errs = FO.validate_figure(fig, FIXTURE)
    assert any("thesis.basis 不是原文逐字子串" in e for e in errs), errs


def test_metric_digit_drift_is_blocked():
    raw = _raw()
    raw["metrics"][0]["value"] = "442.7 万"
    raw["metrics"][0]["basis"] = "低于1.59元可放大，优先最低成本渠道"
    fig = FO.normalize_figure(raw, _counts(), [])
    errs = FO.validate_figure(fig, FIXTURE)
    assert any("数字漂移" in e for e in errs), errs


def test_item_digit_drift_is_blocked():
    raw = _raw()
    raw["items"][0]["text"] = "用 600% 的增幅识别真实增长"
    fig = FO.normalize_figure(raw, _counts(), [])
    errs = FO.validate_figure(fig, FIXTURE)
    assert any("items[0].text" in e and "数字漂移" in e for e in errs), errs


def test_path_label_digit_drift_is_blocked():
    raw = _raw()
    raw["path"][0]["label"] = "600% 增长"
    fig = FO.normalize_figure(raw, _counts(), [])
    errs = FO.validate_figure(fig, FIXTURE)
    assert any("path[0].label" in e and "数字漂移" in e for e in errs), errs


# ---------------------------------------------------------------------------
# §2 规范化：过程话术 / 套话 / 长度 / 数量
# ---------------------------------------------------------------------------

def test_caption_with_process_wording_is_sanitized_to_empty():
    raw = _raw(caption="口径：数据时间范围为10月1日至10月31日")
    fig = FO.normalize_figure(raw, _counts(), [])
    assert fig["caption"] == ""
    assert not any("caption" in e for e in FO.validate_figure(fig, FIXTURE))


def test_insight_with_process_wording_is_rejected():
    warnings: list[str] = []
    fig = FO.normalize_figure(_raw(insight="把原文原句拆成可视化结构，便于与上下文对照理解"),
                              _counts(), warnings)
    # 命中过程话术 ⇒ 丢弃（不静默替换）⇒ 校验层判红并触发重出
    assert fig["insight"] == ""
    errs = FO.validate_figure(fig, FIXTURE)
    assert any("insight" in e for e in errs), errs
    assert any("丢弃" in w for w in warnings), warnings


def test_cliche_relation_is_flagged():
    warnings: list[str] = []
    fig = FO.normalize_figure(_raw(relation="这组要点共同构成一个完整判断，便于理解"),
                              _counts(), warnings)
    # 命中套话 ⇒ 清洗；清洗后过短 ⇒ 置空 ⇒ 校验层判红
    assert fig["relation"] == ""
    errs = FO.validate_figure(fig, FIXTURE)
    assert any("relation" in e for e in errs), errs
    assert any("套话" in w for w in warnings), warnings


def test_figure_title_avoids_cliche_speedread():
    raw = _raw(title="全文要点速览")
    fig = FO.normalize_figure(raw, _counts(), [])
    assert fig["title"] == FO.DEFAULT_FIG_TITLE
    assert "速览" not in fig["title"]


def test_length_over_limit_truncates_and_records_warning():
    raw = _raw()
    raw["items"][0]["text"] = "很长的说明文字" * 6
    warnings: list[str] = []
    fig = FO.normalize_figure(raw, _counts(), warnings)
    assert len(fig["items"][0]["text"]) <= FO.LIMITS["item_text_max"]
    assert any("items.text" in w for w in warnings), warnings


def test_count_out_of_range_is_flagged():
    raw = _raw()
    raw["items"] = raw["items"][:2]
    fig = FO.normalize_figure(raw, _counts(), [])
    errs = FO.validate_figure(fig, FIXTURE)
    assert any("items 数量" in e for e in errs), errs


# ---------------------------------------------------------------------------
# §4 重试：basis 回填接地 + 逐条丢弃
# ---------------------------------------------------------------------------

def test_ground_basis_finds_literal_sentence():
    g = FO.ground_basis("用客户数、客单价、转化率和利润同步增长识别真实增长", FIXTURE)
    assert g and g in FIXTURE


def test_repair_grounds_missing_basis():
    raw = _raw()
    raw["items"][0]["basis"] = "完全对不上的依据"
    fig = FO.normalize_figure(raw, _counts(), [])
    warnings: list[str] = []
    fig = FO.repair_figure(fig, FIXTURE, warnings)
    assert fig["items"][0]["basis"] in FIXTURE
    assert any("回填接地" in w for w in warnings), warnings


def test_repair_drops_ungroundable_item():
    raw = _raw()
    raw["items"][0]["text"] = "这句话在原文里根本不存在"
    raw["items"][0]["basis"] = "同样不存在"
    fig = FO.normalize_figure(raw, _counts(), [])
    warnings: list[str] = []
    fig = FO.repair_figure(fig, FIXTURE, warnings)
    assert len(fig["items"]) == len(raw["items"]) - 1
    assert any("被丢弃" in w for w in warnings), warnings


# ---------------------------------------------------------------------------
# 确定性兜底
# ---------------------------------------------------------------------------

def test_fallback_figure_has_all_basis_literal():
    warnings: list[str] = []
    fig = FO.fallback_figure(FIXTURE, _counts(), warnings)
    vb = FO.verify_basis(fig, FIXTURE)
    assert vb["all_hit"], vb["rows"]
    assert len(fig["items"]) >= FO.LIMITS["items_min"]
    assert len(fig["metrics"]) >= FO.LIMITS["metrics_min"]
    assert len(fig["path"]) >= FO.LIMITS["path_min"]


def test_fallback_metrics_values_come_from_action_table():
    fig = FO.fallback_figure(FIXTURE, _counts(), [])
    values = [m["value"] for m in fig["metrics"]]
    assert "442.7万" in values or "70%" in values, values
    for m in fig["metrics"]:
        assert FO.digits_ok(m["value"], m["basis"])


# ---------------------------------------------------------------------------
# 端到端（假 LLM，不联网）
# ---------------------------------------------------------------------------

def test_generate_overview_end_to_end_with_fake_llm():
    payload = json.dumps(_raw(), ensure_ascii=False)
    fig, warnings = FO.generate_overview(FIXTURE, _counts(), llm_call=lambda p: payload)
    vb = FO.verify_basis(fig, FIXTURE)
    assert vb["all_hit"], vb["rows"]
    assert fig["id"] == "ov-01"
    assert fig["role"] == "overview"
    assert fig["placement"] == "head"
    assert fig["type"] == "总览"
    assert fig["shape"] == "总览｜四层要点卡版式"
    assert not FO.validate_figure(fig, FIXTURE)


def test_generate_overview_repairs_bad_basis_from_llm():
    raw = _raw()
    raw["items"][0]["basis"] = "编造的依据"
    raw["thesis"]["basis"] = "编造的依据"
    payload = json.dumps(raw, ensure_ascii=False)
    fig, warnings = FO.generate_overview(FIXTURE, _counts(), llm_call=lambda p: payload)
    assert FO.verify_basis(fig, FIXTURE)["all_hit"]
    assert any("回填接地" in w for w in warnings), warnings


def test_generate_overview_falls_back_when_llm_broken():
    def boom(prompt):
        raise RuntimeError("模拟后端挂掉")

    fig, warnings = FO.generate_overview(FIXTURE, _counts(), llm_call=boom)
    assert FO.verify_basis(fig, FIXTURE)["all_hit"]
    assert any("兜底" in w for w in warnings), warnings


def test_generate_overview_falls_back_on_garbage_output():
    fig, warnings = FO.generate_overview(FIXTURE, _counts(), llm_call=lambda p: "这不是 JSON")
    assert FO.verify_basis(fig, FIXTURE)["all_hit"]
    assert any("兜底" in w for w in warnings), warnings


def test_caption_derived_from_metric_units_when_empty():
    raw = _raw(caption="")
    warnings: list[str] = []
    fig = FO.normalize_figure(raw, _counts(), warnings)
    assert fig["caption"] == ""
    fig = FO.apply_caption_fallback(fig, FIXTURE, warnings)
    assert fig["caption"] == "单位：万、%、元"   # 442.7 万 / 70% / 1.59 元
    assert any("派生" in w for w in warnings), warnings
    assert not FO.note_problems(fig["caption"])


def test_caption_derivation_does_not_fabricate_time_window():
    fig = FO.normalize_figure(_raw(caption=""), _counts(), [])
    fig = FO.apply_caption_fallback(fig, FIXTURE, [])
    assert "时间" not in fig["caption"]


def test_verify_basis_reports_miss():
    fig = FO.normalize_figure(_raw(), _counts(), [])
    fig["items"][0]["basis"] = "不在原文里"
    vb = FO.verify_basis(fig, FIXTURE)
    assert not vb["all_hit"]
    assert vb["hit"] == vb["total"] - 1


def test_no_llm_path_uses_only_deterministic_fallback():
    fig = FO.fallback_figure(FIXTURE, _counts(), [])
    assert FO.verify_basis(fig, FIXTURE)["all_hit"]
