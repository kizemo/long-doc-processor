#!/usr/bin/env python3
"""test_figure_depth_theme.py — v5.1 P9 图示表达力（生成侧 W1）

覆盖四块：

1. **契约 v2 字段** —— ``family``/``type`` 双写、``shape`` 固定「族名｜形态说明」、
   ``source``/``sources`` 双兼容、``caption``/``note`` 回落且只出一份、
   ``insight`` 结论段的位置与内容；
2. **形态变体** —— shape → 版式变体映射（同族不同 shape 产出**不同结构**），
   任意族命中通用变体层（给了 shape 不得被静默忽略）；
3. **token 层（V16）** —— 新契约图元块内零硬编码色值；老图元输出逐字不变；
4. **主题** —— 4 套预设的 token 取值、默认主题与旧版视觉等价、
   ``design_direction`` → ``<meta name="design-direction">``。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts import markdown_to_html as m2h  # noqa: E402
from scripts import render_figures as rf  # noqa: E402

# ---------------------------------------------------------------------------
# 样例语料与最小可用 spec
# ---------------------------------------------------------------------------

SOURCE_MD = """# 图元样例

授信从 300万 起步，逐步升到 600万，再到 1200万。第一档、第二档、第三档依次放开。

走得准与看得准双向闭环：走得准精确定位，看得准实时反馈。

盲打快跑与稳扎稳打对比，前者抢时间，后者省返工。

报价口径 3.2 亿元，当时实际成交 2.8 亿元，国产现价 1.9 亿元。
"""

TIMELINE_DATA = {
    "nodes": [
        {"time": "2024年", "label": "起步"},
        {"time": "2025年", "label": "放量"},
        {"time": "2026年", "label": "稳态"},
    ]
}
COMPARE_DATA = {
    "left": {"title": "盲打快跑", "items": ["抢时间", "先占位"]},
    "right": {"title": "稳扎稳打", "items": ["省返工", "可复盘"]},
}
LEDGER_DATA = {
    "plaques": [
        {"value": "3.2亿元", "label": "报价口径", "note": "口述"},
        {"value": "2.8亿元", "label": "实际成交", "note": "口述"},
        {"value": "1.9亿元", "label": "国产现价", "note": "口述"},
    ]
}
FLOW_DATA = {
    "steps": [
        {"label": "开户", "hint": "资料"},
        {"label": "授信", "hint": "额度"},
        {"label": "用款", "hint": "放款"},
    ]
}
STEPS_DATA = {
    "steps": [
        {"title": "先看人", "detail": "资质"},
        {"title": "再看事", "detail": "场景"},
        {"title": "后看价", "detail": "成本"},
    ]
}
BAR_DATA = {
    "bars": [
        {"label": "报价口径", "value": "3.2", "level": "high"},
        {"label": "实际成交", "value": "2.8", "level": "mid"},
        {"label": "国产现价", "value": "1.9", "level": "low"},
    ]
}
NARRATIVE_DATA = {"quote": "先跑通再放大", "attribution": "讲师", "point": "先验证"}


def to_spec(family: str, data: dict, **over) -> dict:
    """内部 spec（render_figure 的入参形态）。"""
    spec = {
        "data-visual-id": f"fig-{family}",
        "data-visual-type": family,
        "data-visual-title": f"{family}标题",
        "data-visual-relation": "这是一个足够长的关系说明句，用于关系质量门禁",
        "data-visual-source": "授信从 300万 起步，逐步升到 600万，再到 1200万。",
        "data": data,
    }
    spec.update(over)
    return spec


def figure_blocks(html: str) -> list[str]:
    return re.findall(r"<figure\b.*?</figure>", html, re.S)


def paint_values(figure_html: str) -> list[str]:
    """figure 块里的 fill / stroke / style 属性值（V16 的检查口径）。"""
    return re.findall(r'(?:fill|stroke|style)\s*=\s*"([^"]*)"', figure_html)


HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}")


# ---------------------------------------------------------------------------
# 1 · 契约 v2 字段
# ---------------------------------------------------------------------------


class TestContractV2Fields(unittest.TestCase):
    def test_shape_type_and_design_are_consistent(self):
        """V13：type 含「｜」且尾串 == data-visual-design。"""
        spec = to_spec("时间线", TIMELINE_DATA)
        spec["data-visual-type"] = "时间线｜刻度尺"
        html = rf.render_figure(spec)
        self.assertIn('data-visual-type="时间线｜刻度尺"', html)
        self.assertIn('data-visual-design="刻度尺"', html)
        self.assertEqual(
            html.split('data-visual-type="', 1)[1].split('"', 1)[0].split("｜", 1)[1],
            html.split('data-visual-design="', 1)[1].split('"', 1)[0],
        )

    def test_legacy_figure_has_empty_design_and_keeps_class(self):
        spec = to_spec("时间线", TIMELINE_DATA)
        html = rf.render_figure(spec)
        self.assertIn('data-visual-design=""', html)
        self.assertNotIn("data-visual-variant", html)
        self.assertIn('<figure class="figbox"', html)
        self.assertIn('data-visual-type="时间线"', html)

    def test_design_is_not_in_required_attrs(self):
        """design 是额外属性：不能撑破老图元的 5 属性校验。"""
        self.assertNotIn("data-visual-design", rf.DATA_ATTRS)
        self.assertEqual(len(rf.DATA_ATTRS), 5)

    def test_family_key_is_accepted(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "src.md"
            src.write_text(SOURCE_MD, encoding="utf-8")
            spec_file = tmp / "spec.json"
            spec_file.write_text(
                json.dumps(
                    {
                        "figures": [
                            {
                                "id": "tl-1",
                                "family": "时间线",
                                "title": "授信三档",
                                "relation": "授信额度的三档台阶",
                                "source": "授信从 300万 起步，逐步升到 600万，再到 1200万。",
                                "data": TIMELINE_DATA,
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            specs, meta = rf.load_spec_document(spec_file, SOURCE_MD)
            self.assertEqual(specs[0]["data-visual-type"], "时间线")
            self.assertEqual(meta["theme"], "")

    def test_shape_without_separator_gets_family_prefixed(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "src.md"
            src.write_text(SOURCE_MD, encoding="utf-8")
            spec_file = tmp / "spec.json"
            spec_file.write_text(
                json.dumps(
                    {
                        "figures": [
                            {
                                "id": "tl-1",
                                "type": "时间线",
                                "shape": "刻度尺",
                                "title": "授信三档",
                                "relation": "授信额度的三档台阶",
                                "source": "授信从 300万 起步，逐步升到 600万，再到 1200万。",
                                "data": TIMELINE_DATA,
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            specs, _meta = rf.load_spec_document(spec_file, SOURCE_MD)
            self.assertEqual(specs[0]["data-visual-type"], "时间线｜刻度尺")

    def test_sources_array_and_source_string_both_supported(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "src.md"
            src.write_text(SOURCE_MD, encoding="utf-8")
            spec_file = tmp / "spec.json"
            spec_file.write_text(
                json.dumps(
                    {
                        "figures": [
                            {
                                "id": "tl-1",
                                "type": "时间线",
                                "title": "授信三档",
                                "relation": "授信额度的三档台阶",
                                "sources": [
                                    "授信从 300万 起步，逐步升到 600万，再到 1200万。",
                                    "报价口径 3.2 亿元，当时实际成交 2.8 亿元，国产现价 1.9 亿元。",
                                ],
                                "data": TIMELINE_DATA,
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            specs, _meta = rf.load_spec_document(spec_file, SOURCE_MD)
            spec = specs[0]
            self.assertEqual(spec["data-visual-source"].count(" / "), 1)
            self.assertEqual(len(spec["_sources"]), 2)
            # 每段各自逐字在原文里
            self.assertTrue(rf._sources_in_md(spec["_sources"], SOURCE_MD))
            self.assertFalse(rf._sources_in_md(["不存在的句子"], SOURCE_MD))

    def test_source_single_string_keeps_legacy_behaviour(self):
        self.assertTrue(rf._source_in_md("授信从 300万 起步", SOURCE_MD))
        self.assertFalse(rf._source_in_md("不存在的一句", SOURCE_MD))

    def test_caption_wins_and_only_one_note_is_rendered(self):
        spec = to_spec("账本铭牌", LEDGER_DATA, note="旧说明", caption="单位：亿元")
        html = rf.render_figure(spec)
        self.assertEqual(html.count("<figcaption"), 1)
        note = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", html, re.S).group(1)
        self.assertEqual(note, "单位：亿元")
        self.assertNotIn("旧说明", html)

    def test_note_falls_back_when_caption_absent(self):
        spec = to_spec("账本铭牌", LEDGER_DATA, note="旧说明")
        html = rf.render_figure(spec)
        note = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", html, re.S).group(1)
        self.assertEqual(note, "旧说明")
        self.assertEqual(html.count("<figcaption"), 1)

    def test_insight_renders_between_figure_body_and_caption(self):
        spec = to_spec("时间线", TIMELINE_DATA, insight="口径：单位为万元，数值为口述概数。")
        html = rf.render_figure(spec)
        self.assertIn('<div class="fig-insight">口径：单位为万元，数值为口述概数。</div>', html)
        self.assertLess(html.index("fig-insight"), html.index("<figcaption"))

    def test_insight_absent_renders_no_insight_block(self):
        html = rf.render_figure(to_spec("时间线", TIMELINE_DATA))
        self.assertNotIn("fig-insight", html)


# ---------------------------------------------------------------------------
# 2 · 形态变体
# ---------------------------------------------------------------------------


class TestShapeVariants(unittest.TestCase):
    def test_variant_resolution_table(self):
        self.assertEqual(rf.resolve_variant("时间线", "刻度尺版式"), "scale")
        self.assertEqual(rf.resolve_variant("时间线", "里程碑"), "milestone")
        self.assertEqual(rf.resolve_variant("时间线", "阶段推进"), "stage")
        self.assertEqual(rf.resolve_variant("对照", "双卡"), "dualcard")
        self.assertEqual(rf.resolve_variant("对照", "两栏"), "twocol")
        self.assertEqual(rf.resolve_variant("对照", "逐条对照"), "group")
        self.assertEqual(rf.resolve_variant("流程", "编号推进"), "numbered")
        self.assertEqual(rf.resolve_variant("步骤卡", "序号版"), "numbered")
        self.assertEqual(rf.resolve_variant("账本铭牌", "条款式"), "clause")
        self.assertEqual(rf.resolve_variant("账本铭牌", "数值口径"), "numeric")
        self.assertEqual(rf.resolve_variant("比例柱", "横条"), "bar")
        self.assertEqual(rf.resolve_variant("实比柱", "横条"), "bar")

    def test_generic_layer_catches_any_family(self):
        self.assertEqual(rf.resolve_variant("叙事块", "竖排强调"), "vertical")
        self.assertEqual(rf.resolve_variant("叙事块", "横向"), "horizontal")
        self.assertEqual(rf.resolve_variant("叙事块", "高亮"), "emphasis")
        self.assertEqual(rf.resolve_variant("叙事块", "递进"), "ladder")
        self.assertEqual(rf.resolve_variant("叙事块", "完全没见过的形态"), "custom")

    def test_dedicated_variants_produce_different_structure(self):
        """同族不同 shape ⇒ 产出结构不同（不是只换 data 属性）。"""
        base = to_spec("时间线", TIMELINE_DATA)
        base["data-visual-type"] = "时间线"
        scale = dict(base, **{"data-visual-type": "时间线｜刻度尺"})
        milestone = dict(base, **{"data-visual-type": "时间线｜里程碑"})
        h_base = rf.render_figure(base)
        h_scale = rf.render_figure(scale)
        h_mile = rf.render_figure(milestone)
        self.assertNotEqual(h_base, h_scale)
        self.assertNotEqual(h_scale, h_mile)
        self.assertIn("fig-v-scale", h_scale)
        self.assertIn("fig-v-milestone", h_mile)
        # 刻度尺变体没有节点圆点；里程碑变体用菱形旗标
        self.assertNotIn("<circle", h_scale)
        self.assertIn("<polygon", h_mile)

    def test_compare_variants_differ(self):
        base = to_spec("对照", COMPARE_DATA)
        h_base = rf.render_figure(base)
        h_twocol = rf.render_figure(dict(base, **{"data-visual-type": "对照｜两栏"}))
        h_group = rf.render_figure(dict(base, **{"data-visual-type": "对照｜逐条对照"}))
        self.assertIn("fig-cmp-col", h_twocol)
        self.assertIn("fig-cmp-groups", h_group)
        self.assertNotEqual(h_base, h_twocol)
        self.assertNotEqual(h_twocol, h_group)

    def test_other_family_variants_differ(self):
        flow = to_spec("流程", FLOW_DATA)
        h_arrow = rf.render_figure(flow)
        h_num = rf.render_figure(dict(flow, **{"data-visual-type": "流程｜编号推进"}))
        self.assertIn("fig-v-numbered", h_num)
        self.assertNotEqual(h_arrow, h_num)

        steps = to_spec("步骤卡", STEPS_DATA)
        h_steps = rf.render_figure(dict(steps, **{"data-visual-type": "步骤卡｜序号版"}))
        self.assertIn("fig-steps-num", h_steps)

        ledger = to_spec("账本铭牌", LEDGER_DATA)
        h_clause = rf.render_figure(dict(ledger, **{"data-visual-type": "账本铭牌｜条款式"}))
        h_num = rf.render_figure(dict(ledger, **{"data-visual-type": "账本铭牌｜数值口径"}))
        self.assertIn("fig-plaque-clause", h_clause)
        self.assertIn("fig-numbers", h_num)
        self.assertNotEqual(h_clause, h_num)

        bars = to_spec("比例柱", BAR_DATA)
        h_bar = rf.render_figure(dict(bars, **{"data-visual-type": "比例柱｜横条"}))
        self.assertIn("fig-hbars", h_bar)

    def test_generic_variant_changes_markup_for_any_family(self):
        """任意族给了 shape ⇒ 有可观察差异（通用变体层不得被忽略）。"""
        base = to_spec("叙事块", NARRATIVE_DATA)
        h_base = rf.render_figure(base)
        h_var = rf.render_figure(dict(base, **{"data-visual-type": "叙事块｜竖排"}))
        self.assertIn("fig-v-vertical", h_var)
        self.assertNotEqual(h_base, h_var)
        self.assertIn('data-visual-variant="vertical"', h_var)

    def test_variant_only_applies_to_new_contract_figures(self):
        html = rf.render_figure(to_spec("时间线", TIMELINE_DATA))
        self.assertNotIn("fig-v-", html)
        self.assertNotIn("data-visual-variant", html)


# ---------------------------------------------------------------------------
# 3 · token 层（V16）
# ---------------------------------------------------------------------------


class TestTokenLayer(unittest.TestCase):
    def test_new_contract_figure_has_no_hardcoded_color(self):
        spec = to_spec("时间线", TIMELINE_DATA)
        spec["data-visual-type"] = "时间线｜刻度尺"
        html = rf.render_figure(spec)
        blocks = figure_blocks(html)
        self.assertEqual(len(blocks), 1)
        for value in paint_values(blocks[0]):
            self.assertIsNone(
                HEX_RE.search(value), f"新契约图元里残留硬编码色值：{value}"
            )

    def test_new_contract_figure_uses_ldp_tokens(self):
        spec = to_spec("时间线", TIMELINE_DATA)
        spec["data-visual-type"] = "时间线｜刻度尺"
        html = rf.render_figure(spec)
        self.assertIn("var(--ldp-", html)

    def test_legacy_figure_keeps_original_colors(self):
        html = rf.render_figure(to_spec("时间线", TIMELINE_DATA))
        self.assertIn("#1a4480", html)

    def test_all_ldp_vars_used_in_css_are_defined(self):
        used = set(re.findall(r"var\((--ldp-[a-z0-9-]+)\)", m2h.CSS))
        defined = set(re.findall(r"(--ldp-[a-z0-9-]+)\s*:", m2h.CSS))
        self.assertTrue(used, "CSS 里没有任何 var(--ldp-*) 引用")
        self.assertEqual(used - defined, set(), "有悬空的 --ldp-* 变量（颜色会掉回默认）")

    def test_css_has_no_has_selector_and_no_forbidden_class(self):
        self.assertNotIn(":has(", m2h.CSS)
        self.assertNotIn("fig-fold", m2h.CSS)


# ---------------------------------------------------------------------------
# 4 · 主题
# ---------------------------------------------------------------------------

# default 主题的 token 取值 = 改动前的硬编码值 ⇒ 视觉等价
DEFAULT_TOKEN_VALUES = {
    "--ldp-accent": "#1a4480",
    "--ldp-accent-strong": "#003070",
    "--ldp-accent-soft": "#eef4fb",
    "--ldp-steel": "#b8860b",
    "--ldp-steel-soft": "#fffdf5",
    "--ldp-steel-line": "#e6dcc0",
    "--ldp-tint-a": "#eef4fb",
    "--ldp-tint-b": "#f4f8fd",
    "--ldp-tint-n": "#f0f4f9",
    "--ldp-tint-w": "#fff6e6",
    "--ldp-tint-w2": "#fff8f0",
    "--ldp-line": "#dbe4ef",
    "--ldp-line-soft": "#e6edf5",
    "--ldp-line-strong": "#9fb6d0",
    "--ldp-line-plaque": "#c9d8ea",
    "--ldp-line-accent": "#d5e3f2",
    "--ldp-axis": "#c3d0e0",
    "--ldp-node-line": "#7f9dc4",
    "--ldp-surface": "#ffffff",
    "--ldp-surface-2": "#fbfdff",
    "--ldp-text": "#222222",
    "--ldp-text-mid": "#2c3e50",
    "--ldp-text-soft": "#43556a",
    "--ldp-muted": "#5a6b7f",
    "--ldp-muted-soft": "#6b7c90",
    "--ldp-faint": "#7b8a9b",
    "--ldp-ink": "#333333",
    "--ldp-on-accent": "#ffffff",
    "--ldp-ok": "#2e7d4f",
    "--ldp-bad": "#c23a2b",
}


class TestThemeTokens(unittest.TestCase):
    def test_default_token_values_match_legacy_colors(self):
        for name, value in DEFAULT_TOKEN_VALUES.items():
            self.assertIn(f"{name}: {value};", m2h.CSS, f"{name} 默认取值与旧硬编码不一致")

    def test_four_theme_presets_exist(self):
        self.assertEqual(m2h.THEME_NAMES, ("default", "industrial", "aviation", "warm"))
        for name in ("industrial", "aviation", "warm"):
            self.assertIn(f"ldp-theme-{name}", m2h.CSS, f"缺主题预设 {name}")

    def test_theme_changes_only_token_values(self):
        """主题之间只改 token 取值，不改版式结构。"""
        blocks = {}
        for name in ("industrial", "aviation", "warm"):
            marker = f":is(body.ldp-theme-{name}, figure.ldp-theme-{name}) {{"
            start = m2h.CSS.index(marker)
            end = m2h.CSS.index("}", start)
            blocks[name] = m2h.CSS[start:end]
        accents = []
        for name, block in blocks.items():
            self.assertIn("--ldp-accent:", block, f"{name} 缺 --ldp-accent")
            accents.append(re.search(r"--ldp-accent:\s*(#[0-9a-fA-F]{6})", block).group(1))
        self.assertEqual(len(set(accents)), 3, "三套主题的主强调色应各不相同")

    def test_body_theme_class_applied(self):
        def body_tag(html: str) -> str:
            return re.search(r"<body[^>]*>", html).group(0)

        self.assertIn(
            'class="ldp-theme-aviation"',
            body_tag(m2h.render("# T\n\n正文\n", "T", theme="aviation")),
        )
        self.assertNotIn("ldp-theme-", body_tag(m2h.render("# T\n\n正文\n", "T")))
        self.assertNotIn(
            "ldp-theme-", body_tag(m2h.render("# T\n\n正文\n", "T", theme="default"))
        )
        self.assertNotIn(
            "ldp-theme-", body_tag(m2h.render("# T\n\n正文\n", "T", theme="不存在的"))
        )

    def test_design_direction_meta(self):
        html = m2h.render("# T\n\n正文\n", "T", design_direction="冷峻工业风")
        self.assertIn('<meta name="design-direction" content="冷峻工业风">', html)

    def test_recap_mode_keeps_its_own_theme_roles(self):
        self.assertIn("--fig-accent:", m2h.RECAP_CSS)
        self.assertIn("--fig-muted:", m2h.RECAP_CSS)


class TestEndToEndTheme(unittest.TestCase):
    """render_figures → markdown_to_html 的端到端（theme / design_direction 传递）。"""

    def _run(self, td: Path) -> str:
        src = td / "src.md"
        src.write_text(SOURCE_MD, encoding="utf-8")
        spec_file = td / "spec.json"
        spec_file.write_text(
            json.dumps(
                {
                    "theme": "aviation",
                    "design_direction": "冷静克制、信号优先的仪表盘气质",
                    "figures": [
                        {
                            "id": "tl-1",
                            "type": "时间线",
                            "shape": "时间线｜刻度尺",
                            "title": "授信三档台阶",
                            "relation": "授信额度从起步档一路抬到稳态档",
                            "source": "授信从 300万 起步，逐步升到 600万，再到 1200万。",
                            "caption": "单位：万元；数值为口述概数",
                            "insight": "口径：单位为万元，数值为口述概数。",
                            "data": TIMELINE_DATA,
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        out_md = td / "out.md"
        out_html = td / "out.html"
        p1 = subprocess.run(
            [
                sys.executable,
                str(Path(_ROOT) / "scripts" / "render_figures.py"),
                str(src),
                str(out_md),
                "--spec",
                str(spec_file),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(p1.returncode, 0, p1.stderr)
        md = out_md.read_text(encoding="utf-8")
        self.assertTrue(md.startswith("---\n"), "主题元信息应写进 YAML frontmatter")
        self.assertIn("theme: aviation", md)
        self.assertIn("design_direction:", md)
        p2 = subprocess.run(
            [
                sys.executable,
                str(Path(_ROOT) / "scripts" / "markdown_to_html.py"),
                str(out_md),
                str(out_html),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(p2.returncode, 0, p2.stderr)
        return out_html.read_text(encoding="utf-8")

    def test_theme_and_direction_flow_to_html(self):
        with tempfile.TemporaryDirectory() as td:
            html = self._run(Path(td))
            self.assertIn('<meta name="design-direction" content="', html)
            self.assertIn("冷静克制、信号优先的仪表盘气质", html)
            self.assertIn('class="ldp-theme-aviation"', html)
            blocks = figure_blocks(html)
            self.assertEqual(len(blocks), 1)
            self.assertIn("fig-v-scale", blocks[0])
            self.assertIn("fig-insight", blocks[0])
            for value in paint_values(blocks[0]):
                self.assertIsNone(HEX_RE.search(value), f"图元块内残留硬编码色值：{value}")


if __name__ == "__main__":
    unittest.main()
