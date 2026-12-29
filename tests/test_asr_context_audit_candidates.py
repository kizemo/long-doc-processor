#!/usr/bin/env python3
"""test_asr_context_audit_candidates.py — P1-2 单源候选模式（--candidates）回归。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import asr_context_audit as aca  # noqa: E402


def _rules():
    return [{"from": "女佣护马甲", "to": "羽绒服马甲", "context": "", "keep": False, "reason": ""}]


def test_single_source_rows_and_lexicon_covered():
    text = "# 标题\n\n本段使用女佣护马甲处理主图工作。\n"
    rows = aca.single_source_suspects(text, rules=_rules(), terms=["工作台"])
    row = next(r for r in rows if r["word"] == "女佣护马甲")
    assert row["confidence"] == "high"
    assert "known_rule" in row["triggers"]
    assert row["lexicon_covered"] == "未提供 lexicon_lock"

    lock = {"wrong_terms": {}, "protected_terms": {}, "paraphrase_ok": []}
    rows2 = aca.single_source_suspects(text, rules=_rules(), terms=[], lock=lock)
    row2 = next(r for r in rows2 if r["word"] == "女佣护马甲")
    assert row2["lexicon_covered"] == "否"

    # 被 lexicon 覆盖后证据源变成 2 个（known_rule + lexicon）⇒ 不再算单源候选
    lock2 = {"wrong_terms": {"女佣护马甲": "羽绒服马甲"}, "protected_terms": {}, "paraphrase_ok": []}
    rows3 = aca.single_source_suspects(text, rules=_rules(), terms=[], lock=lock2)
    assert all(r["word"] != "女佣护马甲" for r in rows3)


def test_cli_candidates_mode_readonly(tmp_path, monkeypatch):
    src = tmp_path / "in.md"
    src.write_text("# 标题\n\n本段使用女佣护马甲处理主图工作。\n", encoding="utf-8")
    before = src.read_bytes()
    report = tmp_path / "suspects.md"
    cands = tmp_path / "suspects.json"
    monkeypatch.setattr(aca, "load_corrections", lambda paths: _rules())
    monkeypatch.setattr(aca, "load_terms", lambda files: [])
    rc = aca.main(["--src", str(src), "--candidates",
                   "--report", str(report), "--candidates-out", str(cands)])
    assert rc == 0
    assert src.read_bytes() == before
    body = report.read_text(encoding="utf-8")
    assert "单源疑似" in body and "女佣护马甲" in body
    data = json.loads(cands.read_text(encoding="utf-8"))
    assert any(x["word"] == "女佣护马甲" for x in data)


def test_normal_mode_requires_dst(tmp_path):
    src = tmp_path / "in.md"
    src.write_text("# 标题\n\n正文。\n", encoding="utf-8")
    assert aca.main(["--src", str(src)]) == 2
