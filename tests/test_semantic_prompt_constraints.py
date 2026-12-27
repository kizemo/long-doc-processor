#!/usr/bin/env python3
"""test_semantic_prompt_constraints.py — v5.7 语义阶段「成句与通顺」硬约束落文档。"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DOC = REPO / "references" / "phase-1.7-semantic-pass.md"


def test_semantic_pass_doc_has_fluency_rule():
    text = DOC.read_text(encoding="utf-8")
    assert "规约 9" in text
    assert "FLUENCY-SUBJECT-INTACT" in text
    assert "不得删主语" in text
    assert "名词化残句" in text
    assert "逐段自检" in text
    # 点名反例（2026-12-27 用户反馈）
    assert "标准是在过去一年同时运营这 200 个品牌" in text
