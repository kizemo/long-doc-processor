#!/usr/bin/env python3
"""test_recap_fidelity_gates.py — v4.34 D3：recap 图元保真（R10）与溯源边界（R11）回归。

背景（真实事故）：真实 recap 产物里出现过 **5 处「图元说错话」**——
步骤卡 / 流程 / 对照 / 账本铭牌 / 分层架构 的标签是 recap 改写式概括词
（「明确动作」「沉淀技能」「地毯总数」…），在原文里**零命中**；
另有 **1 处** `data-visual-source` 硬截 60 字、切到半个词（「…都属于技」）。

用例覆盖：
1. R10：标签非逐字 ⇒ 命中并点名 figure#N + 越界词；
2. R10：标签逐字 ⇒ 零命中（不误伤）；
3. R10：1 字标签不判（无信息量）；
4. R11：长片段被词内字符切断 ⇒ 命中；
5. R11：短引述 / 落在自然边界的长片段 ⇒ 不判；
6. 端到端：`check_recap` 对「标签无据」的 recap 判红并写进输出。

红线：只收紧、不放宽 —— **不许靠放宽 V8 消掉**，宁缺毋滥优先于密度。
"""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_recap as cr  # noqa: E402


# 合规原文：标签逐字出现在这里
ORIGIN = "先完成单一动作，通过页面引导点击完成任务，生成可复用提示词或独立技能。\n"

# 截断检测用：前 60 个字符是汉字 ⇒ 切在第 40 字后必然切到半个词
CUT_ORIGIN = (
    "甲乙丙丁戊己庚辛壬癸" * 6
    + "先完成单一动作。"
    + "\n"
)

RECAP_SHELL = (
    '<div class="kicker">线下分享 · 实录整理</div>'
    '<h1 class="hero-title">标题</h1>'
    '<p class="lede">导语</p>'
    '<h2 class="part">PART A · 标题</h2>'
    '<h3 class="module" id="m1">模块</h3>'
)


def steps_figure(labels: list[str], source: str = "先完成单一动作", fid: str = "f1") -> str:
    """造一个步骤卡图元：标签只落在 span.st（与 check_visual_diversity 的抽取口径一致）。"""
    lis = "".join(f'<li><span class="st">{t}</span></li>' for t in labels)
    return (
        f'<figure class="figbox" data-visual-id="{fid}" data-visual-type="步骤卡" '
        'data-visual-title="上架动作分解" data-visual-relation="动作分解" '
        f'data-visual-source="{source}"><ol class="fig-steps">{lis}</ol>'
        "<figcaption>图注</figcaption></figure>"
    )


def compare_figure(fid: str = "f2") -> str:
    """第二个族（对照），避免 R2「单一类型占比 > 60%」干扰测试结论。"""
    return (
        f'<figure class="figbox" data-visual-id="{fid}" data-visual-type="对照" '
        'data-visual-title="动作对照" data-visual-relation="左右对照" '
        'data-visual-source="先完成单一动作">'
        '<div class="fig-vs"><div class="col"><ul>'
        "<li>先完成单一动作</li></ul></div><div class=\"col\"><ul>"
        "<li>生成可复用提示词或独立技能</li></ul></div></div>"
        "<figcaption>图注</figcaption></figure>"
    )


class TestR10FigureFidelity(unittest.TestCase):
    def test_non_verbatim_label_is_flagged(self):
        html = steps_figure(["明确动作", "引导执行", "沉淀技能"])
        errs = cr.figure_fidelity_errors(html, ORIGIN)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("V8", errs[0])
        self.assertIn("明确动作", errs[0])

    def test_verbatim_labels_pass(self):
        html = steps_figure(
            ["先完成单一动作", "通过页面引导点击完成任务", "生成可复用提示词或独立技能"]
        )
        self.assertEqual(cr.figure_fidelity_errors(html, ORIGIN), [])

    def test_single_char_label_is_not_judged(self):
        html = steps_figure(["动", "点击", "技能"])
        self.assertEqual(cr.figure_fidelity_errors(html, ORIGIN), [])

    def test_relabeling_to_another_unsupported_word_still_fails(self):
        """同义改写也算无据（红线：不得靠改词绕过）。"""
        html = steps_figure(["前置动作", "引导执行", "沉淀技能"])
        errs = cr.figure_fidelity_errors(html, ORIGIN)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("前置动作", errs[0])


class TestR11SourceBoundary(unittest.TestCase):
    def _errors(self, source: str) -> list[str]:
        html = steps_figure(["先完成单一动作"], source=source)
        return cr.source_truncation_errors(cr.collect_figures(html), CUT_ORIGIN)

    def test_mid_word_truncation_is_flagged(self):
        errs = self._errors(CUT_ORIGIN[:40])
        self.assertEqual(len(errs), 1, errs)

    def test_clean_long_span_is_not_flagged(self):
        """长片段但落在自然边界（句末标点）⇒ 不判。"""
        errs = self._errors(CUT_ORIGIN[:67])
        self.assertEqual(errs, [])

    def test_short_quote_is_not_flagged(self):
        """短引述是合法用法 ⇒ 不判。"""
        errs = self._errors("先完成单一动作")
        self.assertEqual(errs, [])

    def test_source_absent_from_origin_is_left_to_r3(self):
        """溯源串压根不在原文里 ⇒ R3 负责报，R11 不重复报。"""
        errs = self._errors("甲乙丙丁戊己庚辛壬癸" * 9)
        self.assertEqual(errs, [])


class TestRecapEndToEnd(unittest.TestCase):
    def test_recap_with_wrong_label_is_red(self):
        html = RECAP_SHELL + steps_figure(["明确动作", "引导执行", "沉淀技能"]) + compare_figure()
        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "recap.html"
            src = Path(td) / "origin.md"
            p.write_text(html, encoding="utf-8")
            src.write_text(ORIGIN, encoding="utf-8")
            with contextlib.redirect_stdout(buf):
                rc = cr.main(["check_recap.py", str(p), "--source", str(src)])
        out = buf.getvalue()
        self.assertEqual(rc, 1, out)
        self.assertIn("R10", out)
        self.assertIn("明确动作", out)

    def test_clean_recap_passes(self):
        html = (
            RECAP_SHELL
            + steps_figure(
                ["先完成单一动作", "通过页面引导点击完成任务", "生成可复用提示词或独立技能"]
            )
            + compare_figure()
        )
        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "recap.html"
            src = Path(td) / "origin.md"
            p.write_text(html, encoding="utf-8")
            src.write_text(ORIGIN, encoding="utf-8")
            with contextlib.redirect_stdout(buf):
                rc = cr.main(["check_recap.py", str(p), "--source", str(src)])
        out = buf.getvalue()
        self.assertEqual(rc, 0, out)
        self.assertIn("R10 figure fidelity: OK", out)


if __name__ == "__main__":
    unittest.main()
