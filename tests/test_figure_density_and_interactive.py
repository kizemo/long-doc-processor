#!/usr/bin/env python3
"""test_figure_density_and_interactive.py — v4.29 P2-2 / P2-3 / P4-1 / P4-2

覆盖四组契约：

1. **P4-1（消除 KeyError）**：族没有 builder ⇒ `render_figure()` 返回空串、不抛异常；
   `build_output()` 记 `SKIP_NO_BUILDER` 并**继续渲染其余图元**。
2. **P4-2（交互族纯 CSS builder）**：折叠 / 切换 / 提示三个 kind 都能渲染；
   产物零 `<script>` / `on*=` / `javascript:`；基础 CSS 无 `:has()`、类名无 `fig-fold`。
3. **P2-2（长文密度下限）**：`--min-figures-per-800-chars` 生效并如实报告缺口；
   `count_body_chars()` / `density_requirement()` 是唯一口径（门禁侧复用）。
4. **P2-3（提升自动发现命中率）**：新探测器逐个「正例 + 负例」；
   补齐档只补密度，不放宽溯源标准。
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts import markdown_to_html as m2h  # noqa: E402
from scripts import render_figures as rf  # noqa: E402

REPO = Path(_ROOT)
SCRIPTS = REPO / "scripts"

# check_recap.py R8 的门禁正则（交互族必须过）
EVENT_ATTR_RE = re.compile(r"\son[a-z]+\s*=\s*[\"']", re.I)
JS_URL_RE = re.compile(r"(?:src|href|action|data)\s*=\s*[\"']\s*javascript\s*:", re.I)
SCRIPT_RE = re.compile(r"<script\b", re.I)


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / "render_figures.py"), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(REPO),
    )


def detected_types(md: str, boost: bool = False) -> list[str]:
    return [s["data-visual-type"] for s in rf.detect_candidates(md, boost=boost)]


def base_spec(ftype: str, source: str, data: dict, **kw) -> dict:
    spec = {
        "data-visual-id": kw.get("fid", "x-1"),
        "data-visual-type": ftype,
        "data-visual-title": kw.get("title", "标题"),
        "data-visual-relation": kw.get("relation", "关系"),
        "data-visual-source": source,
        "data": data,
    }
    spec.update(kw.get("extra", {}))
    return spec


# ---------------------------------------------------------------------------
# P4-1：族没有 builder 不许炸
# ---------------------------------------------------------------------------


class TestP4BuilderSafety(unittest.TestCase):
    def test_unknown_family_returns_empty_instead_of_keyerror(self):
        spec = base_spec("不存在的族", "源文逐字子串", {})
        self.assertEqual(rf.render_figure(spec), "")

    def test_build_output_skips_missing_builder_and_keeps_others(self):
        md = "第一段内容。\n\n第二段内容。\n"
        specs = [
            base_spec(
                "叙事块",
                "第一段内容。",
                {"quote": "第一段内容。"},
                fid="a-1",
                extra={"_anchor": 0, "_end": 1, "_auto": True},
            ),
            base_spec(
                "步骤卡",
                "第二段内容。",
                {"steps": [{"title": "一"}, {"title": "二"}, {"title": "三"}]},
                fid="b-1",
                extra={"_anchor": 2, "_end": 3, "_auto": True},
            ),
        ]
        saved = rf.BUILDERS.pop("叙事块")
        try:
            out, report = rf.build_output(md, specs, False)
        finally:
            rf.BUILDERS["叙事块"] = saved
        statuses = [r.get("status") for r in report]
        self.assertIn("SKIP_NO_BUILDER", statuses)
        self.assertIn("OK", statuses)
        # 缺 builder 的那个不产出图元，另一个照常产出
        self.assertEqual(out.count("<figure"), 1)
        self.assertIn("SKIP_NO_BUILDER", json.dumps(report, ensure_ascii=False))

    def test_all_figure_types_have_a_builder(self):
        missing = [t for t in rf.FIG_TYPES if t not in rf.BUILDERS]
        self.assertEqual(missing, [], f"这些族没有 builder：{missing}")


# ---------------------------------------------------------------------------
# P4-2：交互族（纯 CSS，零脚本）
# ---------------------------------------------------------------------------


class TestP4Interactive(unittest.TestCase):
    def _spec(self, kind: str, data: dict) -> dict:
        return base_spec("交互", "靠人力巡检", {"kind": kind, **data}, fid=f"inter-{kind}")

    def test_interactive_kinds_render(self):
        self.assertEqual(set(rf.INTERACTIVE_KINDS), {"折叠", "切换", "提示"})
        fold = rf.render_figure(self._spec("折叠", {"summary": "两种巡检方式", "items": [{"title": "人工", "text": "费人力"}]}))
        self.assertIn("<details", fold)
        self.assertIn("fig-inter-fold", fold)
        self.assertIn("<summary>", fold)

        toggle = rf.render_figure(self._spec("切换", {"label": "切换到新做法", "off": "靠人力巡检", "on": "机器人自主巡检"}))
        self.assertIn('type="checkbox"', toggle)
        self.assertIn("fig-inter-switch-label", toggle)
        self.assertIn('for="fig-inter-', toggle)

        hint = rf.render_figure(self._spec("提示", {"tips": [{"label": "口径", "text": "单位为次/天"}]}))
        self.assertIn("fig-inter-tip", hint)
        self.assertIn('tabindex="0"', hint)

    def test_interactive_output_is_script_free(self):
        for kind, data in (
            ("折叠", {"summary": "标题", "items": [{"title": "a", "text": "b"}]}),
            ("切换", {"label": "切", "off": "off态", "on": "on态"}),
            ("提示", {"tips": [{"label": "a", "text": "b"}]}),
        ):
            html = rf.render_figure(self._spec(kind, data))
            self.assertIsNone(SCRIPT_RE.search(html), f"{kind} 出现了 <script>")
            self.assertIsNone(EVENT_ATTR_RE.search(html), f"{kind} 出现了内联事件")
            self.assertIsNone(JS_URL_RE.search(html), f"{kind} 出现了 javascript: URL")

    def test_base_css_avoids_has_and_fig_fold(self):
        css = m2h.CSS
        self.assertNotIn(":has(", css, "基础 CSS 不得使用 :has()（长文路径契约）")
        self.assertNotIn("fig-fold", css, "基础 CSS 类名不得含 fig-fold（长文路径契约）")
        self.assertIn(".fig-inter-fold", css)
        self.assertIn(".fig-inter-switch:checked ~", css)
        self.assertIn("@media print", css)
        self.assertIn("@media (max-width: 560px)", css)

    def test_validate_rejects_unknown_kind_and_missing_states(self):
        self.assertTrue(rf.validate_spec(self._spec("未知", {"summary": "x"})))
        self.assertTrue(rf.validate_spec(self._spec("切换", {"label": "切", "off": "a"})))
        self.assertTrue(rf.validate_spec(self._spec("折叠", {})))
        self.assertEqual(rf.validate_spec(self._spec("切换", {"label": "切", "off": "a", "on": "b"})), "")


# ---------------------------------------------------------------------------
# P2-2：长文密度下限
# ---------------------------------------------------------------------------


class TestP2Density(unittest.TestCase):
    def test_count_body_chars_excludes_raw_html_lines(self):
        md = "# 标题\n\n正文内容\n\n<figure class=\"figbox\"></figure>\n"
        chars = rf.count_body_chars(md)
        # 非空白字符数（含 markdown 标记），但原始 HTML 行整行剔除
        self.assertEqual(chars, len("#标题正文内容"))
        # 幂等：加图元行不抬高字数 ⇒ 密度下限不随图元数漂移
        self.assertEqual(chars, rf.count_body_chars("# 标题\n\n正文内容\n"))

    def test_density_requirement_math_and_switch(self):
        md = "字" * 1601
        req = rf.density_requirement(md, 800)
        self.assertTrue(req["enabled"])
        self.assertEqual(req["chars"], 1601)
        self.assertEqual(req["required"], math.ceil(1601 / 800))
        off = rf.density_requirement(md, 0)
        self.assertFalse(off["enabled"])
        self.assertEqual(off["required"], 0)

    def test_cli_reports_density_gap(self, tmp_path=None):
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            md = tmp / "long.md"
            body = "这是一段没有任何结构的长文。" * 100
            md.write_text(body, encoding="utf-8")
            out = tmp / "out.md"
            rep = tmp / "rep.md"
            r = run_cli(str(md), str(out), "--report", str(rep), "--min-figures-per-800-chars", "800")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            required = math.ceil(rf.count_body_chars(body) / 800)
            self.assertIn("[INFO] density:", r.stdout)
            self.assertIn(f"required={required}", r.stdout)
            self.assertIn(f"gap={required}", r.stdout)
            report = rep.read_text(encoding="utf-8")
            self.assertIn("## 密度下限", report)
            self.assertIn("缺口", report)
            self.assertIn("未达下限", report)

    def test_cli_density_achieved_and_switch_off(self):
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            md = tmp / "small.md"
            md.write_text("- 甲\n- 乙\n- 丙\n", encoding="utf-8")
            out = tmp / "out.md"
            rep = tmp / "rep.md"
            r = run_cli(str(md), str(out), "--report", str(rep), "--min-figures-per-800-chars", "100")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("gap=0", r.stdout)
            self.assertIn("已达标", rep.read_text(encoding="utf-8"))
            self.assertEqual(rf._count_figures(out.read_text(encoding="utf-8")), 1)

            r2 = run_cli(str(md), str(out), "--min-figures-per-800-chars", "0")
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            self.assertIn("density: disabled", r2.stdout)

    def test_max_figures_explicit_is_a_hard_cap(self):
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            md = tmp / "many.md"
            md.write_text("".join(f"- 甲{i}\n- 乙{i}\n- 丙{i}\n\n" for i in range(10)), encoding="utf-8")
            out = tmp / "out.md"
            r = run_cli(str(md), str(out), "--max-figures", "3")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("figures=3", r.stdout)

    def test_density_gap_report_only_and_explicit_cap_conflict(self):
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            md = tmp / "long.md"
            body = "这是一段没有任何结构的长文。" * 100
            md.write_text(body, encoding="utf-8")
            required = math.ceil(rf.count_body_chars(body) / 800)
            self.assertGreaterEqual(required, 2)
            out = tmp / "out.md"
            rep = tmp / "rep.md"
            r = run_cli(
                str(md), str(out), "--report", str(rep), "--max-figures", "1"
            )
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("report-only", r.stdout)
            self.assertIn(
                f"cap_conflict(explicit cap 1 < required {required})", r.stdout
            )
            report = rep.read_text(encoding="utf-8")
            self.assertIn("report-only", report)
            self.assertIn("上限冲突", report)
            self.assertIn(f"显式上限 1 < 密度下限 {required}", report)

            # 纯函数口径：显式上限冲突 / 普通缺口 / 达标 / 关闭
            v = rf.density_verdict(
                {"enabled": True, "required": 5}, out_figs=2, cap=2, cap_explicit=True
            )
            self.assertEqual(v["status"], "cap_conflict_report_only")
            self.assertTrue(v["report_only"])
            self.assertTrue(v["cap_conflict"])
            self.assertEqual(v["gap"], 3)
            v2 = rf.density_verdict(
                {"enabled": True, "required": 5}, out_figs=2, cap=12, cap_explicit=False
            )
            self.assertEqual(v2["status"], "gap_report_only")
            self.assertFalse(v2["cap_conflict"])
            self.assertEqual(
                rf.density_verdict({"enabled": False, "required": 0}, 0, 12, False)["status"],
                "disabled",
            )
            self.assertEqual(
                rf.density_verdict({"enabled": True, "required": 3}, 3, 12, False)["status"],
                "met",
            )


class TestCaptionContract(unittest.TestCase):
    def test_caption_fallback_chain(self):
        import tempfile

        md = "段落内容在这里。\n"
        with tempfile.TemporaryDirectory() as td:
            spec_file = Path(td) / "figs.json"
            spec_file.write_text(
                json.dumps(
                    {
                        "figures": [
                            {
                                "id": "c-1",
                                "type": "步骤卡",
                                "title": "标题",
                                "relation": "关系",
                                "source": "段落内容在这里。",
                                "caption": "口径：单位=次/天",
                                "note": "注释",
                                "data": {"steps": [{"title": "一"}, {"title": "二"}, {"title": "三"}]},
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            specs = rf.load_spec_file(spec_file, md)
            html = rf.render_figure(specs[0])
            self.assertIn("口径：单位=次/天", html)
            self.assertNotIn(">注释<", html)

            # 无 caption ⇒ 回落 relation
            spec_file.write_text(
                json.dumps(
                    {
                        "figures": [
                            {
                                "id": "c-2",
                                "type": "步骤卡",
                                "title": "标题",
                                "relation": "关系文案",
                                "source": "段落内容在这里。",
                                "data": {"steps": [{"title": "一"}, {"title": "二"}, {"title": "三"}]},
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            specs = rf.load_spec_file(spec_file, md)
            html = rf.render_figure(specs[0])
            self.assertIn("关系文案", html)
            self.assertEqual(specs[0].get("caption", ""), "")


# ---------------------------------------------------------------------------
# P2-3：新探测器（正例 + 负例）
# ---------------------------------------------------------------------------


class TestP2Detectors(unittest.TestCase):
    def test_plain_list_to_branch_cards(self):
        self.assertIn("分支卡", detected_types("- 甲\n- 乙\n- 丙\n"))
        # 负例：只有 2 条 ⇒ 不够「纯清单 ≥3」
        self.assertEqual(detected_types("- 甲\n- 乙\n"), [])

    def test_label_colon_list_to_context_cards(self):
        md = "- 标签A：说明A\n- 标签B：说明B\n- 标签C：说明C\n"
        self.assertIn("情境卡", detected_types(md))
        # 负例：只有 2 条「标签：说明」⇒ 基础档不认领
        self.assertNotIn("情境卡", detected_types("- 标签A：说明A\n- 标签B：说明B\n"))

    def test_metric_value_list_to_ledger(self):
        md = "- 曝光量：1000\n- 点击量：200\n- 转化率：5%\n"
        self.assertIn("账本铭牌", detected_types(md))
        # 负例：值不是数值 ⇒ 不出铭牌
        self.assertNotIn("账本铭牌", detected_types("- 曝光量：一千\n- 点击量：两百\n- 转化率：高\n"))

    def test_quote_to_narrative(self):
        md = "前言一句。\n\n> 这是一句足够长的引述内容用于测试叙事块。\n> —— 王振\n"
        self.assertIn("叙事块", detected_types(md))
        # 负例：文档首行的引用块（recap kicker 约定）⇒ 不出图
        self.assertEqual(detected_types("> 这是一句足够长的引述内容用于测试。\n\n后面是正文。\n"), [])
        # 负例：引述太短
        self.assertEqual(detected_types("前言一句。\n\n> 太短\n"), [])

    def test_ordinal_paragraph_to_flow(self):
        md = "首先做选品，然后做选词，最后做出价。\n"
        self.assertIn("流程", detected_types(md))
        # 负例：序数标记不足 3 个
        self.assertEqual(detected_types("首先选品，其次选词。\n"), [])

    def test_compare_sentence_to_compare(self):
        md = (
            "手动巡检 vs 自动巡检。手动巡检费人力。手动巡检容易漏检。"
            "自动巡检效率高。自动巡检可排期。\n"
        )
        self.assertIn("对照", detected_types(md))
        # 负例：只有对照句、没有两侧条目 ⇒ 不出图
        self.assertEqual(detected_types("手动巡检 vs 自动巡检。\n"), [])

    def test_left_right_sentence_to_multi_column(self):
        md = "整体界面分为两部分：左侧是对话区，右侧是电商浏览器。\n"
        self.assertIn("多栏裁定", detected_types(md))
        # 负例：只有左侧
        self.assertEqual(detected_types("左侧是对话区，仅此而已。\n"), [])

    def test_circled_numbers_to_steps(self):
        self.assertIn("步骤卡", detected_types("①打开后台 ②配置参数 ③提交审核\n"))
        # 负例：圈号不足 3 个
        self.assertEqual(detected_types("①打开后台 ②配置参数\n"), [])

    def test_bold_points_to_context_cards(self):
        md = "**要点一**：先看销量\n**要点二**：再定出价\n"
        self.assertIn("情境卡", detected_types(md))
        # 负例：只有 1 条加粗要点
        self.assertEqual(detected_types("**要点一**：先看销量\n"), [])

    def test_terms_paragraph_is_boost_only(self):
        md = "缓存：减少请求。队列：削峰。索引：加速查询。\n"
        self.assertEqual(detected_types(md), [], "基础档不应命中术语段")
        self.assertIn("情境卡", detected_types(md, boost=True))

    def test_small_table_is_boost_only(self):
        md = "| 维度 | 说明 |\n|---|---|\n| 成本 | 一次性投入 |\n| 收益 | 长期回收 |\n"
        self.assertEqual(detected_types(md), [], "基础档要求表体 ≥3 行")
        self.assertIn("对照", detected_types(md, boost=True))

    def test_idempotent_no_new_figure_after_existing_figure(self):
        md = "段落内容在这里。\n\n<figure class=\"figbox\" data-visual-id=\"old\"></figure>\n"
        self.assertEqual(detected_types(md), [], "已有图元的块不得重复出图")

    def test_boost_never_relaxes_source_standard(self):
        md = "缓存：减少请求。队列：削峰。索引：加速查询。\n"
        for spec in rf.detect_candidates(md, boost=True):
            self.assertIn(spec["data-visual-source"], md, "溯源必须逐字命中")


if __name__ == "__main__":
    unittest.main()
