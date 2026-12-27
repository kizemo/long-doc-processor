# -*- coding: utf-8 -*-
"""V20 回归：关系机制同中点边标签不得重叠（rc-05 夹具）+ 跨节点边走弧线。"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import render_figures as rf  # noqa: E402
import check_visual_diversity as cvd  # noqa: E402


def _fig_html(spec: dict) -> str:
    return (
        '<figure data-visual-id="t1" data-visual-type="关系机制">'
        + rf.svg_mechanism(spec)
        + "</figure>"
    )


def test_mechanism_shared_midpoint_labels_no_overlap():
    spec = {
        "title": "竞争密度决定供给边界",
        "data": {
            "nodes": [
                {"id": "a", "label": "需求覆盖度"},
                {"id": "b", "label": "库存与周转约束"},
                {"id": "c", "label": "供给扩张"},
                {"id": "d", "label": "竞争密度"},
            ],
            "edges": [
                ["a", "c", "决定"],
                ["b", "c", "约束"],
                ["d", "c", "影响"],
                ["a", "d", "需要研究"],
            ],
        },
    }
    html = _fig_html(spec)
    issues, lines = cvd.audit_layout_overflow(html)
    assert not issues, issues
    assert any("1 figure" in ln for ln in lines)
    # a→d 是跨节点边：应走 Q 弧线，而不是穿过中间节点的直线
    assert 'Q' in html and "需要研究" in html and "约束" in html
