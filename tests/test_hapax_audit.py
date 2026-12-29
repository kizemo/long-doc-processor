#!/usr/bin/env python3
"""test_hapax_audit.py — P1-1 稀缺词（hapax）审计回归。"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import hapax_audit  # noqa: E402


def test_hapax_finds_rare_unique_word_and_excludes_vocab():
    text = (
        "# 标题\n\n"
        "本段出现稀有词：骉靐，旁边有 12 件商品。\n\n"
        "独特术语只出现一次，但它已在术语表里。\n\n"
        "工作台反复出现很多次：工作台、工作台、工作台。\n"
    )
    vocab = {"独特术语", "工作台"}
    result = hapax_audit.audit_hapax(text, vocab=vocab, top=20)
    words = [it["word"] for it in result["items"]]
    assert "骉靐" in words
    assert "独特术语" not in words
    assert "工作台" not in words
    hit = next(it for it in result["items"] if it["word"] == "骉靐")
    assert hit["line"] == 3
    assert hit["score"] > 0
    assert any("罕见字" in s for s in hit["signals"])


def test_hapax_skips_code_fences():
    text = "```\n骉靐龘\n```\n\n正文没有稀有词。\n"
    result = hapax_audit.audit_hapax(text, vocab=set(), top=20)
    assert all(it["word"] != "骉靐龘" for it in result["items"])


def test_hapax_cli_writes_report_and_is_readonly(tmp_path):
    md = tmp_path / "note.md"
    md.write_text("# 标题\n\n本段出现稀有词：骉靐，旁边有 12 件商品。\n", encoding="utf-8")
    before = md.read_bytes()
    out = tmp_path / "hapax_candidates.md"
    rc = hapax_audit.main(["--md", str(md), "--out", str(out), "--top", "10"])
    assert rc == 0
    assert out.exists()
    report = out.read_text(encoding="utf-8")
    assert "只列不改" in report
    assert "骉靐" in report
    assert md.read_bytes() == before


def test_hapax_strips_high_freq_boundary_fragments():
    text = "负责承接这项工作，负责人负责说明。负责承接与负责说明内容不同。\n"
    result = hapax_audit.audit_hapax(text, vocab=set(), top=20)
    words = {it["word"] for it in result["items"]}
    # 「负责承」是「负责承接」的边界碎片，不应作为高优先级候选出现
    assert "负责承" not in words
