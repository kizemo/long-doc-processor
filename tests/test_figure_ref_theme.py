#!/usr/bin/env python3
"""test_figure_ref_theme.py — v5.2 K1/K2（逐图主题 + 图号交叉引用 + V18 门禁）

覆盖四块：

1. **逐图主题（K1）** —— 契约 figure 级 ``theme`` → ``figure.ldp-theme-*`` class；
   空 / ``default`` / 无 theme 时输出与旧版逐字一致；非法主题被 validate_spec 拒绝；
2. **图号渲染（K2）** —— ``number_figures`` 开启时按输出顺序编号
   （``id="fig-N"`` + ``data-figure-number="N"``），缺省时输出零变化；
3. **正文互链** —— markdown_to_html 把非图元 / 非链接 / 非代码文本里的「图N」
   转成 ``<a class="fig-ref" href="#fig-N">图N</a>``（仅当 N 存在）；
4. **V18 门禁** —— 通过 / 悬空链接 / 悬空文本 / 未引用 / 非连续 / 混编 / 老产物豁免。
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts import check_visual_diversity as cvd  # noqa: E402
from scripts import markdown_to_html as m2h  # noqa: E402
from scripts import render_figures as rf  # noqa: E402

SRC_SENTENCE = "授信从 300万 起步，逐步升到 600万，再到 1200万。"
FLOW_DATA = {
    "steps": [
        {"label": "开户", "hint": "资料"},
        {"label": "授信", "hint": "额度"},
        {"label": "用款", "hint": "放款"},
    ]
}
COMPARE_DATA = {
    "left": {"title": "甲", "items": ["一", "二"]},
    "right": {"title": "乙", "items": ["三", "四"]},
}


def to_spec(family: str, data: dict, **over) -> dict:
    spec = {
        "data-visual-id": f"fig-{family}",
        "data-visual-type": family,
        "data-visual-title": f"{family}标题",
        "data-visual-relation": "这是一个足够长的关系说明句，用于关系质量门禁",
        "data-visual-source": SRC_SENTENCE,
        "data": data,
    }
    spec.update(over)
    return spec


def opening_tag(html: str) -> str:
    end = html.index(">")
    return html[: end + 1]


class TestPerFigureTheme(unittest.TestCase):
    def test_default_unchanged(self):
        html = rf.render_figure(to_spec("流程", FLOW_DATA))
        self.assertTrue(opening_tag(html).startswith('<figure class="figbox" '))
        self.assertNotIn("ldp-theme", opening_tag(html))

    def test_theme_class_applied(self):
        html = rf.render_figure(to_spec("流程", FLOW_DATA, theme="industrial"))
        self.assertTrue(
            opening_tag(html).startswith('<figure class="figbox ldp-theme-industrial" ')
        )

    def test_default_theme_value_is_noop(self):
        html = rf.render_figure(to_spec("流程", FLOW_DATA, theme="default"))
        self.assertTrue(opening_tag(html).startswith('<figure class="figbox" '))

    def test_unknown_theme_ignored_at_render(self):
        html = rf.render_figure(to_spec("流程", FLOW_DATA, theme="neon"))
        self.assertNotIn("ldp-theme", opening_tag(html))

    def test_validate_spec_rejects_unknown_theme(self):
        err = rf.validate_spec(to_spec("流程", FLOW_DATA, theme="neon"))
        self.assertEqual(err, "unknown theme: neon")

    def test_validate_spec_accepts_known_theme(self):
        self.assertEqual(rf.validate_spec(to_spec("流程", FLOW_DATA, theme="warm")), "")
        self.assertEqual(rf.validate_spec(to_spec("流程", FLOW_DATA, theme="")), "")

    def test_markdown_to_html_has_figure_theme_css(self):
        self.assertIn(":is(body.ldp-theme-warm, figure.ldp-theme-warm)", m2h.CSS)


class TestFigureNumbering(unittest.TestCase):
    def _md(self) -> str:
        return f"# 图号样例\n\n{SRC_SENTENCE}\n"

    def _specs(self) -> list[dict]:
        return [
            dict(to_spec("流程", FLOW_DATA, **{"data-visual-id": "a"}), _anchor=2),
            dict(to_spec("对照", COMPARE_DATA, **{"data-visual-id": "b"}), _anchor=2),
        ]

    def test_numbering_off_is_unchanged(self):
        out, _report = rf.build_output(self._md(), self._specs(), False)
        self.assertNotIn("data-figure-number", out)
        self.assertNotIn('id="fig-1"', out)
        self.assertEqual(out.count('<figure class="figbox" '), 2)

    def test_numbering_on_assigns_sequential(self):
        out, report = rf.build_output(self._md(), self._specs(), False, number_figures=True)
        self.assertIn('id="fig-1" data-figure-number="1"', out)
        self.assertIn('id="fig-2" data-figure-number="2"', out)
        self.assertEqual([r["status"] for r in report], ["OK", "OK"])
        self.assertLess(out.index('id="fig-1"'), out.index('id="fig-2"'))


class TestFigureRefLinks(unittest.TestCase):
    def test_links_existing_numbers_only(self):
        body = (
            '<figure class="figbox" id="fig-1" data-figure-number="1"></figure>\n'
            "<p>先看（见图1），再看图2，最后图9。</p>\n"
            "<p><code>图1</code> 保持原样</p>"
        )
        out = m2h.link_figure_refs(body)
        self.assertIn('<a class="fig-ref" href="#fig-1">图1</a>', out)
        self.assertIn("再看图2", out)
        self.assertIn("最后图9", out)
        self.assertIn("<code>图1</code>", out)

    def test_no_numbered_figures_is_noop(self):
        body = "<p>见图1</p>"
        self.assertEqual(m2h.link_figure_refs(body), body)

    def test_inside_figure_not_linked(self):
        body = (
            '<figure class="figbox" id="fig-1" data-figure-number="1">'
            '<figcaption class="fig-note">图1 的说明</figcaption></figure>'
        )
        out = m2h.link_figure_refs(body)
        self.assertNotIn("fig-ref", out)

    def test_render_links_prose_ref(self):
        md = (
            "# 标题\n\n"
            '<figure class="figbox" id="fig-1" data-figure-number="1" '
            'data-visual-id="a" data-visual-type="流程" data-visual-title="t" '
            'data-visual-relation="r" data-visual-source="s">'
            '<figcaption class="fig-note">注</figcaption></figure>\n\n'
            "先看图1再决定。\n"
        )
        html = m2h.render(md, "标题")
        self.assertIn('<a class="fig-ref" href="#fig-1">图1</a>', html)

    def test_render_without_numbers_keeps_plain_text(self):
        html = m2h.render("# 标题\n\n先看图1再决定。\n", "标题")
        self.assertIn("先看图1再决定。", html)
        self.assertNotIn('<a class="fig-ref"', html)


class TestGateV18(unittest.TestCase):
    def test_ok(self):
        html = (
            '<figure class="figbox" id="fig-1" data-figure-number="1"></figure>'
            '<p>见<a class="fig-ref" href="#fig-1">图1</a></p>'
        )
        issues, lines = cvd.audit_figure_refs(html)
        self.assertEqual(issues, [])
        self.assertTrue(lines[0].startswith("V18 figure refs: OK"))

    def test_legacy_skipped(self):
        issues, lines = cvd.audit_figure_refs(
            '<figure class="figbox"></figure><p>见图1</p>'
        )
        self.assertEqual(issues, [])
        self.assertIn("SKIPPED", lines[0])

    def test_dangling_link(self):
        html = (
            '<figure class="figbox" id="fig-1" data-figure-number="1"></figure>'
            '<p>见<a class="fig-ref" href="#fig-1">图1</a> 与 '
            '<a class="fig-ref" href="#fig-9">图9</a></p>'
        )
        issues, _lines = cvd.audit_figure_refs(html)
        self.assertTrue(any("图9" in i for i in issues))

    def test_dangling_plain_mention(self):
        html = (
            '<figure class="figbox" id="fig-1" data-figure-number="1"></figure>'
            '<p>见<a class="fig-ref" href="#fig-1">图1</a>，另见图7</p>'
        )
        issues, _lines = cvd.audit_figure_refs(html)
        self.assertTrue(any("图7" in i for i in issues))

    def test_unreferenced_figure(self):
        html = (
            '<figure class="figbox" id="fig-1" data-figure-number="1"></figure>'
            '<figure class="figbox" id="fig-2" data-figure-number="2"></figure>'
            '<p>见<a class="fig-ref" href="#fig-1">图1</a></p>'
        )
        issues, _lines = cvd.audit_figure_refs(html)
        self.assertTrue(any("图2" in i for i in issues))

    def test_non_contiguous_numbers(self):
        html = (
            '<figure class="figbox" id="fig-1" data-figure-number="1"></figure>'
            '<figure class="figbox" id="fig-3" data-figure-number="3"></figure>'
            '<p>见<a class="fig-ref" href="#fig-1">图1</a> '
            '<a class="fig-ref" href="#fig-3">图3</a></p>'
        )
        issues, _lines = cvd.audit_figure_refs(html)
        self.assertTrue(any("连续" in i for i in issues))

    def test_mixed_unnumbered(self):
        html = (
            '<figure class="figbox" id="fig-1" data-figure-number="1"></figure>'
            '<figure class="figbox"></figure>'
            '<p>见<a class="fig-ref" href="#fig-1">图1</a></p>'
        )
        issues, _lines = cvd.audit_figure_refs(html)
        self.assertTrue(any("未编号" in i for i in issues))

    def test_id_number_mismatch(self):
        html = (
            '<figure class="figbox" id="fig-2" data-figure-number="1"></figure>'
            '<p>见<a class="fig-ref" href="#fig-1">图1</a></p>'
        )
        issues, _lines = cvd.audit_figure_refs(html)
        self.assertTrue(any("不一致" in i for i in issues))

    def _valid_html(self) -> str:
        ledger = {
            "plaques": [
                {"value": "3.2亿元", "label": "报价口径", "note": "口述"},
                {"value": "2.8亿元", "label": "实际成交", "note": "口述"},
                {"value": "1.9亿元", "label": "国产现价", "note": "口述"},
            ]
        }
        specs = [
            to_spec("流程", FLOW_DATA, **{"data-visual-id": "f1", "_number": 1}),
            to_spec("对照", COMPARE_DATA, **{"data-visual-id": "f2", "_number": 2}),
            to_spec(
                "账本铭牌",
                ledger,
                **{"data-visual-id": "f3", "_number": 3, "caption": "单位：亿元，时间为 2026 年"},
            ),
        ]
        figs = "\n".join(rf.render_figure(s) for s in specs)
        md = f"# 标题\n\n{figs}\n\n见图1、图2、图3。\n"
        return m2h.render(md, "标题")

    def test_main_gate_ok_and_fail(self):
        ok_html = self._valid_html()
        bad_html = ok_html.replace('href="#fig-3">图3</a>', 'href="#fig-9">图9</a>')
        with tempfile.TemporaryDirectory() as tmp:
            ok_path = Path(tmp) / "ok.html"
            bad_path = Path(tmp) / "bad.html"
            ok_path.write_text(ok_html, encoding="utf-8")
            bad_path.write_text(bad_html, encoding="utf-8")
            self.assertEqual(cvd.main(["check_visual_diversity.py", str(ok_path)]), 0)
            self.assertEqual(cvd.main(["check_visual_diversity.py", str(bad_path)]), 1)


if __name__ == "__main__":
    unittest.main()
