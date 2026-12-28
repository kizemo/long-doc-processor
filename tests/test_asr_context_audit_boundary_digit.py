#!/usr/bin/env python3
"""回归：S1 asr_context_audit 词边界数字规则 + 修正词臆造闸门（2026-12-28 老草实测）。

缺陷 1：`_is_boundary_char` 曾把数字/%/小数点当词边界 ⇒ 种子候选「元成交」
        在「15元成交」「98元成交」中被判完整词并自动改成「15净成交」。
缺陷 2：自动替换未校验修正词依据 ⇒ 模型臆造「多链接→拆链接」被直接写回正文与错词表。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import asr_context_audit as aca  # noqa: E402


def test_digit_adjacent_is_not_boundary():
    assert not aca.all_occurrences_bounded("触达后产生15元成交，ROI 1:15。", "元成交")
    assert not aca.all_occurrences_bounded("花费100元仅带来98元成交。", "元成交")
    # 正常标点边界不受影响
    assert aca.all_occurrences_bounded("先看：双法论，再讲。", "双法论")


def test_hallucinated_correction_not_applied():
    text = "- 链接数量：多链接、多场景布局可以增加回流。\n"
    ev = "链接数量：多链接、多场景布局可以增加回流。"
    cand = aca._new_cand("多链接")
    cand.update({"count": 1, "lines": [1], "suggestions": ["拆链接"], "triggers": ["near_term"],
                 "contexts": [ev], "rule_to": "拆链接"})
    judg = {"多链接": {"from": "多链接", "to": "拆链接", "confidence": "high",
                       "evidence": ev, "reason": "臆造"}}
    new_text, items = aca.classify_and_apply(text, [cand], judg, ["多链接"], "")
    assert new_text == text
    assert items[0]["status"] == "待确认"
    assert "臆造" in items[0]["note"]


def test_keep_rule_exempts_candidate_even_with_near_trigger():
    """项目 keep 词条须把候选直接放行：不得因 near_term 触发又回到待确认 todo。"""
    text = "整体成交金额超过700万元。\n"
    rules = [{"from": "体成交", "to": "", "context": "", "keep": True, "reason": "片段噪声"}]
    cand = aca._new_cand("体成交")
    cand.update({"count": 3, "lines": [1], "suggestions": ["净成交"], "triggers": ["near_term"]})
    aca.mark_keep_candidates(text, rules, {"体成交": cand})
    assert cand.get("keep") is True
    judg = {"体成交": {"from": "体成交", "to": "净成交", "confidence": "high",
                       "evidence": "整体成交金额超过700万元。", "reason": "x"}}
    new_text, items = aca.classify_and_apply(text, [cand], judg, ["净成交"], "")
    assert new_text == text
    assert items[0]["status"] == "豁免保留"
    assert items[0]["category"] == "normal"
