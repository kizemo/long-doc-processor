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


def _make_skill_tree(root: Path) -> Path:
    """最小合法技能树：SKILL.md + scripts/。"""
    root.mkdir(parents=True, exist_ok=True)
    (root / "SKILL.md").write_text(
        "---\nname: long-doc-processor\ndescription: Use when test.\n---\n\nbody\n",
        encoding="utf-8",
        newline="\n",
    )
    (root / "scripts").mkdir(exist_ok=True)
    return root


def test_check_skill_flags_syntax_warning(tmp_path):
    """v5.20：非法转义序列（SyntaxWarning）必须判失败（extract_terms.py:41 同类）。"""
    root = _make_skill_tree(tmp_path / "long-doc-processor")
    (root / "scripts" / "bad.py").write_text(
        'def f():\n    """示例：**GMV**\\(通用\\)"""\n    return 1\n',
        encoding="utf-8",
    )
    issues = validate_skill.check_skill(root)
    # Python 3.14 起非法转义序列直接 SyntaxError；3.12–3.13 为 SyntaxWarning
    assert any(
        "bad.py" in i and ("SyntaxWarning" in i or "SyntaxError" in i) for i in issues
    ), issues


def test_check_deployment_consistency_payload_only_and_crlf(tmp_path):
    """v5.20：--compare 只比技能载荷；仓库级文件与 CRLF 不同步不报 FAIL。"""
    dev = tmp_path / "dev"
    dep = tmp_path / "dep"
    (dev / "references").mkdir(parents=True)
    (dev / "scripts").mkdir()
    (dev / "docs").mkdir()
    (dev / ".git").mkdir()
    (dev / "SKILL.md").write_text("---\nname: x\n---\nbody\n", encoding="utf-8")
    (dev / "references" / "a.md").write_text("alpha\nbeta\n", encoding="utf-8")
    (dev / "scripts" / "s.py").write_text("x = 1\n", encoding="utf-8")
    # 仓库级文件，不应参与对比
    (dev / "docs" / "x.md").write_text("doc\n", encoding="utf-8")
    (dev / "handoff-2026-01-01.md").write_text("handoff\n", encoding="utf-8")
    (dev / ".git" / "config").write_text("git\n", encoding="utf-8")

    (dep / "references").mkdir(parents=True)
    (dep / "scripts").mkdir()
    (dep / "SKILL.md").write_text("---\nname: x\n---\nbody\n", encoding="utf-8")
    (dep / "references" / "a.md").write_text("alpha\r\nbeta\r\n", encoding="utf-8", newline="")
    (dep / "scripts" / "s.py").write_text("x = 1\r\n", encoding="utf-8", newline="")

    assert validate_skill.check_deployment_consistency(dev, dep) == []


def test_check_deployment_consistency_flags_missing_and_diff(tmp_path):
    dev = tmp_path / "dev"
    dep = tmp_path / "dep"
    (dev / "scripts").mkdir(parents=True)
    (dev / "references").mkdir()
    (dev / "SKILL.md").write_text("same\n", encoding="utf-8")
    (dev / "references" / "a.md").write_text("only in dev\n", encoding="utf-8")
    (dev / "scripts" / "s.py").write_text("x = 1\n", encoding="utf-8")

    (dep / "scripts").mkdir(parents=True)
    (dep / "SKILL.md").write_text("same\n", encoding="utf-8")
    (dep / "scripts" / "s.py").write_text("x = 2\n", encoding="utf-8")

    issues = validate_skill.check_deployment_consistency(dev, dep)
    assert "Claude missing: references/a.md" in issues, issues
    assert "content differs: scripts/s.py" in issues, issues
