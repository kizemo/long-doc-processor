#!/usr/bin/env python3
"""test_forbidden_lexicon.py — 禁词单一数据源（P0-4 · v5.16）回归。"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import fig_note_policy  # noqa: E402
import forbidden_lexicon as fl  # noqa: E402
import verify_all  # noqa: E402


def test_yaml_loads_three_groups():
    lex = fl.load_lexicon()
    assert set(lex) >= {"role_persona", "course_lexicon", "v19"}
    assert fl.role_persona_keywords(lex) == [
        "学员", "讲师", "主讲导师", "大力老师", "授课老师", "教练",
    ]
    assert "讲师指出" in fl.role_persona_phrases(lex)
    assert "课堂" in fl.course_hard(lex)
    assert fl.course_soft(lex) == ["答疑", "开场", "本次", "教学", "课时"]
    assert "口径" in fl.v19_patterns(lex)
    assert "注：" in fl.v19_prefixes(lex)
    assert fl.v19_regexes(lex) == ["便于[^。；;]{0,24}理解"]


def test_verify_all_reads_same_source():
    lex = fl.load_lexicon()
    assert verify_all.COURSE_LEXICON_HARD == fl.course_hard(lex)
    assert verify_all.COURSE_LEXICON_SOFT == fl.course_soft(lex)


def test_fig_note_policy_reads_same_source():
    lex = fl.load_lexicon()
    assert list(fig_note_policy.BAD_NOTE_PATTERNS) == fl.v19_patterns(lex)
    assert list(fig_note_policy.BAD_PREFIXES) == fl.v19_prefixes(lex)
    assert fig_note_policy.note_problems("口径：数据时间范围为10月") != []
    assert fig_note_policy.note_problems("单位：元") == []


def test_verify_all_role_persona_reports_and_quote_exempts(tmp_path):
    bad = tmp_path / "bad.md"
    bad.write_text("# 标题\n\n讲师的主图工作台独立运行时保留九张图。\n", encoding="utf-8")
    r = verify_all.verify_no_role_persona_extended(bad)
    assert not r.passed
    assert "讲师" in r.details[0]

    quoted = tmp_path / "quoted.md"
    quoted.write_text('# 标题\n\n他说“讲师说要先跑通流程”，这是引语。\n', encoding="utf-8")
    assert verify_all.verify_no_role_persona_extended(quoted).passed


def test_verify_all_course_lexicon_reports_from_yaml(tmp_path):
    p = tmp_path / "course.md"
    p.write_text("# 标题\n\n下面五个场景是课堂推演：\n", encoding="utf-8")
    r = verify_all.verify_no_course_lexicon(p)
    assert not r.passed
    assert "课堂" in r.details[0]


def test_scan_forbidden_four_incidents_one_table():
    assert ("course_lexicon", "课堂") in fl.scan_forbidden("下面五个场景是课堂推演：")
    assert ("role_persona", "讲师") in fl.scan_forbidden("讲师的主图工作台独立运行时保留九张图。")
    assert ("role_persona", "学员") in fl.scan_forbidden("看入口：学员打开后台时")
    assert ("v19", "口径") in fl.scan_forbidden(
        "口径：数据时间范围为10月", groups=("v19",)
    )
    # 课程/角色两组的命中都会被同一份表报出
    hits = fl.scan_forbidden("课堂 讲师 学员")
    assert ("course_lexicon", "课堂") in hits
    assert ("role_persona", "讲师") in hits
    assert ("role_persona", "学员") in hits
