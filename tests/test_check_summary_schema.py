#!/usr/bin/env python3
"""test_check_summary_schema.py — 总结 schema 结构门禁（S1–S6）回归。

覆盖：
1. 九段完整夹具（流程 + 账本铭牌 + 叙事块 + 分支卡）⇒ 全 PASS、退出 0；
2. 缺流程图 ⇒ S2 第 4 段 FAIL；
3. 缺指标卡 + 合法 waiver ⇒ WAIVED 且退出 0；
4. waiver 空理由 / 超过 2 条 ⇒ FAIL；
5. 图元内数字非逐字（篡改值）⇒ S5 联动既有门禁 FAIL；
6. 单一图元族占比 > 60% ⇒ S4 FAIL；
7. 未传 `--summary-schema` ⇒ 报告首行 SKIPPED、退出 0。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"

ORIGIN = """先测小预算，再盯关键指标，最后决定去留。

单日消耗控制在 5 元/天，测试周期为 7 天，留存率门槛为 3%。

达到阈值就保留，低于阈值就关闭。

三项门槛共同构成是否继续投放的判断依据。
"""

SKELETON = """> 投放复盘 · 实录整理

# 投放复盘：三步测试与阈值去留

用三步测试把投放决策变成可执行的阈值判断。

<!-- chips: 总路径 | 关键指标 | 去留判定 -->

## PART A · 测试与判定

### 投放总路径

先按执行顺序推进投放测试，每一步只回答一个问题。

> [!quote] 先测小预算，再盯关键指标，最后决定去留。

### 关键指标门槛

把单日消耗、测试周期与留存率门槛写成可核对的数值。

> [!quote] 单日消耗控制在 5 元/天，测试周期为 7 天，留存率门槛为 3%。

三项门槛共同构成是否继续投放的判断依据。

### 阈值去留

测试期满按阈值决定保留或关闭。

> [!quote] 达到阈值就保留，低于阈值就关闭。

> [!insight] 阈值判定把去留决策前置成一条明确规则。

> [!note] 本复盘只保留可逐字溯源的判断依据，不补充原文没有的数据。
"""

# 九段夹具的 9 条逐段清单（用于断言）
SEGMENTS = [
    (1, "分类"), (2, "标题"), (3, "总述"),
    (4, "流程图"), (5, "分节要点"), (6, "指标卡"),
    (7, "判定分支"), (8, "洞察"), (9, "收束"),
]

FIGURES = [
    {
        "id": "fig-flow",
        "type": "流程｜顺序总览",
        "title": "投放总路径",
        "relation": "按执行先后把测试拆成可逐段检查的推进顺序",
        "source": "先测小预算，再盯关键指标，最后决定去留。",
        "caption": "按执行先后排列",
        "insight": "每一个环节只回答一个问题，前一步结论决定下一步是否继续。",
        "anchor": "### 投放总路径",
        "data": {
            "steps": [
                {"label": "先测小预算", "hint": "先测"},
                {"label": "再盯关键指标", "hint": "关键指标"},
                {"label": "最后决定去留", "hint": "决定去留"},
            ]
        },
    },
    {
        "id": "fig-ledger",
        "type": "账本铭牌｜单值口径",
        "title": "关键指标门槛",
        "relation": "单日消耗与测试周期共同约束投放规模，留存率决定门槛",
        "source": "单日消耗控制在 5 元/天，测试周期为 7 天，留存率门槛为 3%。",
        "caption": "单位：元/天、天、%",
        "insight": "三个数值共同构成是否继续投放的量化门槛。",
        "anchor": "### 关键指标门槛",
        "data": {
            "plaques": [
                {"value": "5 元/天", "label": "单日消耗"},
                {"value": "7 天", "label": "测试周期"},
                {"value": "3%", "label": "留存率门槛"},
            ]
        },
    },
    {
        "id": "fig-narrative",
        "type": "叙事块｜原文引述",
        "title": "判断依据",
        "relation": "把分散指标收束成统一判断，支撑是否继续投入",
        "source": "三项门槛共同构成是否继续投放的判断依据。",
        "caption": "判断依据",
        "insight": "这句话把门槛与去留直接绑定。",
        "anchor": "三项门槛共同构成是否继续投放的判断依据。",
        "data": {"quote": "三项门槛共同构成是否继续投放的判断依据。"},
    },
    {
        "id": "fig-branch",
        "type": "分支卡｜对照分支",
        "title": "阈值去留判定",
        "relation": "按阈值达标与否分成保留与关闭两条互斥路径",
        "source": "达到阈值就保留，低于阈值就关闭。",
        "caption": "以测试期满后的阈值达标情况判定去留",
        "insight": "两条路径互斥，测试期满当天就能判定，不必等到下一轮。",
        "anchor": "### 阈值去留",
        "data": {
            "cards": [
                {
                    "title": "达到阈值就保留",
                    "desc": "测试期满达标就继续投放",
                    "tag": "保留",
                    "tone": "ok",
                },
                {
                    "title": "低于阈值就关闭",
                    "desc": "测试期满未达标就直接关闭",
                    "tag": "关闭",
                    "tone": "no",
                },
            ]
        },
    },
]


def run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(REPO),
    )


def build(tmp_path: Path, figures: list[dict] | None = None,
          waiver: str = "") -> tuple[Path, Path, Path]:
    """落盘 origin/skeleton/spec → 渲染插图 → 转 recap HTML。"""
    origin = tmp_path / "origin.md"
    origin.write_text(ORIGIN, encoding="utf-8", newline="\n")
    skel_text = SKELETON
    if waiver:
        anchor_line = "用三步测试把投放决策变成可执行的阈值判断。"
        skel_text = skel_text.replace(anchor_line, anchor_line + "\n\n" + waiver, 1)
    skel = tmp_path / "recap.md"
    skel.write_text(skel_text, encoding="utf-8", newline="\n")
    items = FIGURES if figures is None else figures
    spec = tmp_path / "spec.json"
    spec.write_text(
        json.dumps({"figures": items}, ensure_ascii=False, indent=2),
        encoding="utf-8",
        newline="\n",
    )
    fig_md = tmp_path / "recap_fig.md"
    render_rep = tmp_path / "render_report.md"
    r = run(
        "render_figures.py", str(skel), str(fig_md),
        "--spec", str(spec), "--replace", "--report", str(render_rep),
    )
    assert r.returncode == 0, r.stdout + r.stderr
    # 所有 spec 图都必须落盘，否则夹具失效
    placed = fig_md.read_text(encoding="utf-8").count("<figure")
    assert placed == len(items), (
        f"图元落盘数 {placed} != spec 数 {len(items)}；"
        + (render_rep.read_text(encoding="utf-8") if render_rep.exists() else "")
    )
    html = tmp_path / "recap.html"
    r = run("markdown_to_html.py", str(fig_md), str(html), "--recap")
    assert r.returncode == 0, r.stdout + r.stderr
    return origin, skel, html


def check(html: Path, origin: Path, skel: Path, report: Path) -> subprocess.CompletedProcess:
    return run(
        "check_summary_schema.py", str(html),
        "--source", str(origin), "--input-md", str(skel),
        "--report", str(report), "--summary-schema",
    )


def read_report(report: Path) -> str:
    assert report.exists(), "报告未落盘"
    return report.read_text(encoding="utf-8")


def test_full_nine_sections_pass(tmp_path: Path) -> None:
    origin, skel, html = build(tmp_path)
    report = tmp_path / "schema_report.md"
    r = check(html, origin, skel, report)
    text = read_report(report)
    assert r.returncode == 0, r.stdout + r.stderr + "\n" + text
    assert text.splitlines()[0] == "summary schema: ENABLED"
    for num, name in SEGMENTS:
        assert f"- [PASS] {num} {name}" in text, f"缺少 PASS {num} {name}：\n{text}"
    assert "- FAIL" not in text.split("## 结论", 1)[-1], text


def test_missing_flow_fails(tmp_path: Path) -> None:
    figures = [f for f in FIGURES if f["id"] != "fig-flow"]
    origin, skel, html = build(tmp_path, figures)
    report = tmp_path / "schema_report.md"
    r = check(html, origin, skel, report)
    text = read_report(report)
    assert r.returncode != 0, text
    assert "- [FAIL] 4 流程图" in text, text


def test_missing_ledger_with_valid_waiver_passes(tmp_path: Path) -> None:
    figures = [f for f in FIGURES if f["id"] != "fig-ledger"]
    waiver = "<!-- schema-waiver: 6 指标卡 | 原文没有三项可逐字溯源的指标 -->"
    origin, skel, html = build(tmp_path, figures, waiver)
    report = tmp_path / "schema_report.md"
    r = check(html, origin, skel, report)
    text = read_report(report)
    assert r.returncode == 0, r.stdout + r.stderr + "\n" + text
    assert "- [WAIVED] 6 指标卡" in text, text
    assert "waiver：原文没有三项可逐字溯源的指标" in text, text


def test_waiver_empty_reason_fails(tmp_path: Path) -> None:
    figures = [f for f in FIGURES if f["id"] != "fig-ledger"]
    waiver = "<!-- schema-waiver: 6 指标卡 |  -->"
    origin, skel, html = build(tmp_path, figures, waiver)
    report = tmp_path / "schema_report.md"
    r = check(html, origin, skel, report)
    text = read_report(report)
    assert r.returncode != 0, text
    assert "waiver 理由为空" in text, text


def test_waiver_over_limit_fails(tmp_path: Path) -> None:
    waiver = "\n\n".join([
        "<!-- schema-waiver: 6 指标卡 | 原文没有可逐字溯源的指标 -->",
        "<!-- schema-waiver: 7 判定分支 | 原文没有可逐字溯源的判定条件 -->",
        "<!-- schema-waiver: 8 洞察 | 原文没有可逐字溯源的洞察 -->",
    ])
    origin, skel, html = build(tmp_path, waiver=waiver)
    report = tmp_path / "schema_report.md"
    r = check(html, origin, skel, report)
    text = read_report(report)
    assert r.returncode != 0, text
    assert "waiver 超过上限" in text, text


def test_tampered_number_fails_via_s5(tmp_path: Path) -> None:
    origin, skel, html = build(tmp_path)
    raw = html.read_text(encoding="utf-8")
    needle = '<div class="v">5 元/天</div>'
    assert needle in raw, "夹具 html 里找不到账本铭牌数值节点"
    html.write_text(
        raw.replace(needle, '<div class="v">9 元/天</div>', 1),
        encoding="utf-8",
        newline="\n",
    )
    report = tmp_path / "schema_report.md"
    r = check(html, origin, skel, report)
    text = read_report(report)
    assert r.returncode != 0, text
    assert "S5 逐字溯源联动" in text and "- [FAIL] S5" in text, text
    assert "check_visual_diversity.py FAIL" in text, text


def test_single_family_ratio_over_limit_fails(tmp_path: Path) -> None:
    origin, skel, html = build(tmp_path)
    raw = html.read_text(encoding="utf-8")
    m = re.search(r'<figure\b[^>]*data-visual-id="fig-flow".*?</figure>', raw, re.S)
    assert m, "夹具 html 里找不到流程图元"
    flow = m.group(0)
    copies = []
    for i, suffix in enumerate(["其二", "其三", "其四", "其五"], start=2):
        dup = flow.replace('data-visual-id="fig-flow"', f'data-visual-id="fig-flow-{i}"')
        dup = dup.replace("流程｜顺序总览", f"流程｜顺序总览{suffix}")
        dup = dup.replace('data-visual-design="顺序总览"', f'data-visual-design="顺序总览{suffix}"')
        copies.append(dup)
    assert raw.count("<figure") == 4
    html.write_text(
        raw.replace(flow, flow + "".join(copies), 1),
        encoding="utf-8",
        newline="\n",
    )
    report = tmp_path / "schema_report.md"
    r = check(html, origin, skel, report)
    text = read_report(report)
    assert r.returncode != 0, text
    assert "- [FAIL] S4" in text, text
    assert "单一图元族占比超过 60%" in text, text


def test_disabled_without_flag_is_skipped(tmp_path: Path) -> None:
    origin, skel, html = build(tmp_path)
    report = tmp_path / "skipped_report.md"
    r = run(
        "check_summary_schema.py", str(html),
        "--source", str(origin), "--input-md", str(skel),
        "--report", str(report),
    )
    assert r.returncode == 0, r.stdout + r.stderr
    text = read_report(report)
    assert text.splitlines()[0] == "summary schema: SKIPPED", text
    assert "summary schema: SKIPPED" in r.stdout, r.stdout + r.stderr


def test_missing_input_file_returns_2(tmp_path: Path) -> None:
    r = run("check_summary_schema.py", str(tmp_path / "nope.html"), "--summary-schema")
    assert r.returncode == 2, r.stdout + r.stderr
