#!/usr/bin/env python3
"""test_fig_note_policy.py — v5.7 图注 / 结论段去过程化策略回归。

覆盖：
1. 用户 2026-12-27 点名的「口径：…正文披露的约数或确切值。」⇒ 必判红；
2. 「把原文原句拆成可视化结构，便于与上下文对照理解。」⇒ 必判红；
3. 合法的阅读信息（单位 / 时间）⇒ 通过；空串 ⇒ 通过；
4. render_figures.validate_spec 拒收带过程话术的 caption / insight，允许空 caption；
5. figspec_long.make_item / validate_item 同源策略生效。
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import fig_note_policy as P  # noqa: E402
import figspec_long as FL  # noqa: E402
import render_figures as rf  # noqa: E402

USER_CAPTION = "口径：数据时间范围为10月1日至10月31日；增长比例及降幅为正文披露的约数或确切值。"
USER_INSIGHT = "把原文原句拆成可视化结构，便于与上下文对照理解。"

_OK_NODES = [
    {"time": "10 月", "label": "启动新品牌"},
    {"time": "11 月", "label": "调整投放节奏"},
    {"time": "12 月", "label": "复盘并定型方法"},
]


def _timeline_spec(nodes=None, caption="单位：元", insight="人群推广前先算清投入产出账。"):
    return {
        "id": "t-1",
        "data-visual-id": "t-1",
        "data-visual-type": "时间线｜横向时间轴节点图",
        "data-visual-title": "关键节点",
        "data-visual-relation": "关键节点按时间顺序排列",
        "data-visual-source": "原文里的一句话",
        "title": "关键节点",
        "caption": caption,
        "insight": insight,
        "data": {"nodes": list(nodes or _OK_NODES)},
    }


def _item(**kw):
    base = {
        "id": "lf-01",
        "type": "叙事块",
        "shape": "叙事块｜引文卡片版式",
        "title": "一个短标题",
        "relation": "这一句说明了核心判断",
        "caption": "",
        "insight": "人群推广前先算清投入产出账",
        "source": "原文里的一句话是真实存在的",
        "anchor": "小节标题",
        "data": {"quote": "原文里的一句话是真实存在的"},
    }
    base.update(kw)
    return base


# ---------------------------------------------------------------------------
# 策略模块
# ---------------------------------------------------------------------------

def test_user_named_caption_flagged():
    assert P.note_problems(USER_CAPTION)
    assert P.is_meta_note(USER_CAPTION)
    assert P.sanitize_caption(USER_CAPTION) == ""


def test_process_insight_flagged_and_falls_back():
    assert P.note_problems(USER_INSIGHT)
    out = P.sanitize_insight(USER_INSIGHT, fallback="人群推广前先算清投入产出账。")
    assert out == "人群推广前先算清投入产出账。"


def test_legit_caption_passes():
    for ok in (
        "单位：元",
        "时间：2025 年 8 月至 2026 年 1 月",
        "单位：元；时间：2025 年 8 月至 2026 年 1 月",
        "",
    ):
        assert P.note_problems(ok) == [], ok
    assert P.sanitize_caption("单位：元") == "单位：元"


def test_bad_prefix_and_reading_process_regex():
    assert P.note_problems("注：本页数据为示例")
    assert P.note_problems("说明：数据均为文中数值")
    assert P.note_problems("这段分析便于读者快速理解")
    assert P.note_problems("口径：单位=次/天")


# ---------------------------------------------------------------------------
# render_figures.validate_spec
# ---------------------------------------------------------------------------

def test_validate_spec_rejects_meta_caption():
    err = rf.validate_spec(_timeline_spec(caption=USER_CAPTION))
    assert "caption" in err and "笔记处理过程话术" in err


def test_validate_spec_rejects_meta_insight():
    err = rf.validate_spec(_timeline_spec(insight=USER_INSIGHT))
    assert "insight" in err and "笔记处理过程话术" in err


def test_validate_spec_allows_empty_caption_and_clean_note():
    assert rf.validate_spec(_timeline_spec(caption="")) == ""
    assert rf.validate_spec(_timeline_spec(caption="单位：元；时间：2025 年 8 月至 2026 年 1 月")) == ""


# ---------------------------------------------------------------------------
# figspec_long 同源策略
# ---------------------------------------------------------------------------

def test_make_item_sanitizes_caption_and_insight():
    item = FL.make_item(
        "叙事块",
        {
            "title": "标题",
            "relation": "这一句说明了核心判断",
            "caption": USER_CAPTION,
            "insight": USER_INSIGHT,
            "source": "原文一句",
        },
        "小节标题",
        "叙事块｜引文卡片版式",
        0,
        fixed_source="原文一句",
    )
    assert item["caption"] == ""
    assert item["insight"] == "这一句说明了核心判断"


def test_validate_item_caption_rules():
    origin = "原文里的一句话是真实存在的，还有别的。"
    heads = {"小节标题"}
    ok_errs = FL.validate_item(_item(), origin, heads=heads)
    assert not any("caption" in e or "insight" in e for e in ok_errs), ok_errs

    bad_cap = FL.validate_item(_item(caption=USER_CAPTION), origin, heads=heads)
    assert any("caption" in e and "笔记处理过程话术" in e for e in bad_cap), bad_cap

    bad_ins = FL.validate_item(_item(insight=USER_INSIGHT), origin, heads=heads)
    assert any("insight" in e and "笔记处理过程话术" in e for e in bad_ins), bad_ins
