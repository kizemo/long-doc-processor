#!/usr/bin/env python3
"""test_figure_interactive_variants.py — v5.2 G-48 交互族逐图定制

覆盖：
1. shape 形态说明关键词 → 纯 CSS 新形态（标签页 / 翻面 / 清单），旧三态仍可推导；
2. 三种新形态渲染结构（radio+label+panel / checkbox+label 正反面 / checkbox 清单）；
3. 零脚本红线（无 <script> / on*= / javascript:），基础 CSS 无 :has()、类名无 fig-fold；
4. validate_spec：缺省 kind 可由 shape 推导；显式 kind 优先；未知/无法推导仍拒绝；
5. V8 门禁：交互族可见标签被抽取并逐字比对，无据标签判红，结构标签不误报。
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts import check_visual_diversity as cvd  # noqa: E402
from scripts import markdown_to_html as m2h  # noqa: E402
from scripts import render_figures as rf  # noqa: E402

SCRIPT_RE = re.compile(r"<script\b", re.I)
EVENT_ATTR_RE = re.compile(r"\son[a-z]+\s*=\s*[\"']", re.I)
JS_URL_RE = re.compile(r"(?:src|href|action|data)\s*=\s*[\"']\s*javascript\s*:", re.I)

SOURCE = (
    "对账方法：按订单号核对台账，再按回款日期复核开票记录，最后归档进总表。"
    "核对指的是逐单比对订单号与库存流水，复核指的是按回款日期重算金额，归档指的是登记总表。"
    "翻卡正面：先核对订单号与库存流水；翻卡反面：再按回款日期复核开票记录。"
    "自检清单：订单号是否逐单核对、回款日期是否复核、开票记录是否登记。"
)


def spec(type_text: str, data: dict, fid: str = "inter-g48") -> dict:
    return {
        "data-visual-id": fid,
        "data-visual-type": type_text,
        "data-visual-title": "对账方法",
        "data-visual-relation": "对账方法的步骤与核对口径",
        "data-visual-source": SOURCE,
        "data": data,
    }


def assert_script_free(tc: unittest.TestCase, html: str) -> None:
    tc.assertIsNone(SCRIPT_RE.search(html), "出现了 <script>")
    tc.assertIsNone(EVENT_ATTR_RE.search(html), "出现了内联事件")
    tc.assertIsNone(JS_URL_RE.search(html), "出现了 javascript: URL")


class TestInteractiveShapeVariants(unittest.TestCase):
    def test_shape_keywords_map_to_kinds(self):
        cases = {
            "三个标签页并排切换": "tabs",
            "点击翻面卡看反例": "flip",
            "勾选式自查清单": "checklist",
            "手风琴多段折叠": "fold",
            "开关式切换": "toggle",
            "悬停气泡提示": "hint",
        }
        for design, expected in cases.items():
            self.assertEqual(rf.resolve_variant("交互", design), expected, design)
        self.assertEqual(rf.resolve_variant("交互", "完全无关的描述"), "custom")

    def test_tabs_render_structure(self):
        s = spec("交互｜三个标签页并排展示", {"tabs": [
            {"label": "核对", "text": "逐单比对订单号与库存流水"},
            {"label": "复核", "text": "按回款日期重算金额"},
            {"label": "归档", "text": "登记总表"},
        ]})
        self.assertEqual(rf.validate_spec(s), "")
        html = rf.render_figure(s)
        self.assertIn('data-visual-variant="tabs"', html)
        self.assertIn("fig-inter-tabs", html)
        self.assertIn('type="radio"', html)
        self.assertIn("fig-tab-l", html)
        self.assertEqual(html.count("fig-tab-panel"), 3)
        self.assertEqual(html.count(" checked"), 1, "仅首个标签页默认选中")
        assert_script_free(self, html)

    def test_flip_render_structure(self):
        s = spec("交互｜点击翻面卡", {"front": "先核对订单号与库存流水", "back": "再按回款日期复核开票记录"})
        self.assertEqual(rf.validate_spec(s), "")
        html = rf.render_figure(s)
        self.assertIn('data-visual-variant="flip"', html)
        self.assertIn("fig-flip-toggle", html)
        self.assertIn("fig-flip-front", html)
        self.assertIn("fig-flip-back", html)
        self.assertEqual(html.count('type="checkbox"'), 1)
        assert_script_free(self, html)

    def test_checklist_render_structure(self):
        s = spec("交互｜勾选自查清单", {"items": [
            {"label": "订单号是否逐单核对", "note": "逐单比对库存流水"},
            {"label": "回款日期是否复核"},
        ]})
        self.assertEqual(rf.validate_spec(s), "")
        html = rf.render_figure(s)
        self.assertIn('data-visual-variant="checklist"', html)
        self.assertEqual(html.count('class="fig-check-box"'), 2)
        self.assertEqual(html.count('class="fig-check-l"'), 2)
        assert_script_free(self, html)

    def test_explicit_kind_wins_and_legacy_still_works(self):
        legacy = spec("交互", {"kind": "折叠", "summary": "两种方式", "items": [{"title": "人工", "text": "费人力"}]})
        self.assertEqual(rf.validate_spec(legacy), "")
        self.assertIn("fig-inter-fold", rf.render_figure(legacy))
        # shape 与显式 kind 同时给 ⇒ 显式 kind 优先
        both = spec("交互｜三个标签页", {"kind": "提示", "tips": [{"label": "口径", "text": "单位为次/天"}]})
        self.assertEqual(rf.validate_spec(both), "")
        rendered = rf.render_figure(both)
        self.assertIn("fig-inter-tip", rendered)
        self.assertNotIn("fig-inter-tabs", rendered)

    def test_validation_rejects_bad_new_shapes(self):
        self.assertTrue(rf.validate_spec(spec("交互", {"kind": "未知", "summary": "x"})))
        self.assertTrue(rf.validate_spec(spec("交互｜标签页", {"tabs": [{"label": "只有一页", "text": "x"}]})))
        self.assertTrue(rf.validate_spec(spec("交互｜标签页", {"tabs": [
            {"label": "a", "text": "1"}, {"label": "b", "text": ""}]})))
        self.assertTrue(rf.validate_spec(spec("交互｜翻面", {"front": "正面"})))
        self.assertTrue(rf.validate_spec(spec("交互｜清单", {"items": []})))
        self.assertTrue(rf.validate_spec(spec("交互｜随便画个图", {"items": ["x"]})), "无法推导的 shape 必须拒绝")

    def test_css_contract_for_new_shapes(self):
        css = m2h.CSS
        recap = m2h.RECAP_CSS
        self.assertNotIn(":has(", css)
        self.assertNotIn("fig-fold", css)
        self.assertIn(".fig-tab-r:checked + .fig-tab-l + .fig-tab-panel", css)
        self.assertIn(".fig-flip-toggle:checked + .fig-flip-card", css)
        self.assertIn(".fig-check-box:checked + .fig-check-l", css)
        self.assertIn("body.recap .fig-inter-tabs", recap)
        self.assertIn("body.recap .fig-inter-flip", recap)
        self.assertIn("body.recap .fig-inter-check", recap)
        # 打印：标签页全部面板可见、翻面正反面都显示
        self.assertIn(".fig-inter-tabs .fig-tab-panel { display: block !important; margin-bottom: .35em; }", css)
        self.assertIn(".fig-flip-front, .fig-inter-flip .fig-flip-back { display: block !important; }", css)

    def test_v8_extracts_interactive_labels(self):
        s = spec("交互｜三个标签页", {"tabs": [
            {"label": "核对", "text": "逐单比对订单号与库存流水"},
            {"label": "无据标签", "text": "按回款日期重算金额"},
        ]})
        inner = rf.html_interactive(s)
        fig = {
            "attrs": {
                "data-visual-type": "交互｜三个标签页",
                "data-visual-title": "对账方法",
                "data-visual-relation": "对账方法的步骤与核对口径",
            },
            "inner": inner,
            "note_text": "",
        }
        claims = cvd._extract_claims(fig)
        self.assertIn("核对", claims["labels"])
        self.assertIn("无据标签", claims["labels"])
        rules, reasons = cvd._check_content_claims(claims, SOURCE)
        self.assertIn("V8", rules)
        self.assertTrue(any("无据标签" in r for r in reasons))

    def test_v8_ignores_flip_chrome_labels(self):
        s = spec("交互｜翻面", {"front": "先核对订单号与库存流水", "back": "再按回款日期复核开票记录"})
        inner = rf.html_interactive(s)
        fig = {
            "attrs": {
                "data-visual-type": "交互｜翻面",
                "data-visual-title": "对账方法",
                "data-visual-relation": "对账方法的步骤与核对口径",
            },
            "inner": inner,
            "note_text": "",
        }
        claims = cvd._extract_claims(fig)
        self.assertIn("先核对订单号与库存流水", claims["labels"])
        self.assertIn("再按回款日期复核开票记录", claims["labels"])
        self.assertNotIn("正面", claims["labels"])
        self.assertNotIn("反面", claims["labels"])
        rules, _ = cvd._check_content_claims(claims, SOURCE)
        self.assertNotIn("V8", rules)


if __name__ == "__main__":
    unittest.main()
