#!/usr/bin/env python3
"""test_figure_depth_gates.py — v5.1 P9 门禁侧：V13–V17 与 R3 逐段溯源回归。

覆盖：
1. **V13 形态说明一致** —— type 的「｜」尾串 == data-visual-design 才通过；
   两者不一致 / type 缺「｜」⇒ 判红；
2. **V14 关系句质量** —— relation 为空 / <8 字 / 是图内标签的拼接 ⇒ 判红；
   真关系句（有结论、有实词）⇒ 放行；
3. **V15 深提炼双段** —— 量化族图注缺口径词 ⇒ 判红；缺 <div class="fig-insight">
   ⇒ 判红；两段齐备 ⇒ 放行；
4. **V16 token 层完整** —— figure 块内的 style / svg fill 里的硬编码色值 ⇒ 判红；
   页面级 CSS 不在扫描范围（不判）；
5. **V17 溯源逐段** —— 整串命中 ⇒ 通过；整串不中但每段逐字命中 ⇒ 通过；
   任一段不命中 ⇒ 判红；
6. **迁移原则** —— 老图元（data-visual-design 为空）不受 V13–V16 约束；
7. **R3 逐段口径** —— recap 的 R3 与 V2/V17 同口径（整串优先、否则逐段），
   仍然要求逐字有据（不放宽为「非空即过」）；
8. **分析性段落不参与逐字扫描** —— fig-insight / fig-note 里的数字不判 V7。

红线：溯源逐字 · 不伪造关系 · 宁缺毋滥 —— V13–V17 只收紧、不放宽既有判定。
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_recap as cr  # noqa: E402
import check_visual_diversity as cvd  # noqa: E402


def figure(
    vtype: str = "时间线",
    fid: str = "f1",
    title: str = "标题",
    relation: str = "先完成单一动作之后，再生成可复用提示词，形成闭环",
    source: str = "溯源",
    design: str | None = None,
    body: str = "",
    note: str = "口径：2026 年，单位亿元。",
) -> str:
    """造一个带齐 5 个 data-visual-* 属性 + figcaption 的图元。

    design=None ⇒ 老图元（无 data-visual-design ⇒ 不受 V13–V16 约束）。
    """
    attrs = (
        f'data-visual-id="{fid}" data-visual-type="{vtype}" '
        f'data-visual-title="{title}" data-visual-relation="{relation}" '
        f'data-visual-source="{source}"'
    )
    if design is not None:
        attrs += f' data-visual-design="{design}"'
    return (
        f'<figure class="figbox" {attrs}>{body}'
        f'<figcaption class="fig-note">{note}</figcaption></figure>'
    )


def rules_of(text: str, origin: str | None = None) -> set[str]:
    """返回该图元命中的规则集合（多图元时取并集）。"""
    out: set[str] = set()
    for issue in cvd.audit_figures(text, origin):
        out |= set(issue["rules"])
    return out


INSIGHT = '<div class="fig-insight">这条链路决定了增长的斜率。</div>'
STEPS_BODY = (
    '<ol class="fig-steps">'
    '<li><span class="st">先完成单一动作</span><span class="sd">说明</span></li>'
    '<li><span class="st">生成可复用提示词</span><span class="sd">说明</span></li>'
    "</ol>"
)


# ---------------------------------------------------------------------------
# V13 · 形态说明一致
# ---------------------------------------------------------------------------


def test_v13_passes_when_design_matches_type_tail() -> None:
    text = figure(vtype="时间线｜竖排里程碑加橙点", design="竖排里程碑加橙点")
    assert "V13" not in rules_of(text)


def test_v13_flags_design_mismatch_with_type_tail() -> None:
    text = figure(vtype="时间线｜竖排里程碑加橙点", design="横向刻度")
    assert "V13" in rules_of(text)


def test_v13_flags_type_without_separator() -> None:
    text = figure(vtype="时间线", design="竖排里程碑加橙点")
    assert "V13" in rules_of(text)


def test_v13_ignores_old_figure_without_design() -> None:
    text = figure(vtype="时间线", design=None)
    assert "V13" not in rules_of(text)


# ---------------------------------------------------------------------------
# V14 · 关系句质量
# ---------------------------------------------------------------------------


def test_v14_flags_relation_that_is_label_echo() -> None:
    """现状写法：「 / 」.join(标签) ⇒ 标签复述，不是关系句。"""
    text = figure(
        vtype="步骤卡｜编号步骤加序号",
        design="编号步骤加序号",
        relation="先完成单一动作 / 生成可复用提示词",
        body=STEPS_BODY,
    )
    assert "V14" in rules_of(text)


def test_v14_flags_empty_relation() -> None:
    text = figure(vtype="步骤卡｜编号步骤加序号", design="编号步骤加序号", relation="")
    assert "V14" in rules_of(text)


def test_v14_flags_too_short_relation() -> None:
    text = figure(vtype="步骤卡｜编号步骤加序号", design="编号步骤加序号", relation="先完成")
    assert "V14" in rules_of(text)


def test_v14_allows_real_relation_sentence() -> None:
    text = figure(
        vtype="步骤卡｜编号步骤加序号",
        design="编号步骤加序号",
        relation="先完成单一动作之后，再生成可复用提示词，形成闭环",
        body=STEPS_BODY,
    )
    assert "V14" not in rules_of(text)


def test_v14_ignores_old_figure_without_design() -> None:
    text = figure(vtype="步骤卡", relation="先完成单一动作 / 生成可复用提示词", body=STEPS_BODY)
    assert "V14" not in rules_of(text)


# ---------------------------------------------------------------------------
# V15 · 深提炼双段（口径段 + 结论段）
# ---------------------------------------------------------------------------


def test_v15_flags_quant_family_without_scope_word() -> None:
    text = figure(
        vtype="实比柱｜左侧刻度加橙点",
        design="左侧刻度加橙点",
        note="三个柱子的对比",
        body=INSIGHT,
    )
    assert "V15" in rules_of(text)


def test_v15_flags_missing_insight_block() -> None:
    text = figure(vtype="时间线｜竖排里程碑加橙点", design="竖排里程碑加橙点")
    assert "V15" in rules_of(text)


def test_v15_flags_empty_insight_text() -> None:
    text = figure(
        vtype="时间线｜竖排里程碑加橙点",
        design="竖排里程碑加橙点",
        body='<div class="fig-insight"></div>',
    )
    assert "V15" in rules_of(text)


def test_v15_passes_when_caption_and_insight_both_present() -> None:
    text = figure(
        vtype="实比柱｜左侧刻度加橙点",
        design="左侧刻度加橙点",
        note="口径：2026 年，单位亿元。",
        body=INSIGHT,
    )
    assert rules_of(text) == set()


def test_v15_ignores_old_figure_without_design() -> None:
    text = figure(vtype="实比柱", note="三个柱子的对比")
    assert "V15" not in rules_of(text)


def test_v15_recap_allows_missing_insight_block() -> None:
    text = figure(vtype="时间线｜竖排里程碑加橙点", design="竖排里程碑加橙点")
    out = cvd.audit_figures(text, None, recap=True)
    assert all("V15" not in issue["rules"] for issue in out)


def test_v15_recap_still_requires_quant_caption() -> None:
    text = figure(
        vtype="实比柱｜左侧刻度加橙点",
        design="左侧刻度加橙点",
        note="三个柱子的对比",
    )
    out = cvd.audit_figures(text, None, recap=True)
    assert any("V15" in issue["rules"] for issue in out)


# ---------------------------------------------------------------------------
# V16 · token 层完整
# ---------------------------------------------------------------------------


def test_v16_flags_hardcoded_hex_in_inline_style() -> None:
    text = figure(
        vtype="时间线｜竖排里程碑加橙点",
        design="竖排里程碑加橙点",
        body=INSIGHT + '<div class="fig-box" style="background:#1a4480">x</div>',
    )
    assert "V16" in rules_of(text)


def test_v16_flags_hardcoded_hex_in_svg_fill() -> None:
    text = figure(
        vtype="时间线｜竖排里程碑加橙点",
        design="竖排里程碑加橙点",
        body=INSIGHT + '<svg viewBox="0 0 10 10"><rect width="4" height="4" fill="#f4f8fd"/></svg>',
    )
    assert "V16" in rules_of(text)


def test_v16_allows_css_variable_colors() -> None:
    text = figure(
        vtype="时间线｜竖排里程碑加橙点",
        design="竖排里程碑加橙点",
        body=INSIGHT + '<svg viewBox="0 0 10 10"><rect width="4" height="4" fill="var(--ldp-accent)"/></svg>',
    )
    assert "V16" not in rules_of(text)


def test_v16_does_not_scan_page_level_css() -> None:
    """页面级 CSS 不在扫描范围（只在 figure 块内扫）。"""
    page = (
        "<style>.fig-box{background:#1a4480}</style>\n"
        + figure(vtype="时间线｜竖排里程碑加橙点", design="竖排里程碑加橙点", body=INSIGHT)
    )
    assert "V16" not in rules_of(page)


def test_v16_ignores_old_figure_without_design() -> None:
    text = figure(
        vtype="时间线",
        body='<svg viewBox="0 0 10 10"><rect width="4" height="4" fill="#f4f8fd"/></svg>',
    )
    assert "V16" not in rules_of(text)


# ---------------------------------------------------------------------------
# V17 · 溯源逐段（整串优先 → 否则逐段）
# ---------------------------------------------------------------------------

ORIGIN = "先完成单一动作，通过页面引导点击完成任务，生成可复用提示词或独立技能。\n"


def test_v17_passes_when_whole_source_is_verbatim() -> None:
    text = figure(source="先完成单一动作")
    assert "V17" not in rules_of(text, ORIGIN)
    assert "V2" not in rules_of(text, ORIGIN)


def test_v17_passes_when_every_segment_is_verbatim() -> None:
    text = figure(source="先完成单一动作 / 生成可复用提示词")
    rules = rules_of(text, ORIGIN)
    assert "V17" not in rules
    assert "V2" not in rules


def test_v17_flags_when_one_segment_is_missing() -> None:
    text = figure(source="先完成单一动作 / 凭空写的一句话")
    rules = rules_of(text, ORIGIN)
    assert "V17" in rules
    assert "V2" in rules


def test_v17_keeps_whole_string_priority_when_origin_contains_slash() -> None:
    """原文本身含「 / 」时不得误拆 —— 整串命中即通过。"""
    origin = "甲 / 乙 出现在原文里。"
    text = figure(source="甲 / 乙")
    assert "V17" not in rules_of(text, origin)
    assert "V2" not in rules_of(text, origin)


# ---------------------------------------------------------------------------
# 迁移原则：老图元不受新契约约束
# ---------------------------------------------------------------------------


def test_old_figure_is_not_judged_by_v13_v16() -> None:
    """老图元（design 为空）：形态不一致 / 标签复述 / 无 insight / 硬编码色值 ⇒ 全部不判。"""
    text = figure(
        vtype="步骤卡",
        relation="先完成单一动作 / 生成可复用提示词",
        body=STEPS_BODY + '<svg viewBox="0 0 10 10"><rect fill="#1a4480"/></svg>',
    )
    assert rules_of(text) == set()


# ---------------------------------------------------------------------------
# 分析性段落不参与逐字扫描（fig-insight / fig-note）
# ---------------------------------------------------------------------------


def test_insight_text_is_not_verbatim_scanned() -> None:
    """结论段里的数字不判 V7（图注 / 结论段是分析性散文）。"""
    text = figure(
        vtype="步骤卡｜编号步骤加序号",
        design="编号步骤加序号",
        source="先完成单一动作",
        body=STEPS_BODY + '<div class="fig-insight">规模从 99.9 亿增长到 120 亿。</div>',
    )
    assert "V7" not in rules_of(text, ORIGIN)


def test_body_text_is_still_verbatim_scanned() -> None:
    """图元本体里的数字仍然判 V7（跳过范围必须精确）。"""
    text = figure(
        vtype="步骤卡｜编号步骤加序号",
        design="编号步骤加序号",
        source="先完成单一动作",
        body=STEPS_BODY.replace(
            "<span class=\"sd\">说明</span></li>",
            "<span class=\"sd\">99.9 亿</span></li>",
            1,
        ),
    )
    assert "V7" in rules_of(text, ORIGIN)


# ---------------------------------------------------------------------------
# R3 · recap 侧逐段口径（与 V2 / V17 同源）
# ---------------------------------------------------------------------------


def _run_recap(tmp_path: Path, source: str, origin: str) -> str:
    html = tmp_path / "recap.html"
    html.write_text(figure(source=source), encoding="utf-8")
    src = tmp_path / "origin.md"
    src.write_text(origin, encoding="utf-8")
    import contextlib
    import io

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cr.main(["check_recap.py", str(html), "--source", str(src)])
    return buf.getvalue()


def test_r3_accepts_segmented_source(tmp_path: Path) -> None:
    out = _run_recap(tmp_path, "先完成单一动作 / 生成可复用提示词", ORIGIN)
    assert "R3 source traceability: OK" in out


def test_r3_rejects_source_with_missing_segment(tmp_path: Path) -> None:
    out = _run_recap(tmp_path, "先完成单一动作 / 凭空写的一句话", ORIGIN)
    assert "R3: source traceability" in out


def test_r3_rejects_non_verbatim_source(tmp_path: Path) -> None:
    """不得放宽为「非空即过」：非空但无据 ⇒ 判红。"""
    out = _run_recap(tmp_path, "凭空写的一句话", ORIGIN)
    assert "R3: source traceability" in out


# ---------------------------------------------------------------------------
# 报告段：新增 V7–V17 图元错误清单
# ---------------------------------------------------------------------------


def test_report_has_v21_figure_error_section(tmp_path: Path) -> None:
    md = tmp_path / "fig.md"
    md.write_text(
        figure(vtype="时间线", design="竖排里程碑加橙点", body="") + "\n",
        encoding="utf-8",
    )
    rep = tmp_path / "rep.md"
    rc = cvd.main(["check_visual_diversity.py", str(md), "--report", str(rep)])
    text = rep.read_text(encoding="utf-8")
    assert rc == 1
    # v5.11：报告段扩到 V7–V21（V21 = 聚合图元逐项有据）
    assert "## 图元错误清单（V7–V21）" in text
    assert "命中 V13、V15" in text
    # 旧标题锚点保留（旧脚本 / 旧文档按它定位）
    assert "## 图元错误清单（V7–V12）" in text
    assert "## 图元错误清单（V7–V17）" in text
