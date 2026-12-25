#!/usr/bin/env python3
"""test_figure_error_gates.py — v4.33 P1/P2：图元错误清单（V7–V11）与图元密度（R9）回归。

覆盖三件事：
1. V7–V11 五条图元断言**逐条能命中**（数值 / 关系 / 归属 / 标题图注 / 单位口径），
   且干净的图元**零误判**（宁缺毋滥）；
2. 图元错误**不改正文结论**（`verify_all.py` 的 PASS/FAIL 与退出码不被图元问题带偏），
   但错误清单里必须带 **figure#N + id + type + 溯源串 + 正文行号**（跨门禁溯源锚点）；
3. R9（每个 module ≥1 图元）与 R2 **独立判定**。

红线：溯源逐字 / 不伪造关系 / 宁缺毋滥 —— V7–V11 只收紧、不放宽既有判定。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_recap as cr  # noqa: E402
import check_visual_diversity as cvd  # noqa: E402
import verify_all as va  # noqa: E402


def figure(
    type: str = "切换",
    fid: str = "f1",
    title: str = "标题",
    relation: str = "A|B",
    source: str = "溯源",
    body: str = "",
    note: str = "图注",
) -> str:
    """造一个带齐 5 个 data-visual-* 属性 + figcaption 的图元。"""
    return (
        f'<figure class="figbox" data-visual-id="{fid}" data-visual-type="{type}" '
        f'data-visual-title="{title}" data-visual-relation="{relation}" '
        f'data-visual-source="{source}">{body}'
        f"<figcaption>{note}</figcaption></figure>"
    )


# ---------------------------------------------------------------------------
# V7–V11 逐条命中
# ---------------------------------------------------------------------------


def test_v7_flags_number_not_in_origin() -> None:
    origin = "累计融资 26.7 亿。"
    text = figure(title="累计融资 99.9 亿", source="累计融资")
    issues = cvd.audit_figures(text, origin)
    assert len(issues) == 1
    assert issues[0]["rules"] == ["V7"]
    assert "99.9" in issues[0]["reasons"][0]


def test_v8_flags_label_without_basis() -> None:
    origin = "巡检流程：先做人工巡检，再做事后抢修。"
    body = (
        '<ol class="fig-steps">'
        '<li><span class="st">采集温度</span><span class="sd">说明</span></li>'
        '<li><span class="st">采集振动</span><span class="sd">说明</span></li>'
        "</ol>"
    )
    text = figure(
        type="步骤卡",
        title="巡检流程",
        relation="步骤一|步骤二",
        source="巡检流程",
        body=body,
    )
    issues = cvd.audit_figures(text, origin)
    assert len(issues) == 1
    assert issues[0]["rules"] == ["V8"]
    assert "采集温度" in issues[0]["reasons"][0]


def test_v9_flags_attribution_without_basis() -> None:
    origin = "融资额的三级跳，对应客户结构的转变。"
    body = '<div class="qt">这句话很重要。</div><div class="at">— 王振</div>'
    text = figure(
        type="叙事块",
        title="洞察",
        relation="融资|客户",
        source="融资额的三级跳",
        body=body,
    )
    issues = cvd.audit_figures(text, origin)
    assert len(issues) == 1
    assert issues[0]["rules"] == ["V9"]
    assert "王振" in issues[0]["reasons"][0]


def test_v10_flags_caption_count_conflict() -> None:
    origin = "对照共 3 项：甲、乙、丙、丁。"
    body = (
        '<div class="fig-two">'
        '<div class="side"><span class="it">甲</span><span class="it">乙</span></div>'
        '<div class="side"><span class="it">丙</span><span class="it">丁</span></div>'
        "</div>"
    )
    text = figure(
        type="对照",
        title="共 3 项对照",
        relation="传统|新做法",
        source="对照共 3 项",
        body=body,
    )
    issues = cvd.audit_figures(text, origin)
    assert len(issues) == 1
    assert issues[0]["rules"] == ["V10"]
    assert "3" in issues[0]["reasons"][0]


def test_v11_flags_unit_mismatch() -> None:
    origin = "本轮融资 3.2 亿元。"
    text = figure(
        title="累计融资 3.2 万元",
        relation="融资|金额",
        source="本轮融资 3.2 亿元",
    )
    issues = cvd.audit_figures(text, origin)
    assert len(issues) == 1
    assert issues[0]["rules"] == ["V11"]
    assert "万" in issues[0]["reasons"][0]


def test_clean_figure_has_no_issue() -> None:
    """宁缺毋滥：每个断言都有原文依据的图元**零命中**。"""
    origin = "累计融资 3.2 亿元。巡检分两步：采集温度、采集振动。"
    body = (
        '<ol class="fig-steps">'
        '<li><span class="st">采集温度</span><span class="sd">说明</span></li>'
        '<li><span class="st">采集振动</span><span class="sd">说明</span></li>'
        "</ol>"
    )
    text = figure(
        type="步骤卡",
        title="巡检两步",
        relation="步骤一|步骤二",
        source="巡检分两步",
        body=body,
    )
    assert cvd.audit_figures(text, origin) == []


# ---------------------------------------------------------------------------
# 图元门禁 CLI：零图元不产生新失败；错误清单独立成段
# ---------------------------------------------------------------------------


def test_no_figure_block_is_ok(tmp_path: Path, capsys) -> None:
    md = tmp_path / "plain.md"
    md.write_text("# 标题\n\n正文。\n", encoding="utf-8")
    assert cvd.main(["check_visual_diversity.py", str(md)]) == 0
    assert "no figure blocks found" in capsys.readouterr().out


def test_report_has_figure_error_section(tmp_path: Path) -> None:
    origin = tmp_path / "origin.md"
    origin.write_text("累计融资 26.7 亿。\n", encoding="utf-8")
    md = tmp_path / "fig.md"
    md.write_text(figure(title="累计融资 99.9 亿", source="累计融资") + "\n", encoding="utf-8")
    rep = tmp_path / "rep.md"

    rc = cvd.main(
        [
            "check_visual_diversity.py",
            str(md),
            "--source",
            str(origin),
            "--report",
            str(rep),
        ]
    )
    assert rc == 1
    text = rep.read_text(encoding="utf-8")
    assert "## 图元错误清单（V7–V12）" in text
    assert "命中 V7" in text


# ---------------------------------------------------------------------------
# P1-1 门禁解耦：图元错误不改正文结论，但必须留下跨门禁溯源锚点
# ---------------------------------------------------------------------------


def test_verify_all_collects_figure_errors_with_origin_line(tmp_path: Path) -> None:
    md = tmp_path / "fig.md"
    md.write_text(
        "# 标题\n\n累计融资 26.7 亿。\n\n" + figure(title="累计融资 99.9 亿", source="累计融资") + "\n",
        encoding="utf-8",
    )
    issues = va.collect_figure_errors(md)
    assert len(issues) == 1
    issue = issues[0]
    assert issue["index"] == 1
    assert issue["id"] == "f1"
    assert issue["type"] == "切换"
    assert "V7" in issue["rules"]
    assert issue["origin_line"] == 3


def test_verify_all_figure_errors_do_not_change_body_verdict(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    md = tmp_path / "fig.md"
    md.write_text(
        "# 标题\n\n累计融资 26.7 亿。\n\n" + figure(title="累计融资 99.9 亿", source="累计融资") + "\n",
        encoding="utf-8",
    )
    # 只留正文规则（全部通过）⇒ 正文结论必须是 PASS，图元错误另列清单
    monkeypatch.setattr(va, "verify_file", lambda p: [])
    monkeypatch.setattr(sys, "argv", ["verify_all.py", str(md)])

    rc = va.main()
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "=== 图元错误清单（图元问题不计入正文结论）===" in out
    assert "命中 V7" in out
    assert "正文L3" in out


# ---------------------------------------------------------------------------
# P2-1 R9：每个 module ≥1 图元（与 R2 独立）
# ---------------------------------------------------------------------------

_RECAP_HEAD = """<html><body>
<div class="hero"><div class="kicker">k</div><h1 id="t">t</h1><p class="lede">l</p></div>
<div class="toc"><ul><li><a href="#m1">x</a></li></ul></div>
<h2 class="part" id="p"><span class="part-no">PART A</span></h2>
"""

_FIG = (
    '<figure class="figbox" data-visual-id="f1" data-visual-type="对照" '
    'data-visual-title="t" data-visual-relation="A|B" data-visual-source="s">'
    "<figcaption>n</figcaption></figure>"
)

RECAP_R9_FAIL = (
    _RECAP_HEAD
    + '<h3 class="module" id="m1">m1</h3>\n'
    + _FIG
    + '\n<h3 class="module" id="m2">m2</h3>\n<p>正文</p>\n</body></html>\n'
)

RECAP_R9_OK = (
    _RECAP_HEAD
    + '<h3 class="module" id="m1">m1</h3>\n'
    + _FIG
    + '\n<h3 class="module" id="m2">m2</h3>\n'
    + _FIG.replace('data-visual-id="f1"', 'data-visual-id="f2"')
    + "\n</body></html>\n"
)


def run_recap(tmp_path: Path, html_text: str):
    html = tmp_path / "recap.html"
    html.write_text(html_text, encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "check_recap.py"), str(html)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(REPO),
    )


def test_r9_flags_module_without_figure(tmp_path: Path) -> None:
    r = run_recap(tmp_path, RECAP_R9_FAIL)
    assert r.returncode == 1
    assert "R9: modules without any figure: module#2" in r.stdout


def test_r9_is_independent_from_r2(tmp_path: Path) -> None:
    """两个 module 都有图元但图元类型单一 ⇒ R2 判红、R9 判绿（互不影响）。"""
    r = run_recap(tmp_path, RECAP_R9_OK)
    assert "[OK] R9 figure density: OK (2/2 modules have a figure)" in r.stdout
    assert "[FAIL] R2" in r.stdout
    assert r.returncode == 1


def test_r9_not_reported_without_modules(tmp_path: Path) -> None:
    """没有 module 时 R9 跳过（不与 R7 重复报）。"""
    html = tmp_path / "flat.html"
    html.write_text("<html><body><p>正文</p></body></html>", encoding="utf-8")
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_recap.py"), str(html)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(REPO),
    )
    assert "R9" not in r.stdout
