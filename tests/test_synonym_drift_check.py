#!/usr/bin/env python3
"""test_synonym_drift_check.py — P1-3 同义词漂移检查回归。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import synonym_drift_check as sdc  # noqa: E402

FX = REPO / "tests" / "regression_cases" / "error_reduction_2026-12-29"


def test_old_term_residue_and_protected_drift_alerts(tmp_path):
    lock = {
        "protected_terms": {"方法论": ["builtin"]},
        "wrong_terms": {"岗位认证": "岗位 Agent"},
        "paraphrase_ok": ["方法学"],
    }
    md = tmp_path / "note.md"
    md.write_text(
        "# 标题\n\n岗位 Agent 已经占主导：岗位 Agent、岗位 Agent。\n"
        "但旧词岗位认证还残留一次。\n\n方法学 方法学 反复出现。\n",
        encoding="utf-8",
    )
    rc = sdc.main(["--md", str(md), "--lock", str(_write_lock(tmp_path, lock)),
                   "--report", str(tmp_path / "drift.md")])
    assert rc == 1
    rep = (tmp_path / "drift.md").read_text(encoding="utf-8")
    assert "| 岗位认证 | 岗位 Agent | 1 | 3 |" in rep
    assert "| 方法论 |" in rep and "方法学" in rep


def test_clean_text_no_alerts(tmp_path):
    lock = {
        "protected_terms": {"方法论": ["builtin"]},
        "wrong_terms": {"岗位认证": "岗位 Agent"},
        "paraphrase_ok": ["方法学"],
    }
    md = tmp_path / "note.md"
    md.write_text("# 标题\n\n岗位 Agent 已占主导，岗位 Agent 反复出现。方法论完整。\n", encoding="utf-8")
    rc = sdc.main(["--md", str(md), "--lock", str(_write_lock(tmp_path, lock))])
    assert rc == 0


def test_builtin_corrections_backfilled_and_catches_red_fixture():
    corr = sdc.load_corrections_map([sdc.BUILTIN_CORRECTIONS])
    for frm in ("私有岗位认证", "岗位认证", "女佣护马甲主图生产", "烟阻", "口袋子",
                "GPT-6.3", "多宝 DPC", "容光分析方法"):
        assert frm in corr, frm
    assert corr["岗位认证"]["to"] == "岗位 Agent"
    assert corr["私有岗位认证"]["to"] == "私有岗位 Agent"

    text = (FX / "first_red.md").read_text(encoding="utf-8")
    result = sdc.check_drift(text, lock=None, corrections=corr, top=10)
    olds = {x["from"]: x for x in result["old_left"]}
    assert "岗位认证" in olds and olds["岗位认证"]["right_count"] >= 2
    assert "私有岗位认证" in olds


def test_integration_red_fixture_cli_reports_residue(tmp_path):
    rep = tmp_path / "drift.md"
    rc = sdc.main(["--md", str(FX / "first_red.md"), "--report", str(rep)])
    assert rc == 1
    body = rep.read_text(encoding="utf-8")
    assert "岗位认证" in body and "私有岗位认证" in body


def _write_lock(tmp_path: Path, lock: dict) -> Path:
    p = tmp_path / "lexicon_lock.json"
    p.write_text(json.dumps(lock, ensure_ascii=False), encoding="utf-8")
    return p
