"""test_figure_families.py — v4.33 图形表达力：新增 8 族图元

背景（2026-12-18 用户反馈）：「整篇文章的配图，相比我提供的 AI 录音笔参考差距很大」。
取证结论：差距不在"有没有图"，而在**图族丰富度 + 版式密度**。
对照样本（AI 录音笔 recap）：58 figure / 27 inline SVG / 100% 带 data-visual-*，
类名 tl-item / ms-col / cbar / pace-bar / br-card / para-vs …

v4.33 对策：新增 8 族（配速条 / 并置对比 / 多栏裁定 / 比例柱 / 步骤卡 /
话术拆解 / 情境卡 / 分支卡），全部为**卡片化 + 语义色 + 高密度**版式。

本文件覆盖：
1. 8 族都进 FIG_TYPES / REQUIRED_DATA / BUILDERS（不会出现"类型未知"）；
2. 每族最小规模门槛生效（validate_spec 拒绝过小数据）；
3. 每族渲染出应有的 CSS 类 + 5 个 data-visual-* 属性 + 图注；
4. 自动发现：有序列表（无箭头）⇒ 步骤卡；「标签：说明」无序列表 ⇒ 情境卡。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts import render_figures as rf  # noqa: E402

NEW_TYPES = [
    "配速条",
    "并置对比",
    "多栏裁定",
    "比例柱",
    "步骤卡",
    "话术拆解",
    "情境卡",
    "分支卡",
]

SAMPLES: dict[str, dict] = {
    "配速条": {
        "segments": [
            {"value": "40%", "label": "选品", "tone": "hot"},
            {"value": "35%", "label": "选词", "tone": "warm"},
            {"value": "25%", "label": "出价"},
        ],
        "reasons": ["流量池越大越便宜", "品多才有挑的余地"],
    },
    "并置对比": {
        "cards": [
            {"label": "旧逻辑", "value": "盯着债", "note": "天天算还多少", "tone": "bad"},
            {"label": "新逻辑", "value": "盯着问题", "note": "顺便赚点钱", "tone": "good"},
        ],
    },
    "多栏裁定": {
        "left": {"tag": "旧方式", "items": ["先看销量", "再定出价"], "verdict": {"text": "效率低", "tone": "bad"}},
        "right": {"tag": "新方式", "items": ["先筛品", "再批量建计划"], "verdict": {"text": "效率高", "tone": "good"}, "new": True},
    },
    "比例柱": {
        "bars": [
            {"label": "人工", "value": "12", "level": "high"},
            {"label": "半自动", "value": "6", "level": "mid"},
            {"label": "全自动", "value": "2", "level": "low"},
        ]
    },
    "步骤卡": {
        "steps": [
            {"title": "选品", "detail": "从未投放产品里挑"},
            {"title": "建计划", "detail": "词包 + ROI 梯度"},
            {"title": "调价", "detail": "每条 +0.2"},
        ]
    },
    "话术拆解": {
        "rows": [
            {"said": "你要主动进攻", "truth": "对方其实在防守", "note": "正话反说"},
        ]
    },
    "情境卡": {
        "chips": [
            {"label": "店铺", "text": "1 类店：多趋势集合 + 单一品类"},
            {"label": "出价", "text": "控 ROI 每次 +0.2"},
            {"label": "预算", "text": "单计划 5–10 元", "highlight": True},
        ]
    },
    "分支卡": {
        "cards": [
            {"title": "走页面点击", "desc": "可操作性强，需要数据", "tag": "主线", "tone": "ok"},
            {"title": "走 RPA", "desc": "省 token，比较死板", "tag": "备选", "tone": "no"},
        ]
    },
}

EXPECTED_CLASS = {
    "配速条": "fig-pace",
    "并置对比": "fig-para",
    "多栏裁定": "fig-ms",
    "比例柱": "fig-cbars",
    "步骤卡": "fig-steps",
    "话术拆解": "fig-rev",
    "情境卡": "fig-ctx",
    "分支卡": "fig-br",
}


def _spec(ftype: str, source: str = "源句") -> dict:
    return {
        "data-visual-id": f"fig-{ftype}",
        "data-visual-type": ftype,
        "data-visual-title": ftype,
        "data-visual-relation": "关系",
        "data-visual-source": source,
        "data": SAMPLES[ftype],
    }


class TestRegistry(unittest.TestCase):
    def test_new_types_registered(self):
        for t in NEW_TYPES:
            self.assertIn(t, rf.FIG_TYPES, f"{t} 未进 FIG_TYPES")
            self.assertIn(t, rf.REQUIRED_DATA, f"{t} 未进 REQUIRED_DATA")
            self.assertIn(t, rf.BUILDERS, f"{t} 未进 BUILDERS")

    def test_total_type_count(self):
        self.assertGreaterEqual(len(rf.FIG_TYPES), 16)


class TestRender(unittest.TestCase):
    def test_each_family_renders_class_and_attrs(self):
        for t in NEW_TYPES:
            html = rf.render_figure(_spec(t))
            self.assertIn(EXPECTED_CLASS[t], html, f"{t} 缺版式类 {EXPECTED_CLASS[t]}")
            for attr in rf.DATA_ATTRS:
                self.assertIn(f'{attr}="', html, f"{t} 缺 {attr}")
            self.assertIn("<figcaption", html, f"{t} 缺图注")
            self.assertIn('<figure class="figbox"', html)

    def test_no_raw_newline_inside_tag(self):
        for t in NEW_TYPES:
            html = rf.render_figure(_spec(t))
            head = html.split(">", 1)[0]
            self.assertNotIn("\n", head, f"{t} 标签内出现换行（会被 HTML 转义）")


class TestValidate(unittest.TestCase):
    def test_min_size_thresholds(self):
        cases = {
            "配速条": {"segments": [{"value": "1"}]},
            "并置对比": {"cards": [{"value": "1"}]},
            "多栏裁定": {"left": {"items": []}, "right": {"items": ["x"]}},
            "比例柱": {"bars": [{"value": "1"}]},
            "步骤卡": {"steps": [{"title": "a"}, {"title": "b"}]},
            "话术拆解": {"rows": [{"note": "无原话"}]},
            "情境卡": {"chips": [{"label": "a", "text": "b"}]},
            "分支卡": {"cards": [{"title": "a"}]},
        }
        for t, data in cases.items():
            spec = _spec(t)
            spec["data"] = data
            self.assertTrue(rf.validate_spec(spec), f"{t} 未拦截过小数据")

    def test_valid_specs_pass(self):
        for t in NEW_TYPES:
            self.assertEqual(rf.validate_spec(_spec(t)), "", f"{t} 合法数据被误拒")


class TestAutoDetect(unittest.TestCase):
    def test_numbered_list_without_arrow_becomes_steps(self):
        md = "1. 选品：从未投放产品挑\n2. 建计划：词包 + ROI\n3. 调价：每条 +0.2\n"
        specs = rf.detect_candidates(md)
        types = [s["data-visual-type"] for s in specs]
        self.assertIn("步骤卡", types)

    def test_numbered_list_with_arrow_stays_flow(self):
        md = "1. 选品 → 建计划 → 调价\n2. 观察 → 记录 → 复盘\n3. 迭代 → 放量\n"
        specs = rf.detect_candidates(md)
        types = [s["data-visual-type"] for s in specs]
        self.assertIn("流程", types)
        self.assertNotIn("步骤卡", types)

    def test_bullet_label_colon_becomes_ctx(self):
        md = "- 店铺：1 类店走多趋势\n- 出价：每次 +0.2\n- 预算：单计划 5–10 元\n"
        specs = rf.detect_candidates(md)
        types = [s["data-visual-type"] for s in specs]
        self.assertIn("情境卡", types)

    def test_plain_bullets_not_promoted(self):
        md = "- 讲义写得很细\n- 讲师讲得很透\n- 收获很大\n"
        specs = rf.detect_candidates(md)
        self.assertEqual([s for s in specs if s["data-visual-type"] == "情境卡"], [])


class TestSpecAnchoring(unittest.TestCase):
    """--spec 路径的锚点回退（v4.33 修：spec 无 anchor 时不再 KeyError）。"""

    def _write_spec(self, figures: list[dict]) -> Path:
        import json
        import tempfile

        tmp = Path(tempfile.mkdtemp(dir=r"C:\Temp"))
        p = tmp / "spec.json"
        p.write_text(json.dumps({"figures": figures}, ensure_ascii=False), encoding="utf-8")
        return p

    def _fig(self, fid: str, source: str) -> dict:
        return {
            "id": fid,
            "type": "情境卡",
            "title": "情境",
            "relation": "条件",
            "source": source,
            "data": {"chips": [{"label": "店铺", "text": "1 类店"}]},
        }

    def test_spec_without_anchor_falls_back_to_source_line(self):
        md = "源句一\n源句二\n"
        specs = rf.load_spec_file(self._write_spec([self._fig("a", "源句二")]), md)
        self.assertEqual(specs[0]["_anchor"], 1)
        out, placed = rf.build_output(md, specs, False)
        self.assertEqual(len(placed), 1)
        self.assertIn("data-visual-id=\"a\"", out)

    def test_two_specs_in_same_paragraph_both_render(self):
        md = "源句一\n源句二\n"
        specs = rf.load_spec_file(
            self._write_spec([self._fig("a", "源句一"), self._fig("b", "源句二")]), md
        )
        out, placed = rf.build_output(md, specs, False)
        self.assertEqual(len(placed), 2)
        self.assertEqual(out.count('class="figbox"'), 2)

    def test_spec_source_not_in_md_is_skipped_not_crash(self):
        md = "源句一\n"
        specs = rf.load_spec_file(self._write_spec([self._fig("a", "并不存在的句子")]), md)
        self.assertIsNone(specs[0]["_anchor"])
        out, placed = rf.build_output(md, specs, False)
        self.assertEqual(placed[0]["status"], "SKIP_NO_ANCHOR")
        self.assertNotIn("figbox", out)

    def test_source_line_kept_in_insert_mode(self):
        md = "源句一\n"
        specs = rf.load_spec_file(self._write_spec([self._fig("a", "源句一")]), md)
        out, _ = rf.build_output(md, specs, False)
        self.assertIn("源句一", out)


if __name__ == "__main__":
    unittest.main()
