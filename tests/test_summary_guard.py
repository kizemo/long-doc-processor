"""tests/test_summary_guard.py — P0-3：总结章「只替换末尾 + 字数守恒」护栏。"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import summary_guard as sg  # noqa: E402
from summary_guard import (  # noqa: E402
    SummaryGuardError,
    apply_summary_chapter,
    has_trailing_summary_chapter,
    strip_summary_chapter,
)

CHAPTER = "## 4. 总结与行动建议\n\n### 4.1 全文要点回顾\n\n- 要点\n\n### 4.2 可执行行动清单\n\n| 阶段 | 动作 | 指标 |\n|---|---|---|\n| A | B | C |\n"


def test_mid_document_summary_is_not_stripped_three_belly_regression():
    """三胖事故形态：semantic 自造的总结章在第 2 位，后面还有 2 章正文。"""
    base = ("# T\n\n## 1. 利润生死线\n\n正文一。\n\n## 2. 总结与行动建议\n\n伪总结。\n\n"
            "### 2.1 全文要点回顾\n\n- 伪\n\n## 3. 推广转化\n\n正文三。\n\n## 4. 人群资产\n\n正文四。\n")
    stripped, had = strip_summary_chapter(base)
    assert had is False
    assert stripped == base
    merged = apply_summary_chapter(base, CHAPTER)
    assert "## 3. 推广转化" in merged and "## 4. 人群资产" in merged
    assert "正文四" in merged
    assert merged.rstrip().endswith("| A | B | C |")
    assert has_trailing_summary_chapter(merged) is True


def test_trailing_summary_is_replaced_not_duplicated():
    base = ("# T\n\n## 1. 利润生死线\n\n" + "正文" * 100 + "\n\n"
            "## 2. 总结与行动建议\n\n旧总结内容。\n")
    stripped, had = strip_summary_chapter(base)
    assert had is True
    merged = apply_summary_chapter(base, "## 2. 总结与行动建议\n\n新总结内容。\n")
    assert "旧总结内容" not in merged
    assert merged.count("总结与行动建议") == 1
    assert "新总结内容" in merged
    assert "## 1. 利润生死线" in merged


def test_shrink_guard_refuses_tiny_chapter_or_missing_heading():
    base = "# T\n\n## 1. 章\n\n" + "正文" * 300 + "\n"
    with pytest.raises(SummaryGuardError):
        apply_summary_chapter(base, "")
    with pytest.raises(SummaryGuardError):
        apply_summary_chapter(base, "## 2. 随便什么标题\n\n内容")


def test_shrink_guard_refuses_when_old_summary_swallows_body():
    """旧总结章占全文 ≥50% ⇒ 疑似匹配错位吞掉正文 ⇒ 拒绝。"""
    base = ("# T\n\n## 1. 章\n\n短正文。\n\n## 2. 总结与行动建议\n\n"
            + "总结内容" * 200 + "\n")
    with pytest.raises(SummaryGuardError):
        apply_summary_chapter(base, "## 2. 总结与行动建议\n\n新总结。\n")


def test_cli_compose_and_check(tmp_path):
    base_p = tmp_path / "base.md"
    base_p.write_text("# T\n\n## 1. 章\n\n正文。\n\n## 2. 总结与行动建议\n\n伪总结。\n\n## 3. 后文\n\n后文。\n",
                      encoding="utf-8")
    chap_p = tmp_path / "chapter.md"
    chap_p.write_text("## 4. 总结与行动建议\n\n### 4.1 全文要点回顾\n\n- 要点\n", encoding="utf-8")
    out_p = tmp_path / "out.md"
    assert sg.main(["--compose", str(base_p), str(chap_p), str(out_p)]) == 0
    txt = out_p.read_text(encoding="utf-8")
    assert "## 3. 后文" in txt and txt.rstrip().endswith("- 要点")
    assert sg.main(["--check", str(out_p)]) == 0
    assert sg.main(["--check", str(base_p)]) == 1
