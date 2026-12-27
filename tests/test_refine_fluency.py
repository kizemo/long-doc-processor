#!/usr/bin/env python3
"""test_refine_fluency.py — v5.7 S3 精炼「成句与通顺」软反馈回归。"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import refine_stage as RS  # noqa: E402

BAD_SENTENCE = "标准是在过去一年同时运营这 200 个品牌。"
GOOD_SENTENCE = "团队在过去一年同时运营了这 200 个品牌。"


def test_residual_flags_catch_user_sentence():
    flags = RS.residual_fluency_flags(BAD_SENTENCE)
    assert flags
    assert any("标准是在" in f for f in flags)


def test_residual_flags_pass_clean_sentence():
    assert RS.residual_fluency_flags(GOOD_SENTENCE) == []


def test_chunk_prompt_contains_fluency_rule():
    assert "成句与通顺" in RS.CHUNK_PROMPT
    assert "不得为压缩而删去主语" in RS.CHUNK_PROMPT
    assert BAD_SENTENCE.rstrip("。") in RS.CHUNK_PROMPT


def test_run_chunk_soft_retries_then_accepts(monkeypatch):
    chunk = {"id": "c-h2-0", "kind": "h2lead", "body": BAD_SENTENCE, "tables": [], "h4": []}
    calls = []

    def fake_ask(prompt, model, problems, max_tokens):
        calls.append(list(problems))
        return BAD_SENTENCE

    monkeypatch.setattr(RS, "ask", fake_ask)
    rec = RS.run_chunk(chunk, "fake-model", [], 120)
    assert rec["status"] == "ok"
    assert rec["attempts"] == 3
    assert len(calls) == 3
    # 第 2 次起带软反馈
    assert any("疑似缺主语/残句" in p for p in calls[1])
    assert any("通顺提醒（未强制）" in n for n in rec["notes"])


def test_run_chunk_stops_retrying_when_fluent(monkeypatch):
    chunk = {"id": "c-h2-0", "kind": "h2lead", "body": BAD_SENTENCE, "tables": [], "h4": []}
    outs = [BAD_SENTENCE, GOOD_SENTENCE]
    calls = []

    def fake_ask(prompt, model, problems, max_tokens):
        calls.append(list(problems))
        return outs[min(len(calls) - 1, len(outs) - 1)]

    monkeypatch.setattr(RS, "ask", fake_ask)
    rec = RS.run_chunk(chunk, "fake-model", [], 120)
    assert rec["status"] == "ok"
    assert rec["attempts"] == 2
    assert any("疑似缺主语/残句" in p for p in calls[1])
    assert not any("通顺提醒（未强制）" in n for n in rec["notes"])
