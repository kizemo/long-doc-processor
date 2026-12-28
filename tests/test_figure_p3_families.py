#!/usr/bin/env python3
"""test_figure_p3_families.py — v4.34 P3（版式补齐 · gap-matrix G-11~G-27）

覆盖 8 个新图元族 + 语义色体系（G-05）+ 图注口径（G-04）：

1. **注册**：8 个新族都进 `FIG_TYPES` / `REQUIRED_DATA` / `BUILDERS`（不会「类型未知」）；
2. **可渲染**：每族能由 `--spec` 渲染出 figure 块，过 `validate_spec()`；
3. **门槛**：`validate_spec()` 拒绝过小 / 结构不成立的数据（闭环缺反向边、汇流非多入汇一、
   实比柱数值不可解析、上下文块 kind 越界）；
4. **红线**：新族产出零 `<script>` / `on*=` / `javascript:` / `<img>`（R5 / R8 / R1）；
5. **门禁**：新族产出过 `check_visual_diversity.py` 的 V1（5 属性齐）/ V2（溯源逐字）/
   V3（图注）/ V4（单族占比 ≤60%）/ V6（零位图）/ V7–V11（图元忠诚度）；
6. **语义色（G-05）**：每个新族的 CSS 至少用 2 个语义角色变量；
7. **图注口径（G-04）**：`caption` 优先于 `relation` 落到 `<figcaption>`；
8. **不退化**：既有自动发现探测器的产出数不下降（长文语料基线快照）。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts import check_visual_diversity as cvd  # noqa: E402
from scripts import markdown_to_html as m2h  # noqa: E402
from scripts import render_figures as rf  # noqa: E402

REPO = Path(_ROOT)
SCRIPTS = REPO / "scripts"

# check_recap.py R8 / R1 的门禁正则
EVENT_ATTR_RE = re.compile(r"\son[a-z]+\s*=\s*[\"']", re.I)
JS_URL_RE = re.compile(r"(?:src|href|action|data)\s*=\s*[\"']\s*javascript\s*:", re.I)
SCRIPT_RE = re.compile(r"<script\b", re.I)
IMG_RE = re.compile(r"<img\b", re.I)

# ---------------------------------------------------------------------------
# 8 个新族：type 字面值 → (builder 函数名, data 契约, CSS 版式前缀)
# ---------------------------------------------------------------------------
NEW_FAMILIES = [
    ("阶梯递进", "html_stair", ("steps",), "fig-stair"),
    ("闭环流程", "html_loop", ("nodes", "edges"), "fig-loop"),
    ("汇流机制", "html_confluence", ("nodes", "edges"), "fig-conf"),
    ("辐射拓扑", "html_hub", ("center", "spokes"), "fig-hub"),
    ("卡片矩阵", "html_cards", ("cards",), "fig-card"),
    ("实比柱", "html_rbar", ("bars",), "fig-rbar"),
    ("上下文块", "html_context", ("blocks",), "fig-ctxblock"),
    ("路径链", "html_path", ("path",), "fig-path"),
]

# ---------------------------------------------------------------------------
# 样例语料（每个数字 / 单位都在原文里逐字出现 ⇒ 过 V7 / V11）
# ---------------------------------------------------------------------------
SOURCE_MD = """# 图元样例

授信从 300万 起步，逐步升到 600万，再到 1200万。第一档、第二档、第三档依次放开。

走得准与看得准双向闭环：走得准精确定位，看得准实时反馈。

盲目扩张冲击模式崩塌，成本失控同样冲击模式崩塌。

统一网关之上，模型甲接入，模型乙接入，模型丙接入。

机场地面平整度高，各形态均适用；港口地面平整度高，各形态均适用；园区地面平整度高，各形态均适用。

报价口径 3.2 亿元，当时实际成交 2.8 亿元，国产现价 1.9 亿元。

已有素材是重复上下文，本次新增是新增输入。

小红书里的图片走 CDN 节点，图片资源与视频资源都在同一节点上。
"""

SPECS = [
    {
        "id": "stair-1",
        "type": "阶梯递进",
        "title": "授信额度的三档台阶",
        "relation": "300万到600万再到1200万",
        "source": "授信从 300万 起步，逐步升到 600万，再到 1200万。",
        "caption": "单位：万元；数值为口述概数",
        "data": {
            "steps": [
                {"label": "起步", "value": "300万", "note": "第一档"},
                {"label": "第二档", "value": "600万", "note": "第二档"},
                {"label": "第三档", "value": "1200万", "note": "第三档"},
            ]
        },
    },
    {
        "id": "loop-1",
        "type": "闭环流程",
        "title": "走得准与看得准的双向闭环",
        "relation": "定位与反馈",
        "source": "走得准与看得准双向闭环：走得准精确定位，看得准实时反馈。",
        "data": {
            "nodes": [{"id": "a", "label": "走得准"}, {"id": "b", "label": "看得准"}],
            "edges": [["a", "b", "精确定位"], ["b", "a", "实时反馈"]],
        },
    },
    {
        "id": "conf-1",
        "type": "汇流机制",
        "title": "两股破坏因素汇入崩塌",
        "relation": "扩张与成本导致崩塌",
        "source": "盲目扩张冲击模式崩塌，成本失控同样冲击模式崩塌。",
        "data": {
            "nodes": [
                {"id": "s1", "label": "盲目扩张"},
                {"id": "s2", "label": "成本失控"},
                {"id": "sink", "label": "模式崩塌", "tone": "bad"},
            ],
            "edges": [["s1", "sink", "冲击"], ["s2", "sink", "冲击"]],
        },
    },
    {
        "id": "hub-1",
        "type": "辐射拓扑",
        "title": "统一网关之上的模型接入",
        "relation": "网关接入模型",
        "source": "统一网关之上，模型甲接入，模型乙接入，模型丙接入。",
        "data": {
            "center": {"label": "统一网关"},
            "spokes": [
                {"label": "模型甲", "tag": "接入"},
                {"label": "模型乙", "tag": "接入"},
                {"label": "模型丙", "tag": "接入"},
            ],
        },
    },
    {
        "id": "cards-1",
        "type": "卡片矩阵",
        "title": "三类场景的适用性",
        "relation": "机场港口园区",
        "source": "机场地面平整度高，各形态均适用；港口地面平整度高，各形态均适用；园区地面平整度高，各形态均适用。",
        "data": {
            "cards": [
                {"title": "机场", "icon": "✈", "note": "地面平整度高，各形态均适用"},
                {"title": "港口", "icon": "⚓", "note": "地面平整度高，各形态均适用"},
                {"title": "园区", "icon": "▣", "note": "地面平整度高，各形态均适用"},
            ]
        },
    },
    {
        "id": "rbar-1",
        "type": "实比柱",
        "title": "报价口径与实际成交与国产现价",
        "relation": "三柱真实比例",
        "source": "报价口径 3.2 亿元，当时实际成交 2.8 亿元，国产现价 1.9 亿元。",
        "caption": "单位：亿元",
        "data": {
            "bars": [
                {"label": "报价口径", "value": "3.2", "unit": "亿元"},
                {"label": "实际成交", "value": "2.8", "unit": "亿元"},
                {"label": "国产现价", "value": "1.9", "unit": "亿元"},
            ]
        },
    },
    {
        "id": "ctxb-1",
        "type": "上下文块",
        "title": "重复上下文与新增输入",
        "relation": "重复上下文与新增输入",
        "source": "已有素材是重复上下文，本次新增是新增输入。",
        "data": {
            "blocks": [
                {"label": "已有素材", "kind": "repeat", "ratio": 3},
                {"label": "本次新增", "kind": "new", "ratio": 1},
            ]
        },
    },
    {
        "id": "path-1",
        "type": "路径链",
        "title": "CDN 原理的链路",
        "relation": "案例资源节点",
        "source": "小红书里的图片走 CDN 节点，图片资源与视频资源都在同一节点上。",
        "data": {
            "path": [
                {"label": "小红书里的图片", "kind": "案例"},
                {"label": "图片资源", "kind": "资源"},
                {"label": "CDN 节点", "kind": "节点"},
            ]
        },
    },
]


def to_spec(item: dict) -> dict:
    """把 --spec 的 JSON 条目转成 render_figure 认识的 spec。"""
    spec = {
        "data-visual-id": item["id"],
        "data-visual-type": item["type"],
        "data-visual-title": item["title"],
        "data-visual-relation": item["relation"],
        "data-visual-source": item["source"],
        "data": item["data"],
    }
    if item.get("caption"):
        spec["caption"] = item["caption"]
    return spec


def render_all() -> str:
    """渲染 8 个新族，返回拼起来的 HTML 片段。"""
    return "".join(rf.render_figure(to_spec(s)) for s in SPECS)


# ---------------------------------------------------------------------------
# 1 · 注册
# ---------------------------------------------------------------------------


class TestP3Registration(unittest.TestCase):
    def test_new_types_registered(self):
        for ftype, builder, keys, _prefix in NEW_FAMILIES:
            self.assertIn(ftype, rf.FIG_TYPES, f"{ftype} 未进 FIG_TYPES")
            self.assertIn(ftype, rf.REQUIRED_DATA, f"{ftype} 未进 REQUIRED_DATA")
            self.assertIn(ftype, rf.BUILDERS, f"{ftype} 未进 BUILDERS")
            self.assertEqual(rf.BUILDERS[ftype].__name__, builder, f"{ftype} builder 名字不对")
            self.assertEqual(tuple(rf.REQUIRED_DATA[ftype]), keys, f"{ftype} data 契约不对")

    def test_all_figure_types_have_a_builder(self):
        missing = [t for t in rf.FIG_TYPES if t not in rf.BUILDERS]
        self.assertEqual(missing, [], f"这些族没有 builder：{missing}")

    def test_type_count_grew_to_25(self):
        # v5.11：新增「总览」族（全文版头部信息图）⇒ 24 → 25
        self.assertEqual(len(rf.FIG_TYPES), 25)
        self.assertEqual(len(rf.BUILDERS), 25)


# ---------------------------------------------------------------------------
# 2 · 可渲染 + 过 validate_spec
# ---------------------------------------------------------------------------


class TestP3Rendering(unittest.TestCase):
    def test_each_family_renders_and_validates(self):
        for item in SPECS:
            spec = to_spec(item)
            self.assertEqual(rf.validate_spec(spec), "", f"{item['type']} 校验没过")
            html = rf.render_figure(spec)
            self.assertTrue(html.startswith("<figure "), f"{item['type']} 没渲染出 figure 块")
            self.assertIn("</figure>", html)
            for attr in rf.DATA_ATTRS:
                self.assertIn(attr, html, f"{item['type']} 缺 {attr}")
            self.assertIn("<figcaption", html, f"{item['type']} 缺图注")
            self.assertIn(item["source"], html, f"{item['type']} 溯源不是逐字")

    def test_each_family_has_its_own_layout_class(self):
        for item in SPECS:
            html = rf.render_figure(to_spec(item))
            prefix = dict((t, p) for t, _b, _k, p in NEW_FAMILIES)[item["type"]]
            self.assertIn(prefix, html, f"{item['type']} 没有专属版式类 {prefix}")

    def test_cli_spec_renders_all_eight(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "src.md"
            src.write_text(SOURCE_MD, encoding="utf-8")
            spec_file = tmp / "spec.json"
            spec_file.write_text(
                json.dumps({"figures": SPECS}, ensure_ascii=False), encoding="utf-8"
            )
            out = tmp / "out.md"
            r = subprocess.run(
                [sys.executable, str(SCRIPTS / "render_figures.py"), str(src), str(out),
                 "--spec", str(spec_file)],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", cwd=str(REPO),
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            text = out.read_text(encoding="utf-8")
            self.assertEqual(text.count("<figure"), 8)
            for item in SPECS:
                self.assertIn(f'data-visual-type="{item["type"]}"', text)


# ---------------------------------------------------------------------------
# 3 · 门槛（validate_spec 拒绝不成立的数据）
# ---------------------------------------------------------------------------


class TestP3Gates(unittest.TestCase):
    def _spec(self, ftype: str, data: dict) -> dict:
        return {
            "data-visual-id": "x-1",
            "data-visual-type": ftype,
            "data-visual-title": "标题",
            "data-visual-relation": "关系",
            "data-visual-source": "源文逐字子串",
            "data": data,
        }

    def test_min_scale_gates(self):
        self.assertTrue(rf.validate_spec(self._spec("阶梯递进", {"steps": [{"label": "a"}]})))
        self.assertTrue(rf.validate_spec(self._spec("辐射拓扑", {"center": {"label": "c"}, "spokes": [{"label": "s"}]})))
        self.assertTrue(rf.validate_spec(self._spec("卡片矩阵", {"cards": [{"title": "a"}, {"title": "b"}]})))
        self.assertTrue(rf.validate_spec(self._spec("实比柱", {"bars": [{"label": "a", "value": "1"}]})))
        self.assertTrue(rf.validate_spec(self._spec("上下文块", {"blocks": [{"label": "a", "kind": "repeat"}]})))
        self.assertTrue(rf.validate_spec(self._spec("路径链", {"path": [{"label": "a"}, {"label": "b"}]})))

    def test_loop_requires_reciprocal_edge(self):
        nodes = [{"id": "a", "label": "甲"}, {"id": "b", "label": "乙"}]
        self.assertTrue(rf.validate_spec(self._spec("闭环流程", {"nodes": nodes, "edges": [["a", "b", "x"]]})))
        self.assertEqual(
            rf.validate_spec(self._spec("闭环流程", {"nodes": nodes, "edges": [["a", "b", "x"], ["b", "a", "y"]]})),
            "",
        )

    def test_confluence_requires_many_into_one(self):
        nodes = [{"id": "a", "label": "甲"}, {"id": "b", "label": "乙"}, {"id": "c", "label": "丙"}]
        self.assertTrue(rf.validate_spec(self._spec("汇流机制", {"nodes": nodes, "edges": [["a", "b", "x"], ["b", "c", "y"]]})))
        self.assertEqual(
            rf.validate_spec(self._spec("汇流机制", {"nodes": nodes, "edges": [["a", "c", "x"], ["b", "c", "y"]]})),
            "",
        )

    def test_rbar_rejects_non_numeric_values(self):
        bars = [{"label": "a", "value": "3.2"}, {"label": "b", "value": "两三百万"}]
        self.assertTrue(rf.validate_spec(self._spec("实比柱", {"bars": bars})), "模糊量必须被拒")
        bars2 = [{"label": "a", "value": "3.2"}, {"label": "b", "value": "2.8"}]
        self.assertEqual(rf.validate_spec(self._spec("实比柱", {"bars": bars2})), "")

    def test_ctxblock_kind_must_be_known(self):
        blocks = [{"label": "a", "kind": "repeat"}, {"label": "b", "kind": "whatever"}]
        self.assertTrue(rf.validate_spec(self._spec("上下文块", {"blocks": blocks})))
        blocks2 = [{"label": "a", "kind": "repeat"}, {"label": "b", "kind": "new"}]
        self.assertEqual(rf.validate_spec(self._spec("上下文块", {"blocks": blocks2})), "")

    def test_number_parser_handles_units_and_rejects_fuzzy(self):
        self.assertEqual(rf.parse_figure_number("3.2"), 3.2)
        self.assertEqual(rf.parse_figure_number("3.2亿"), 320000000.0)
        self.assertEqual(rf.parse_figure_number("三千万"), 30000000.0)
        self.assertIsNone(rf.parse_figure_number("两三百万"))
        self.assertIsNone(rf.parse_figure_number("几千万"))
        self.assertIsNone(rf.parse_figure_number(""))


# ---------------------------------------------------------------------------
# 4 · 红线：零脚本 / 零位图
# ---------------------------------------------------------------------------


class TestP3RedLines(unittest.TestCase):
    def test_output_has_no_script_event_or_javascript(self):
        html = render_all()
        self.assertIsNone(SCRIPT_RE.search(html), "新族出现了 <script>")
        self.assertIsNone(EVENT_ATTR_RE.search(html), "新族出现了内联事件")
        self.assertIsNone(JS_URL_RE.search(html), "新族出现了 javascript: URL")
        self.assertIsNone(IMG_RE.search(html), "新族出现了 <img>")

    def test_base_css_avoids_has_and_fig_fold(self):
        css = m2h.CSS
        self.assertNotIn(":has(", css, "基础 CSS 不得使用 :has()（长文路径契约）")
        self.assertNotIn("fig-fold", css, "基础 CSS 类名不得含 fig-fold（长文路径契约）")


# ---------------------------------------------------------------------------
# 5 · 门禁：check_visual_diversity 对新族判 PASS
# ---------------------------------------------------------------------------


class TestP3GatesPass(unittest.TestCase):
    def test_audit_figures_reports_no_rule_violation(self):
        html = render_all()
        problems = [p for p in cvd.audit_figures(html, SOURCE_MD) if p["rules"]]
        self.assertEqual(problems, [], f"新族被判错：{problems}")

    def test_cli_gate_passes(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "src.md"
            src.write_text(SOURCE_MD, encoding="utf-8")
            spec_file = tmp / "spec.json"
            spec_file.write_text(
                json.dumps({"figures": SPECS}, ensure_ascii=False), encoding="utf-8"
            )
            out = tmp / "out.md"
            subprocess.run(
                [sys.executable, str(SCRIPTS / "render_figures.py"), str(src), str(out),
                 "--spec", str(spec_file)],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", cwd=str(REPO), check=True,
            )
            r = subprocess.run(
                [sys.executable, str(SCRIPTS / "check_visual_diversity.py"), str(out),
                 "--source", str(src), "--recap"],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", cwd=str(REPO),
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("V1 metadata: OK", r.stdout)
            self.assertIn("V2 source traceability: OK", r.stdout)
            self.assertIn("V3 caption coverage: OK", r.stdout)
            self.assertIn("V4 type diversity: OK", r.stdout)
            self.assertIn("V6 zero-bitmap: OK", r.stdout)


# ---------------------------------------------------------------------------
# 6 · 语义色角色（G-05）
# ---------------------------------------------------------------------------


def _p3_css_rules() -> list[tuple[str, str]]:
    """只取 P3 新增那一段 CSS 的规则（该段没有 @media 嵌套）。"""
    marker = "v4.34 P3 新增 8 族"
    css = m2h.CSS.split(marker, 1)[1]
    return [(m.group(1).strip(), m.group(2)) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)]


class TestP3SemanticColors(unittest.TestCase):
    def test_semantic_role_variables_defined(self):
        for var in ("--fig-accent", "--fig-accent-soft", "--fig-accent-2", "--fig-accent-2-soft",
                    "--fig-ok", "--fig-ok-soft", "--fig-bad", "--fig-bad-soft", "--fig-muted"):
            self.assertIn(var + ":", m2h.CSS, f"语义色变量 {var} 未定义")

    def test_recap_theme_overrides_fig_roles(self):
        self.assertIn("--fig-accent:", m2h.RECAP_CSS, "recap 未覆盖图元语义色")
        self.assertIn("--fig-muted:", m2h.RECAP_CSS, "recap 未覆盖图元中性色")

    def test_each_family_uses_at_least_two_semantic_roles(self):
        rules = _p3_css_rules()
        for ftype, _builder, _keys, prefix in NEW_FAMILIES:
            roles = set()
            for sel, body in rules:
                if prefix in sel:
                    roles.update(re.findall(r"var\(--fig-([a-z0-9-]+)\)", body))
            self.assertGreaterEqual(
                len(roles), 2, f"{ftype} 只用了 {len(roles)} 个语义角色：{sorted(roles)}"
            )


# ---------------------------------------------------------------------------
# 7 · 图注口径（G-04）
# ---------------------------------------------------------------------------


class TestP3Caption(unittest.TestCase):
    def test_caption_wins_over_relation(self):
        item = next(s for s in SPECS if s["type"] == "实比柱")
        html = rf.render_figure(to_spec(item))
        note = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", html, re.S).group(1)
        self.assertEqual(note, "单位：亿元")
        self.assertNotIn(item["relation"], note)

    def test_caption_falls_back_to_relation_when_absent(self):
        item = next(s for s in SPECS if s["type"] == "路径链")
        html = rf.render_figure(to_spec(item))
        note = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", html, re.S).group(1)
        self.assertEqual(note, item["relation"])

    def test_caption_survives_spec_file_loading(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "src.md"
            src.write_text(SOURCE_MD, encoding="utf-8")
            spec_file = tmp / "spec.json"
            spec_file.write_text(
                json.dumps({"figures": SPECS}, ensure_ascii=False), encoding="utf-8"
            )
            specs = rf.load_spec_file(spec_file, src.read_text(encoding="utf-8"))
            item = next(s for s in SPECS if s["type"] == "阶梯递进")
            loaded = next(s for s in specs if s["data-visual-id"] == item["id"])
            self.assertEqual(loaded.get("caption"), "单位：万元；数值为口述概数")
            self.assertIn("单位：万元；数值为口述概数", rf.render_figure(loaded))


# ---------------------------------------------------------------------------
# 8 · 不退化：既有自动发现探测器的产出数不下降
# ---------------------------------------------------------------------------

LONG_DOC = Path(r"G:\study\阿伟低价引流\output\低价引流_cleaned.md")
# 基线快照（改动前后一致；改动只碰族枚举 / builder / 校验，未碰探测器）
BASE_DETECT = {
    "步骤卡": 9, "分支卡": 9, "多栏裁定": 3, "情境卡": 2, "分层架构": 1, "对照": 2,
}
BOOST_DETECT = {
    "步骤卡": 9, "分支卡": 9, "多栏裁定": 3, "情境卡": 3, "分层架构": 1, "对照": 3,
}


class TestP3NoRegression(unittest.TestCase):
    @unittest.skipUnless(LONG_DOC.exists(), "长文语料不在本机")
    def test_long_doc_detector_counts_not_decreased(self):
        md = LONG_DOC.read_text(encoding="utf-8")
        base = Counter(s["data-visual-type"] for s in rf.detect_candidates(md, boost=False))
        boost = Counter(s["data-visual-type"] for s in rf.detect_candidates(md, boost=True))
        self.assertEqual(dict(base), BASE_DETECT)
        self.assertEqual(dict(boost), BOOST_DETECT)
        self.assertGreaterEqual(sum(base.values()), sum(BASE_DETECT.values()))
        self.assertGreaterEqual(sum(boost.values()), sum(BOOST_DETECT.values()))

    def test_fixture_detector_counts_not_decreased(self):
        md = "- 甲\n- 乙\n- 丙\n\n首先做选品，然后做选词，最后做出价。\n"
        types = Counter(s["data-visual-type"] for s in rf.detect_candidates(md))
        self.assertEqual(types.get("分支卡"), 1)
        self.assertEqual(types.get("流程"), 1)


if __name__ == "__main__":
    unittest.main()
