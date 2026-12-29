#!/usr/bin/env python3
"""test_recap_sync_gate.py — P2-1 recap 同步硬门禁（v5.18）回归。"""
from __future__ import annotations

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


def _run(script: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )


def test_check_recap_r16_stale_vs_fresh(tmp_path):
    recap = tmp_path / "note_recap.html"
    main_md = tmp_path / "note.md"
    recap.write_text("<html><body>x</body></html>", encoding="utf-8")
    main_md.write_text("# t\n", encoding="utf-8")
    os.utime(recap, (1000, 1000))
    os.utime(main_md, (2000, 2000))
    proc = _run("check_recap.py", str(recap), "--main-md", str(main_md))
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1
    assert "R16: stale recap" in out and "note.md" in out

    # 正文比 recap 旧 ⇒ R16 通过
    os.utime(main_md, (500, 500))
    proc2 = _run("check_recap.py", str(recap), "--main-md", str(main_md))
    out2 = proc2.stdout + proc2.stderr
    assert "R16 sync gate: OK" in out2
    assert "R16: stale recap" not in out2


def test_quick_gate_fails_when_recap_is_older_than_md(tmp_path):
    md = tmp_path / "note.md"
    shutil.copy2(GREEN, md)
    recap = tmp_path / "note_recap.html"
    recap.write_text("<html></html>", encoding="utf-8")
    os.utime(recap, (1000, 1000))  # recap 比 md 旧 ⇒ 必须判红
    proc = _run(
        "quick_gate.py", "--md", str(md),
        "--spec", str(GREEN_SPEC), "--raw-md", str(RAW),
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1, out[-3000:]
    assert "[FAIL] recap_sync (rc=1)" in out
    assert "recap 比正文旧" in out
    assert "OVERALL: FAIL" in out

    # recap 更新后恢复通过
    os.utime(recap, (10**9, 10**9))
    os.utime(md, (1000, 1000))
    proc2 = _run(
        "quick_gate.py", "--md", str(md),
        "--spec", str(GREEN_SPEC), "--raw-md", str(RAW),
    )
    out2 = proc2.stdout + proc2.stderr
    assert proc2.returncode == 0, out2[-3000:]
    assert "[PASS] recap_sync (rc=0)" in out2
    assert "OVERALL: PASS" in out2
