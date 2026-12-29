#!/usr/bin/env python3
"""test_apply_patch_and_gate.py — P2-2 标准入口（v5.18）回归。"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
FX = REPO / "tests" / "regression_cases" / "error_reduction_2026-12-29"
GREEN = FX / "final_green.md"
GREEN_SPEC = FX / "final_green_spec.json"
RAW = FX / "raw.md"


def _run(*args: str, stdin_text: str | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "apply_patch_and_gate.py"), *args],
        input=stdin_text,
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )


def _copy_green(tmp_path: Path) -> Path:
    target = tmp_path / "note.md"
    shutil.copy2(GREEN, target)
    return target


def test_inline_patch_json_writes_and_gate_passes(tmp_path):
    md = _copy_green(tmp_path)
    original = md.read_bytes()
    patch = json.dumps(
        [{"old": "第一件事", "new": "头一件事", "count": 2}], ensure_ascii=False
    )
    proc = _run(
        "--md", str(md), "--patch-json", patch,
        "--spec", str(GREEN_SPEC), "--raw-md", str(RAW),
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode == 0, out[-3000:]
    assert "RESULT: WRITTEN + GATE PASS" in out
    text = md.read_text(encoding="utf-8")
    assert text.count("头一件事") == 2
    assert text.count("第一件事") == 0
    backups = list(tmp_path.glob("note.md.bak.*"))
    assert len(backups) == 1 and backups[0].read_bytes() == original


def test_patches_file_count_mismatch_refused(tmp_path):
    md = _copy_green(tmp_path)
    before = md.read_bytes()
    patches = tmp_path / "patches.json"
    patches.write_text(
        json.dumps([{"old": "第一件事", "new": "头一件事", "count": 1}], ensure_ascii=False),
        encoding="utf-8",
    )
    proc = _run("--md", str(md), str(patches))
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1
    assert "MISMATCH" in out and "REFUSED" in out
    assert md.read_bytes() == before
    assert list(tmp_path.glob("note.md.bak.*")) == []


def test_stdin_dash_patch_works(tmp_path):
    md = _copy_green(tmp_path)
    patch = json.dumps(
        [{"old": "第一件事", "new": "头一件事", "count": 2}], ensure_ascii=False
    )
    proc = _run(
        "--md", str(md), "-",
        "--spec", str(GREEN_SPEC), "--raw-md", str(RAW),
        stdin_text=patch,
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode == 0, out[-3000:]
    assert "RESULT: WRITTEN + GATE PASS" in out
    assert md.read_text(encoding="utf-8").count("头一件事") == 2


def test_stale_recap_gate_fail_rolls_back(tmp_path):
    md = _copy_green(tmp_path)
    original = md.read_bytes()
    # 同目录放一个旧 recap ⇒ quick_gate 的 recap_sync（P2-1）必判红 ⇒ 自动回滚
    recap = tmp_path / "note_recap.html"
    recap.write_text("<html><body>old</body></html>", encoding="utf-8")
    os.utime(recap, (1000, 1000))
    patch = json.dumps(
        [{"old": "第一件事", "new": "头一件事", "count": 2}], ensure_ascii=False
    )
    proc = _run(
        "--md", str(md), "--patch-json", patch,
        "--spec", str(GREEN_SPEC), "--raw-md", str(RAW),
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1, out[-2000:]
    assert "recap_sync" in out and "recap 比正文旧" in out
    assert "RESULT: GATE FAIL ⇒ 已自动回滚" in out
    assert md.read_bytes() == original
