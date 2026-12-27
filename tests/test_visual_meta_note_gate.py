#!/usr/bin/env python3
"""test_visual_meta_note_gate.py — v5.5 V19 备注去过程化门禁回归。

覆盖：
1. 图注出现「本图无数值换算 / 文字均取自原文」等处理过程话术 ⇒ 判红；
2. 结论段（fig-insight）出现「把原文原句拆成可视化结构，便于与上下文对照理解」⇒ 判红；
3. 干净的业务结论 + 单位说明 ⇒ 通过；
4. 留空图注（hidden figcaption）⇒ 不误伤。
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from check_visual_diversity import audit_meta_notes  # noqa: E402


def _fig(cap: str, ins: str) -> str:
    return (
        '<figure class="figbox" data-visual-id="f1" data-visual-type="流程｜箭头串联步骤图示" '
        'data-visual-title="标题" data-visual-relation="关系关系关系关系" '
        'data-visual-source="原文" data-visual-design="箭头串联步骤图示">'
        f'<div class="fig-insight">{ins}</div>'
        f'<figcaption class="fig-note">{cap}</figcaption>'
        "</figure>"
    )


def test_meta_caption_flagged():
    issues, lines = audit_meta_notes(_fig("口径：本图无数值换算，文字均取自原文逐字片段。", "业务结论。"))
    assert issues and "V19" in issues[0]
    assert any("V19" in x for x in lines)


def test_meta_insight_flagged():
    issues, _ = audit_meta_notes(_fig("单位：元。", "把原文原句拆成可视化结构，便于与上下文对照理解。"))
    assert issues and "V19" in issues[0]


def test_provenance_caption_flagged():
    issues, _ = audit_meta_notes(_fig("口径：66.8 万人、1.4 万人、65.4 万人均为文中数值。", "业务结论。"))
    assert issues


def test_clean_passes():
    issues, lines = audit_meta_notes(_fig("单位：元；时间：2025 年 8 月至 2026 年 1 月", "人群推广前先算清投入产出账。"))
    assert not issues
    assert any("V19" in x and "OK" in x for x in lines)


def test_user_named_process_caption_flagged():
    # 2026-12-27 用户点名反例（v5.7）
    issues, _ = audit_meta_notes(_fig(
        "口径：数据时间范围为10月1日至10月31日；增长比例及降幅为正文披露的约数或确切值。",
        "业务结论。",
    ))
    assert issues and "V19" in issues[0]


def test_approx_wording_in_caption_flagged():
    # v5.7：caption 里的「约数 / 确切值」也属溯源口吻
    issues, _ = audit_meta_notes(_fig("金额单位为元；人数为约数。", "业务结论。"))
    assert issues and "V19" in issues[0]


def test_hidden_empty_caption_ok():
    html = (
        '<figure class="figbox" data-visual-id="f1" data-visual-type="流程｜箭头串联步骤图示" '
        'data-visual-title="标题" data-visual-relation="关系关系关系关系" '
        'data-visual-source="原文" data-visual-design="箭头串联步骤图示">'
        '<div class="fig-insight">业务结论。</div>'
        '<figcaption class="fig-note" hidden></figcaption>'
        "</figure>"
    )
    issues, lines = audit_meta_notes(html)
    assert not issues
    assert any("V19" in x and "OK" in x for x in lines)
