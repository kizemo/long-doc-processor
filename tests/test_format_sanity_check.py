#!/usr/bin/env python3
"""test_format_sanity_check.py — P1-4 格式自洽检查回归。"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import format_sanity_check as fsc  # noqa: E402


def test_reports_five_rule_classes():
    text = (
        "# 标题\n\n"
        "部署地址写成 198.168.xxxx 了。\n\n"
        "模型列表包含 GPT-6.3、GBT 6.2 与 多宝 DPC。\n\n"
        "服务器年费 370 亿元。\n\n"
        "AS 负责人和 AFT、ASDE 一起协作。\n\n"
        "流程分三个步骤：\n\n"
        "- 第一步甲\n"
        "- 第二步乙\n\n"
        "结束。\n"
    )
    findings = fsc.check_format(text)
    rules = {f["rule"] for f in findings}
    assert {"IPV4_SHAPE", "MODEL_FAMILY", "MAGNITUDE", "ABBR_EXPAND", "ENUM_COUNT"} <= rules
    msgs = "\n".join(f["message"] for f in findings)
    assert "198.168.xxxx" in msgs and "192.168.x.x" in msgs
    assert "GPT-6.3" in msgs
    assert "GBT 6.2" in msgs
    assert "多宝 DPC" in msgs
    assert "370 亿元" in msgs
    assert "AFT" in msgs or "ASDE" in msgs or "AS" in msgs
    assert "实际列举 2 项" in msgs


def test_clean_text_no_findings():
    text = (
        "# 标题\n\n"
        "私网地址为 192.168.1.10，合法地址 10.0.0.1。\n\n"
        "模型用 GPT-5.5 与 GPT-5.0 Pro。\n\n"
        "服务器年费 370 元。\n\n"
        "AI 负责人（人工智能负责人）与 FDE 协作。\n\n"
        "流程分两个步骤：\n\n"
        "- 第一步甲\n"
        "- 第二步乙\n"
    )
    assert fsc.check_format(text) == []


def test_code_fences_are_ignored():
    text = "```\n198.168.xxxx  GPT-6.3\n三个步骤：\n- a\n```\n\n正文正常。\n"
    assert fsc.check_format(text) == []


def test_cli_exit_code_and_report(tmp_path):
    md = tmp_path / "note.md"
    md.write_text("# 标题\n\n地址 198.168.xxxx。\n", encoding="utf-8")
    rep = tmp_path / "fmt.md"
    assert fsc.main(["--md", str(md), "--report", str(rep)]) == 1
    assert rep.exists() and "IPV4_SHAPE" in rep.read_text(encoding="utf-8")

    clean = tmp_path / "clean.md"
    clean.write_text("# 标题\n\n正文正常。\n", encoding="utf-8")
    assert fsc.main(["--md", str(clean)]) == 0
