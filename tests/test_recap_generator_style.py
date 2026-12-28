#!/usr/bin/env python3
"""test_recap_generator_style.py — recap 生成器「去套话」单测（v5.10）。

覆盖：
  * 洞察命中套话 ⇒ 留空（不写「抓住…的要点，是…的关键一步」这类空转句）；
  * 摘要命中套话 ⇒ 换成**内容型**兜底（原文首句带事实），而不是模板句；
  * LLM 调用失败 ⇒ 兜底仍是内容型句子，且洞察为空；
  * 正常输出原样透传；
  * 提示词带禁用清单与「洞察必须是新判断」约束。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import figspec_recap as R  # noqa: E402
from recap_style_policy import cliche_prompt_hint, is_cliche  # noqa: E402

BODY = (
    "先测小预算，再盯关键指标，最后决定去留。\n"
    "单日消耗控制在 5 元/天，测试周期为 7 天，留存率门槛为 3%。\n"
    "这句只是过渡，没有数字也没有方法名。\n"
)


def test_insight_cliche_is_dropped():
    """洞察命中套话 ⇒ 留空（由调用方省略该块），不写第二句套话。"""
    raw = "摘要：投放要先把预算压到 5 元/天。\n洞察：抓住渠道管理的要点，是落到执行的关键一步。"
    summary, insight = R.parse_mod_summary(raw, "投放门槛")
    assert insight == "", insight
    assert not is_cliche(summary), summary


def test_clean_output_passes_through():
    """正常摘要与洞察原样透传。"""
    raw = "摘要：先测小预算，再盯关键指标，最后决定去留。\n洞察：留存率低于 3% 的渠道应立即关闭。"
    summary, insight = R.parse_mod_summary(raw, "投放门槛")
    assert summary.startswith("先测小预算"), summary
    assert insight == "留存率低于 3% 的渠道应立即关闭。", insight


def test_cliche_summary_falls_back_to_concrete_sentence(monkeypatch):
    """LLM 返回套话摘要 ⇒ 换成原文里的内容型句子（不是模板句）。"""
    raw = "摘要：这组要点共同构成一个完整判断。\n洞察：便于理解本节内容。"
    monkeypatch.setattr(R.G, "llm", lambda prompt: raw)
    summary, insight = R.write_mod_summary("投放门槛", BODY)
    assert not is_cliche(summary), summary
    assert "小预算" in summary or "5 元/天" in summary, summary
    assert insight == "", insight


def test_llm_failure_falls_back_to_body_sentence(monkeypatch):
    """LLM 抛错 ⇒ 兜底仍是内容型句子，洞察为空。"""

    def boom(prompt):  # noqa: ANN001, ARG001
        raise RuntimeError("llm unavailable")

    monkeypatch.setattr(R.G, "llm", boom)
    summary, insight = R.write_mod_summary("投放门槛", BODY)
    assert summary and not is_cliche(summary), summary
    assert "小预算" in summary or "5 元/天" in summary, summary
    assert insight == "", insight


def test_first_concrete_sentence_prefers_fact_bearing_line():
    """兜底取第一句带事实（数字或方法词）的原文句。"""
    out = R.first_concrete_sentence(BODY)
    assert out, "应取到一句原文"
    assert not is_cliche(out), out
    assert "小预算" in out or "5 元/天" in out, out


def test_mod_prompt_carries_cliche_ban():
    """提示词必须带禁用清单与「洞察是新判断」约束。"""
    prompt = R.MOD_PROMPT.format(title="T", body="B", cliche_hint=cliche_prompt_hint())
    assert "不得用套话" in prompt
    assert "便于理解" in prompt
    assert "新的判断" in prompt
