"""tests/test_restructure_single_item.py — P1-1：单条目章自动允许单条成组。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from restructure_outline import GROUP_MIN_ITEMS, read_doc, validate_plan  # noqa: E402


def _doc(tmp_path: Path, item_counts: list):
    out = ["# 合成笔记", ""]
    for ci, n in enumerate(item_counts, 1):
        out += [f"## {ci}. 第{ci}章", ""]
        for k in range(1, n + 1):
            out += [f"### {ci}.{k} 知识点{ci}-{k}", "", "正" * 80, ""]
    p = tmp_path / "d.md"
    p.write_text("\n".join(out), encoding="utf-8")
    return read_doc(p)


def _plan(doc, sizes_per_chapter):
    chapters = []
    for ci, ch in enumerate(doc.chapters):
        groups, pos = [], 0
        for gi, size in enumerate(sizes_per_chapter[ci], 1):
            ids = [it.idx for it in ch.items[pos:pos + size]]
            pos += size
            groups.append({"title": f"主题{ci + 1}-{gi}", "items": ids, "intro": "导语。"})
        chapters.append({"h2": ch.raw_title, "groups": groups})
    return {"chapters": chapters}


def test_single_item_chapter_allowed_without_flag(tmp_path):
    """只有 1 个条目的章（_restructure_plan 会生成单条组）不再需要 --allow-single。"""
    doc = _doc(tmp_path, [1, 2])
    plan = _plan(doc, [[1], [2]])
    problems = validate_plan(doc, plan)
    assert problems == [], problems


def test_single_group_in_multi_item_chapter_still_rejected(tmp_path):
    """多条目章里拆出单条组仍要被拒（护栏不能被放宽）。"""
    doc = _doc(tmp_path, [3])
    plan = _plan(doc, [[1, 2]])
    problems = validate_plan(doc, plan)
    assert any(f"至少要 {GROUP_MIN_ITEMS} 条" in p for p in problems), problems


def test_singleton_in_two_item_chapter_rejected(tmp_path):
    doc = _doc(tmp_path, [2])
    plan = _plan(doc, [[1, 1]])
    problems = validate_plan(doc, plan)
    assert len([p for p in problems if "至少要" in p]) == 2
