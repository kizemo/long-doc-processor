#!/usr/bin/env python3
"""test_quick_gate.py — 四连快速门禁（P0-1 · v5.16）回归，金样本正反判。"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import quick_gate  # noqa: E402

FX = REPO / "tests" / "regression_cases" / "error_reduction_2026-12-29"
RED = FX / "first_red.md"
RED_SPEC = FX / "first_red_merged_spec.json"
GREEN = FX / "final_green.md"
GREEN_SPEC = FX / "final_green_spec.json"
RAW = FX / "raw.md"
GREEN_HTML = FX / "final_green.html"


def _run(*args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "quick_gate.py"), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )


def test_red_fixture_reports_five_red_classes():
    proc = _run("--md", str(RED), "--spec", str(RED_SPEC), "--raw-md", str(RAW))
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1, out[-2000:]
    # 1) G21 第 18 章
    assert "G21_SECTION_PARAGRAPHS" in out
    assert "18. 工具验证与工作台开发路径" in out
    assert "散文段 10>8、正文 1238>1200 字" in out
    # 2) 3 段超 120 字
    assert "超阈值：散文段 3" in out
    assert "判红：FAIL" in out
    # 3) 课堂 1 处 + 讲师/学员 2 处（同一份禁词表）
    assert "3 处课堂框架词" in out
    assert "L804 含 '课堂'" in out
    assert "NO_ROLE_PERSONA_EXTENDED: 0/1 pass" in out
    assert "line 1437: '讲师'" in out
    assert "line 1450: '学员'" in out
    # 4) V8 figure#4
    assert "figure#4 (id=lf-03)" in out
    assert "私有岗位认证负责承担专业工作" in out
    # 汇总
    assert "[FAIL] check_quality_gates (rc=1)" in out
    assert "[FAIL] check_long_paragraphs (rc=1)" in out
    assert "[FAIL] verify_all (rc=1)" in out
    assert "[FAIL] spec_v8_labels (rc=1)" in out
    assert "OVERALL: FAIL" in out


def test_green_fixture_all_gates_pass():
    proc = _run(
        "--md", str(GREEN), "--spec", str(GREEN_SPEC),
        "--raw-md", str(RAW), "--html", str(GREEN_HTML),
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode == 0, out[-3000:]
    assert "OVERALL: PASS" in out
    assert "[PASS] check_quality_gates (rc=0)" in out
    assert "[PASS] check_long_paragraphs (rc=0)" in out
    assert "[PASS] verify_all (rc=0)" in out
    assert "[PASS] check_visual_diversity (rc=0)" in out
    assert "[PASS] spec_v8_labels (rc=0)" in out
    assert "[OK] 全部验证通过" in out
    assert "[FAIL]" not in out


def test_spec_v8_hits_missing_label_and_passes_when_present(tmp_path):
    spec = tmp_path / "spec.json"
    spec.write_text(
        '{"figures": [{"id": "lf-03", "type": "步骤卡", '
        '"data": {"steps": [{"title": "私有岗位认证负责承担专业工作"}]}}]}',
        encoding="utf-8",
    )
    hits, n = quick_gate.spec_label_v8_hits(spec, "正文没有这个标签。")
    assert n == 1
    assert len(hits) == 1 and "figure#1" in hits[0]
    assert "私有岗位认证负责承担专业工作" in hits[0]

    hits2, n2 = quick_gate.spec_label_v8_hits(
        spec, "私有岗位认证负责承担专业工作，确在原文。"
    )
    assert n2 == 1 and hits2 == []


def test_spec_overview_is_counted_first_like_rendered_doc(tmp_path):
    spec = tmp_path / "spec.json"
    spec.write_text(
        '{"figures": ['
        '{"id": "lf-01", "type": "时间线", "data": {"nodes": [{"label": "甲节点"}]}},'
        '{"id": "lf-02", "type": "流程", "data": {"steps": [{"title": "乙步骤"}]}},'
        '{"id": "lf-03", "type": "步骤卡", "data": {"steps": [{"title": "丙步骤"}]}},'
        '{"id": "ov-01", "type": "总览", "data": {"items": [{"title": "丁要点"}]}}'
        ']}',
        encoding="utf-8",
    )
    hits, _ = quick_gate.spec_label_v8_hits(spec, "甲节点 乙步骤 丁要点")
    assert len(hits) == 1
    assert hits[0].startswith("figure#4 (id=lf-03)")
    assert "丙步骤" in hits[0]


def test_patch_forbidden_scan_blocks_role_and_warns_v19(tmp_path):
    patch = tmp_path / "patch.json"
    patch.write_text(
        '[{"old": "a", "new": "讲师指出这个方法可行", "count": 1},'
        ' {"old": "b", "new": "口径：本图数据", "count": 1}]',
        encoding="utf-8",
    )
    blocking, warnings = quick_gate._scan_patch_forbidden(patch)
    assert any("role_persona" in b and "讲师" in b for b in blocking)
    assert any("v19" in w for w in warnings)


def test_recap_mtime_hint(tmp_path):
    md = tmp_path / "note.md"
    recap = tmp_path / "note_recap.html"
    md.write_text("# t\n", encoding="utf-8")
    recap.write_text("<html></html>", encoding="utf-8")
    os.utime(recap, (1000, 1000))
    os.utime(md, (2000, 2000))
    hint = quick_gate._recap_hint(md, None)
    assert hint is not None and "recap 比正文旧" in hint
    # recap 更新时不再提示
    os.utime(recap, (3000, 3000))
    assert quick_gate._recap_hint(md, None) is None
