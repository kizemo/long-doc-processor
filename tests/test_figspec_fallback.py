# -*- coding: utf-8 -*-
"""figspec_long.fallback_item 回归：禁止切词中硬切；兜底 insight 不写套话。"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import figspec_long as FL  # noqa: E402


def test_fallback_flow_rejects_midword_slice():
    # 只有两条可切分句（一个 21 字长句被 max_len 丢弃 + 两条 9 字短句）
    # ⇒ 不得用 slice_three 硬切成「…规模和利 / 润规模同步…」这类切词中文本
    origin = "企业的经营标准是生意规模和利润规模同步扩大；也可以接受利润优先、规模适度波动的情况。"
    fb = FL.fallback_item("流程", "模块", origin, origin, 0, "流程｜箭头串联步骤图示", source=origin)
    assert fb is None


def test_fallback_flow_with_three_clauses_ok():
    origin = "先识别需求，再匹配货品，最后复盘结果。"
    fb = FL.fallback_item("流程", "模块", origin, origin, 0, "流程｜箭头串联步骤图示", source=origin)
    assert fb is not None
    labels = [s["label"] for s in fb["data"]["steps"]]
    assert labels == ["先识别需求", "再匹配货品", "最后复盘结果"]
    assert fb["insight"] == fb["relation"] and fb["insight"]
    assert "速览" not in fb["insight"]


def test_split_clauses_skips_filler_words():
    origin = "即每个月的销售占比，例如，8 月份的销售占比为 5.5%。"
    cl = FL.split_clauses(origin, origin)
    assert "例如" not in cl
    assert "即每个月的销售占比" in cl and "8 月份的销售占比为 5.5%" in cl


def test_fallback_narrative_quote_verbatim_and_no_filler():
    origin = "部分品牌增长幅度较高：两个品牌实现增长，平均增幅约为 600%，另一个增幅约为 30%。"
    fb = FL.fallback_item("叙事块", "模块", origin, origin, 0, "叙事块｜原话引用卡片版式", source=origin)
    assert fb is not None
    assert fb["data"]["quote"] == origin
    assert fb["insight"] == fb["relation"] and fb["insight"]
    assert "速览" not in fb["insight"]
    assert fb["caption"] == ""
