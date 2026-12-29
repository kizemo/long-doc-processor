#!/usr/bin/env python3
"""test_apply_patch.py — 补丁原子化 + 强制 dry-run（P0-2 · v5.16）回归。"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import apply_patch  # noqa: E402

FX = REPO / "tests" / "regression_cases" / "error_reduction_2026-12-29"
GREEN = FX / "final_green.md"
GREEN_SPEC = FX / "final_green_spec.json"
RAW = FX / "raw.md"
GREEN_HTML = FX / "final_green.html"


def _run(*args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "apply_patch.py"), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )


def _copy_green(tmp_path: Path) -> Path:
    target = tmp_path / "note.md"
    shutil.copy2(GREEN, target)
    return target


def _write_patches(tmp_path: Path, patches: list[dict]) -> Path:
    p = tmp_path / "patches.json"
    p.write_text(json.dumps(patches, ensure_ascii=False), encoding="utf-8")
    return p


def test_count_mismatch_refuses_and_disk_unchanged(tmp_path):
    md = _copy_green(tmp_path)
    before = md.read_bytes()
    patches = _write_patches(tmp_path, [
        {"old": "第一件事", "new": "头一件事", "count": 1},  # 实际 2 处
    ])
    proc = _run("--md", str(md), str(patches))
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1
    assert "old 命中 2，断言 count=1 ⇒ MISMATCH" in out
    assert "REFUSED" in out and "磁盘零变化" in out
    assert md.read_bytes() == before
    assert list(tmp_path.glob("note.md.bak.*")) == []


def test_count_two_writes_backup_and_passes_quick_gate(tmp_path):
    md = _copy_green(tmp_path)
    original = md.read_bytes()
    patches = _write_patches(tmp_path, [
        {"old": "第一件事", "new": "头一件事", "count": 2},
    ])
    proc = _run(
        "--md", str(md), str(patches),
        "--spec", str(GREEN_SPEC), "--raw-md", str(RAW), "--html", str(GREEN_HTML),
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode == 0, out[-3000:]
    assert "old 命中 2，断言 count=2 ⇒ OK" in out
    assert "RESULT: WRITTEN + GATE PASS" in out
    text = md.read_text(encoding="utf-8")
    assert text.count("头一件事") == 2
    assert text.count("第一件事") == 0
    assert b"\r\n" not in md.read_bytes()
    backups = list(tmp_path.glob("note.md.bak.*"))
    assert len(backups) == 1
    assert backups[0].read_bytes() == original


def test_forbidden_new_text_refused_before_write(tmp_path):
    md = _copy_green(tmp_path)
    before = md.read_bytes()
    patches = _write_patches(tmp_path, [
        {"old": "第一件事", "new": "讲师指出要这样做", "count": 2},
    ])
    proc = _run("--md", str(md), str(patches))
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1
    assert "[阻断]" in out and "role_persona" in out and "讲师" in out
    assert "REFUSED（new 文本命中禁词，未写盘）" in out
    assert md.read_bytes() == before
    assert list(tmp_path.glob("note.md.bak.*")) == []


def test_gate_fail_rolls_back_automatically(tmp_path):
    md = _copy_green(tmp_path)
    original = md.read_bytes()
    # 把两处「共同承接」换成超长串 ⇒ 写盘后长段落门禁判红 ⇒ 自动回滚
    patches = _write_patches(tmp_path, [
        {"old": "共同承接", "new": "共同承接" + "长" * 140, "count": 2},
    ])
    proc = _run(
        "--md", str(md), str(patches),
        "--spec", str(GREEN_SPEC), "--raw-md", str(RAW),
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1, out[-2000:]
    assert "RESULT: GATE FAIL ⇒ 已自动回滚" in out
    assert md.read_bytes() == original
    assert len(list(tmp_path.glob("note.md.bak.*"))) == 1


def test_dry_run_writes_nothing(tmp_path):
    md = _copy_green(tmp_path)
    before = md.read_bytes()
    patches = _write_patches(tmp_path, [
        {"old": "第一件事", "new": "头一件事", "count": 2},
    ])
    proc = _run("--md", str(md), str(patches), "--dry-run")
    out = proc.stdout + proc.stderr
    assert proc.returncode == 0
    assert "RESULT: DRY-RUN OK" in out
    assert md.read_bytes() == before
    assert list(tmp_path.glob("note.md.bak.*")) == []


def test_load_patches_accepts_wrapper_object(tmp_path):
    p = _write_patches(tmp_path, [{"old": "a", "new": "b", "count": 2}])
    data = json.loads(p.read_text(encoding="utf-8"))
    wrapped = tmp_path / "wrapped.json"
    wrapped.write_text(json.dumps({"patches": data}, ensure_ascii=False), encoding="utf-8")
    patches = apply_patch.load_patches(wrapped)
    assert patches == [{"old": "a", "new": "b", "count": 2}]
