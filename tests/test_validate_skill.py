#!/usr/bin/env python3
"""test_validate_skill.py — validate_skill 的代码块死链豁免（v5.16）回归。"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import validate_skill  # noqa: E402


def test_strip_code_for_links_ignores_fenced_and_inline_examples():
    text = (
        "真实链接：[doc](references/a.md)\n"
        "行内示例：`[text](url)` 与 `![alt](url)`\n"
        "```markdown\n![图](img/missing.jpg)\n[坏链](nowhere.md)\n```\n"
    )
    stripped = validate_skill.strip_code_for_links(text)
    assert "references/a.md" in stripped
    assert "url" not in stripped
    assert "missing.jpg" not in stripped
    assert "nowhere.md" not in stripped


def test_validate_skill_passes_on_repo_root():
    issues = validate_skill.check_skill(REPO)
    assert issues == []
