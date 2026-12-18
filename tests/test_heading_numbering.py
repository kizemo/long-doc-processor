"""test_heading_numbering.py — v4.32 标题编号公共工具 + 门禁规则 + 图元转义/层级

覆盖三组缺陷（2026-12-17 低价引流实战暴露）：

1. **回溯型过度剥离** —— ``\\d+(?:\\.\\d+)*\\s*[.．、:：]\\s*`` 在
   "2.1 AI 页面操作点击" 上回溯成 "2." ⇒ 残留 "1 AI 页面操作点击"；
2. **无空白贪婪剥离** —— "3.5G 时代" 被剥成 "G 时代"；
3. **门禁盲区** —— ``verify_all`` 不查标题编号形态 ⇒ 双编号残留全量放行。

另覆盖：
4. ``render_figures.esc()`` 必须把换行转成 ``&#10;``（否则整个图块被 HTML 转义）；
5. **流程图 z-order** —— 连线必须画在框**之前**（视觉在框后面）。
"""
from __future__ import annotations

import re
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts.heading_numbering import (  # noqa: E402
    check_numbering,
    iter_headings,
    parse_heading_number,
    strip_heading_number,
)
from scripts import render_figures  # noqa: E402
from scripts.verify_all import verify_heading_number_form  # noqa: E402


class TestStripHeadingNumber(unittest.TestCase):
    """剥离：两条互斥规则（多级号+空白 / 整数+分隔符+非数字）。"""

    def test_multi_level_stripped(self):
        self.assertEqual(strip_heading_number("2.1 AI 页面操作点击"), "AI 页面操作点击")
        self.assertEqual(strip_heading_number("2.1.3 更深的标题"), "更深的标题")

    def test_single_level_stripped(self):
        self.assertEqual(strip_heading_number("2. AI 页面操作点击"), "AI 页面操作点击")
        self.assertEqual(strip_heading_number("2、AI 页面操作点击"), "AI 页面操作点击")
        self.assertEqual(strip_heading_number("2：AI 页面操作点击"), "AI 页面操作点击")

    def test_no_backtrack_leftover(self):
        """回溯缺陷的回归：不能把 "2.1" 剥成 "2."（残留 "1 ..."）。"""
        self.assertNotIn("1 AI", strip_heading_number("2.1 AI 页面操作点击"))

    def test_does_not_strip_plain_numbers_in_text(self):
        """无空白贪婪缺陷的回归："3.5G 时代" 必须原样保留。"""
        self.assertEqual(strip_heading_number("3.5G 时代"), "3.5G 时代")
        self.assertEqual(strip_heading_number("2024 年度总结"), "2024 年度总结")

    def test_chapter_and_ordinal_prefixes(self):
        self.assertEqual(strip_heading_number("第一章 概述"), "概述")
        self.assertEqual(strip_heading_number("第1章 概述"), "概述")
        self.assertEqual(strip_heading_number("一、概述"), "概述")
        self.assertEqual(strip_heading_number("Level 2 概述"), "概述")
        self.assertEqual(strip_heading_number("L3 概述"), "概述")

    def test_idempotent(self):
        once = strip_heading_number("2.1 AI 页面操作点击")
        self.assertEqual(strip_heading_number(once), once)


class TestParseHeadingNumber(unittest.TestCase):

    def test_parse_tuple(self):
        self.assertEqual(parse_heading_number("2.1 AI"), ((2, 1), "AI"))
        self.assertEqual(parse_heading_number("2. AI"), ((2,), "AI"))
        self.assertEqual(parse_heading_number("AI"), (None, "AI"))
        self.assertEqual(parse_heading_number("3.5G 时代"), (None, "3.5G 时代"))


class TestCheckNumbering(unittest.TestCase):

    def test_clean_doc_passes(self):
        md = (
            "# T\n\n## 1. 一章\n\n### 1.1 小节\n\n"
            "#### 1.1.1 条目\n\n## 2. 二章\n\n### 2.1 小节\n"
        )
        self.assertEqual(check_numbering(md), [])

    def test_double_number_detected(self):
        md = "# T\n\n## 1. 一章\n\n### 1.1 小节\n\n#### 1.1.1 1 页面点击自动化的适用范围\n"
        issues = check_numbering(md)
        self.assertTrue(any("双编号" in i for i in issues), issues)

    def test_level_mismatch_detected(self):
        md = "# T\n\n## 1. 一章\n\n### 1 小节\n"
        issues = check_numbering(md)
        self.assertTrue(any("层级不符" in i for i in issues), issues)

    def test_disorder_detected(self):
        md = "# T\n\n## 2. 二章\n\n## 1. 一章\n"
        issues = check_numbering(md)
        self.assertTrue(any("乱序" in i for i in issues), issues)

    def test_missing_number_only_when_level_uses_numbering(self):
        # 该层全部无编号 → 不判红
        self.assertEqual(check_numbering("# T\n\n## 一章\n\n## 二章\n"), [])
        # 该层在用编号 → 缺编号判红
        md = "# T\n\n## 1. 一章\n\n## 概述\n"
        issues = check_numbering(md)
        self.assertTrue(any("缺编号" in i for i in issues), issues)

    def test_year_title_not_flagged(self):
        md = "# T\n\n## 1. 一章\n\n## 2024 年度总结\n"
        self.assertEqual(check_numbering(md), [])

    def test_iter_headings_skips_code_fence(self):
        md = "# T\n\n```\n## 不是标题\n```\n\n## 1. 真标题\n"
        heads = list(iter_headings(md))
        self.assertEqual([(lv, t) for lv, t, _ in heads], [(1, "T"), (2, "1. 真标题")])


class TestVerifyAllRule(unittest.TestCase):

    def _write(self, content: str) -> Path:
        tmpdir = tempfile.mkdtemp()
        p = Path(tmpdir) / "t.md"
        p.write_text(content, encoding="utf-8")
        return p

    def test_rule_registered(self):
        from scripts.verify_all import RULES
        names = [n for n, _ in RULES]
        self.assertIn("HEADING_NUMBER_FORM", names)

    def test_rule_passes_and_fails(self):
        good = "# T\n\n## 1. 一章\n\n### 1.1 小节\n"
        self.assertTrue(verify_heading_number_form(self._write(good)).passed)
        bad = "# T\n\n## 1. 一章\n\n### 1.1 小节\n\n#### 1.1.1 1 残留编号\n"
        result = verify_heading_number_form(self._write(bad))
        self.assertFalse(result.passed)
        self.assertIn("双编号", result.message + " ".join(result.details))


class TestRenderFiguresEsc(unittest.TestCase):

    def test_newline_becomes_entity(self):
        out = render_figures.esc("第一行\n第二行")
        self.assertNotIn("\n", out)
        self.assertIn("&#10;", out)

    def test_attribute_value_stays_single_line(self):
        spec = {
            "data-visual-id": "x",
            "data-visual-type": "叙事块",
            "data-visual-title": "t",
            "data-visual-relation": "r",
            "data-visual-source": "溯源第一行\n溯源第二行",
            "data": {"quote": "q"},
        }
        html = render_figures.render_figure(spec)
        self.assertNotIn("\n", html)
        self.assertIn("&#10;", html)

    def test_quotes_escaped(self):
        self.assertIn("&quot;", render_figures.esc('a "b"'))


class TestFigureZOrder(unittest.TestCase):
    """连线必须画在框之前 ⇒ 视觉上压在框的后面。"""

    def test_flow_lines_before_boxes(self):
        spec = {
            "data-visual-id": "f",
            "data-visual-type": "流程",
            "data-visual-title": "流程",
            "data-visual-relation": "r",
            "data-visual-source": "s",
            "data": {"steps": [{"label": f"步骤{i}"} for i in range(3)]},
        }
        svg = render_figures.svg_flow(spec)
        self.assertLess(svg.index("<path"), svg.index("<rect"),
                        "连线必须先于矩形绘制")

    def test_mechanism_edges_before_nodes(self):
        spec = {
            "data-visual-id": "m",
            "data-visual-type": "关系机制",
            "data-visual-title": "关系机制",
            "data-visual-relation": "r",
            "data-visual-source": "s",
            "data": {
                "nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
                "edges": [["a", "b", "驱动"]],
            },
        }
        svg = render_figures.svg_mechanism(spec)
        self.assertLess(svg.index("<path"), svg.index("<rect"),
                        "连线必须先于节点矩形绘制")


if __name__ == "__main__":
    unittest.main(verbosity=2)
