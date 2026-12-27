#!/usr/bin/env python3
"""test_timeline_layout.py — v5.7 时间线版式防重叠 / 时间词契约回归。

背景（2026-12-27 用户反馈）：final.html 图1（时间线，6 节点长文本）出现文字重叠。
修复：svg_timeline 按文本像素宽度自适应画布 + 折行；V20 对 SVG 文本 bbox 做
出画布 / 两两重叠判定；validate_spec 对 time / label 做长度与语义收口。
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import fig_layout_geom as G  # noqa: E402
import render_figures as rf  # noqa: E402
from check_visual_diversity import audit_layout_overflow  # noqa: E402


# 6 节点长文本（复现 v56 图1 的宽度压力，但 time/label 满足 v5.7 契约）
LONG_NODES = [
    {"time": "10 月 1 日至 10 月 31 日", "label": "新品牌冷启动与投放节奏"},
    {"time": "客户数下滑 37%", "label": "存量客户流失带来经营压力"},
    {"time": "11 月", "label": "旧有目标与考核口径的调整"},
    {"time": "近三年", "label": "方法在多个品牌上反复验证"},
    {"time": "12 月", "label": "AI 应用以提效为主而非给策略"},
    {"time": "2026 年", "label": "面向全店布局的系统打法"},
]


def _spec(nodes, caption="单位：%，时间：近一年"):
    return {
        "id": "t-1",
        "data-visual-id": "t-1",
        "data-visual-type": "时间线｜横向时间轴节点图",
        "data-visual-title": "关键节点",
        "data-visual-relation": "关键节点按时间顺序排列",
        "data-visual-source": "原文里的一句话",
        "title": "关键节点",
        "caption": caption,
        "insight": "关键节点勾出一条清晰的推进主线。",
        "data": {"nodes": nodes},
    }


# ---------------------------------------------------------------------------
# 几何模块
# ---------------------------------------------------------------------------

def test_wrap_by_px_keeps_lines_within_budget():
    fs = 15.0
    lines = G.wrap_by_px("一套方法在多个品牌上反复验证并沉淀成可复用打法", 120.0, fs)
    assert len(lines) >= 2
    assert "".join(lines) == "一套方法在多个品牌上反复验证并沉淀成可复用打法"
    for ln in lines:
        assert G.estimate_text_width(ln, fs) <= 120.0 + fs


def test_text_bbox_overlap_detection():
    b1 = G.text_bbox("测试文字", 100.0, 50.0, 15.0, "middle")
    b2 = G.text_bbox("测试文字", 300.0, 50.0, 15.0, "middle")
    assert not G.boxes_overlap(b1, b2)
    b3 = G.text_bbox("测试文字", 104.0, 50.0, 15.0, "middle")
    assert G.boxes_overlap(b1, b3)


# ---------------------------------------------------------------------------
# 渲染 + V20 审计
# ---------------------------------------------------------------------------

def test_long_timeline_renders_within_canvas_no_overlap():
    spec = _spec(LONG_NODES)
    assert rf.validate_spec(spec) == ""
    html = rf.render_figure(spec)
    assert "<svg" in html
    issues, lines = audit_layout_overflow(html)
    assert not issues, issues
    assert any("V20" in x and "OK" in x for x in lines)


def test_v20_catches_overlap_in_injected_svg():
    html = (
        '<figure class="figbox" data-visual-id="f1" data-visual-type="时间线｜横向时间轴节点图" '
        'data-visual-title="标题" data-visual-relation="关系关系关系关系" '
        'data-visual-source="原文" data-visual-design="横向时间轴节点图">'
        '<svg class="figsvg" viewBox="0 0 300 120" xmlns="http://www.w3.org/2000/svg">'
        '<text x="50" y="50" text-anchor="middle" font-size="15">重叠甲</text>'
        '<text x="55" y="50" text-anchor="middle" font-size="15">重叠乙</text>'
        "</svg></figure>"
    )
    issues, lines = audit_layout_overflow(html)
    assert issues and any("重叠" in x for x in issues)
    assert any("V20" in x and "FAIL" in x for x in lines)


def test_v20_catches_text_out_of_viewbox():
    html = (
        '<figure class="figbox" data-visual-id="f1" data-visual-type="时间线｜横向时间轴节点图" '
        'data-visual-title="标题" data-visual-relation="关系关系关系关系" '
        'data-visual-source="原文" data-visual-design="横向时间轴节点图">'
        '<svg class="figsvg" viewBox="0 0 100 60" xmlns="http://www.w3.org/2000/svg">'
        '<text x="95" y="30" text-anchor="middle" font-size="15">超出右边界的长文字</text>'
        "</svg></figure>"
    )
    issues, _ = audit_layout_overflow(html)
    assert issues and any("出画布" in x for x in issues)


# ---------------------------------------------------------------------------
# validate_spec 时间线契约
# ---------------------------------------------------------------------------

def test_validate_spec_rejects_sentence_like_time():
    bad_times = [
        "这个年度不算了",
        "方法论已持续实践几年",
        "AI当前的应用重点是提效，而非提供策略",
        "今天，我们释放一套有确定性的增长方法论",
        "标准是在过去一年同时运营这200个品牌",
    ]
    for t in bad_times:
        nodes = [
            {"time": t, "label": "正常标签"},
            {"time": "11 月", "label": "正常标签"},
            {"time": "12 月", "label": "正常标签"},
        ]
        err = rf.validate_spec(_spec(nodes))
        assert err, t
        assert "timeline node#1" in err, (t, err)


def test_validate_spec_rejects_too_many_nodes():
    nodes = [{"time": f"{i} 月", "label": "节点"} for i in range(1, 8)]
    err = rf.validate_spec(_spec(nodes))
    assert "3–6" in err


def test_validate_spec_rejects_long_label():
    nodes = [
        {"time": "10 月", "label": "这是一个明显超过十八个汉字的非常冗长的节点标签文字"},
        {"time": "11 月", "label": "正常"},
        {"time": "12 月", "label": "正常"},
    ]
    err = rf.validate_spec(_spec(nodes))
    assert "label 过长" in err
