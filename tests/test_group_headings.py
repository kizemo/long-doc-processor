"""test_group_headings.py — S2 长正文分组小标题（scripts/group_headings.py）。

覆盖：
- 解析：split_blocks / is_prose_block / collect_leaves（H4/H3/H2 叶与非叶）。
- 触发：散文段 > 6 或字数 > 900。
- LLM 输出校验：2–4 组、连续覆盖、标题 8–18 字/禁数字/禁框架词。
- 应用：H4 叶（原 H4 保留 + 同级兄弟 + intro）、H3 叶（新增 H4）、H2 叶（新增 H3）；
  intro 含数字/新术语/超长时丢弃；守恒校验（原行逐字保留 + 数值/列表/表格/术语）。
- 重编号：H2→N.、H3→N.M、H4→N.M.Z，check_numbering 通过，H1 与代码块不动。
- 密度护栏：单 H3 下 H4 ≤ 10，超限跳过/压缩并在报告标注。
- 端到端：group_document（fake LLM）成功 / 失败跳过不改正文 / limit。
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts import group_headings as gh  # noqa: E402
from scripts.heading_numbering import check_numbering  # noqa: E402


def _paras(n: int, topic: str = "人群资产") -> list[str]:
    return [f"第{i}段讲的是店铺增长与{topic}的关系，数值为{70 + i}%。" for i in range(1, n + 1)]


def _h4_doc(n: int = 8) -> str:
    body = "\n\n".join(_paras(n))
    return (
        "# 文档标题\n\n"
        "## 1. 增长质量\n\n"
        "### 1.1 高质量增长\n\n"
        "#### 1.1.1 增长表现\n\n"
        f"{body}\n"
    )


def _h3_doc(n: int = 7) -> str:
    body = "\n\n".join(_paras(n))
    return (
        "# 文档标题\n\n"
        "## 1. 增长质量\n\n"
        "### 1.1 高质量增长\n\n"
        f"{body}\n"
    )


def _h2_doc(n: int = 7) -> str:
    body = "\n\n".join(_paras(n))
    return "# 文档标题\n\n## 1. 增长质量\n\n" + body + "\n"


def _valid_plan(n: int = 8) -> dict:
    mid = n // 2
    return {"groups": [
        {"start": 1, "end": mid, "title": "增长表现取决于人群资产积累",
         "intro": "本组说明增长表现的核心指标。"},
        {"start": mid + 1, "end": n, "title": "利润平衡决定投放规模上限",
         "intro": "本组说明利润平衡与投放边界。"},
    ]}


def _fake_llm(plan: dict, calls: list | None = None):
    def fn(prompt, images, model=None):
        if calls is not None:
            calls.append(prompt)
        return json.dumps(plan, ensure_ascii=False)
    return fn


class TestParsing(unittest.TestCase):
    def test_split_blocks(self):
        lines = ["", "p1", "", "", "p2", "p2b", ""]
        self.assertEqual(gh.split_blocks(lines), [(1, 2), (4, 6)])

    def test_is_prose_block(self):
        self.assertTrue(gh.is_prose_block(["正文一段"]))
        self.assertFalse(gh.is_prose_block(["#### 标题"]))
        self.assertFalse(gh.is_prose_block(["- 列表项"]))
        self.assertFalse(gh.is_prose_block(["| a | b |"]))
        self.assertFalse(gh.is_prose_block(["> 引用"]))
        self.assertFalse(gh.is_prose_block(["```"]))
        self.assertFalse(gh.is_prose_block(["<figure>"]))
        self.assertFalse(gh.is_prose_block(["![图](x.png)"]))

    def test_collect_leaves_h4(self):
        nodes = gh.collect_leaves(_h4_doc(3))
        levels = [(n["level"], n["title"]) for n in nodes]
        self.assertEqual(levels, [(4, "1.1.1 增长表现")])
        self.assertEqual(nodes[0]["prose_count"], 3)
        self.assertIsNotNone(nodes[0]["parent_h3_idx"])

    def test_collect_leaves_h3_no_h4(self):
        nodes = gh.collect_leaves(_h3_doc(3))
        self.assertEqual([(n["level"], n["title"]) for n in nodes], [(3, "1.1 高质量增长")])

    def test_collect_leaves_h2_no_h3(self):
        nodes = gh.collect_leaves(_h2_doc(3))
        self.assertEqual([(n["level"], n["title"]) for n in nodes], [(2, "1. 增长质量")])

    def test_find_candidates_thresholds(self):
        self.assertEqual(gh.find_candidates(_h4_doc(6)), [])  # 6 段未超
        self.assertEqual(len(gh.find_candidates(_h4_doc(7))), 1)  # 7 段 > 6
        long_one = _h4_doc(1).replace("第1段讲的是", "第1段讲的是" + "字" * 900)
        self.assertEqual(len(gh.find_candidates(long_one)), 1)


class TestParseGroupPlan(unittest.TestCase):
    def _node(self, n=8):
        return {"blocks": [(0, 1)] * n, "title": "t", "level": 4}

    def test_valid_plan_with_fence(self):
        raw = "```json\n" + json.dumps(_valid_plan(8), ensure_ascii=False) + "\n```"
        plan = gh.parse_group_plan(raw, self._node(8))
        self.assertEqual(len(plan), 2)
        self.assertEqual(plan[0]["start"], 1)
        self.assertEqual(plan[1]["end"], 8)

    def test_non_contiguous_start_raises(self):
        raw = json.dumps({"groups": [
            {"start": 1, "end": 3, "title": "增长表现取决于人群资产积累"},
            {"start": 5, "end": 8, "title": "利润平衡决定投放规模上限"},
        ]}, ensure_ascii=False)
        with self.assertRaises(ValueError):
            gh.parse_group_plan(raw, self._node(8))

    def test_group_count_bounds(self):
        one = json.dumps({"groups": [
            {"start": 1, "end": 8, "title": "增长表现取决于人群资产积累"}]}, ensure_ascii=False)
        with self.assertRaises(ValueError):
            gh.parse_group_plan(one, self._node(8))
        # 上限已放宽到 H4_PER_H3_MAX(10)；11 组越界
        eleven = json.dumps({"groups": [
            {"start": i, "end": i, "title": "增长表现取决于人群资产积累"}
            for i in range(1, 12)
        ]}, ensure_ascii=False)
        with self.assertRaises(ValueError):
            gh.parse_group_plan(eleven, self._node(11))

    def test_expected_groups_mismatch_raises(self):
        raw = json.dumps(_valid_plan(8), ensure_ascii=False)
        with self.assertRaises(ValueError):
            gh.parse_group_plan(raw, self._node(8), expected_groups=3)

    def test_oral_title_rejected(self):
        self.assertIn("口语词", gh.validate_title("就是说增长表现取决于人群资产"))
        self.assertIn("口语词", gh.intro_problem("其实本组说明利润平衡与投放边界。", "利润"))

    def test_uncovered_blocks_raises(self):
        raw = json.dumps({"groups": [
            {"start": 1, "end": 4, "title": "增长表现取决于人群资产积累"},
            {"start": 5, "end": 7, "title": "利润平衡决定投放规模上限"},
        ]}, ensure_ascii=False)
        with self.assertRaises(ValueError):
            gh.parse_group_plan(raw, self._node(8))

    def test_title_validation(self):
        self.assertEqual(gh.validate_title("增长表现取决于人群资产积累"), "")
        self.assertIn("过短", gh.validate_title("增长表现"))
        self.assertIn("过长", gh.validate_title("增长表现取决于人群资产积累以及利润平衡机制"))
        self.assertIn("数字", gh.validate_title("增长表现取决于2个人群资产"))
        self.assertIn("框架词", gh.validate_title("下面我们来看增长表现如何"))
        self.assertIn("框架词", gh.validate_title("第一部分增长表现分析要点"))

    def test_bad_title_raises(self):
        raw = json.dumps({"groups": [
            {"start": 1, "end": 4, "title": "下面我们来看增长表现"},
            {"start": 5, "end": 8, "title": "利润平衡决定投放规模上限"},
        ]}, ensure_ascii=False)
        with self.assertRaises(ValueError):
            gh.parse_group_plan(raw, self._node(8))


class TestApplyAndConservation(unittest.TestCase):
    def test_apply_h4_inserts_sibling_heading_and_intro(self):
        node = gh.collect_leaves(_h4_doc(8))[0]
        plan = gh.parse_group_plan(json.dumps(_valid_plan(8), ensure_ascii=False), node)
        new_body, notes = gh.apply_plan(node, plan)
        joined = "\n".join(new_body)
        self.assertIn("#### 利润平衡决定投放规模上限", joined)
        self.assertIn("本组说明利润平衡与投放边界。", joined)
        # 第 1 组沿用原 H4，不再新增标题
        self.assertNotIn("#### 增长表现取决于人群资产积累", joined)
        self.assertEqual(len(re.findall(r"^#### ", joined, flags=re.M)), 1)
        self.assertEqual(notes, [])

    def test_apply_h3_inserts_two_h4(self):
        node = gh.collect_leaves(_h3_doc(7))[0]
        plan = gh.parse_group_plan(
            json.dumps(_valid_plan(7), ensure_ascii=False), node)
        new_body, _ = gh.apply_plan(node, plan)
        joined = "\n".join(new_body)
        self.assertEqual(len(re.findall(r"^#### ", joined, flags=re.M)), 2)
        self.assertIn("#### 增长表现取决于人群资产积累", joined)
        self.assertIn("#### 利润平衡决定投放规模上限", joined)

    def test_apply_h2_inserts_two_h3(self):
        node = gh.collect_leaves(_h2_doc(7))[0]
        plan = gh.parse_group_plan(
            json.dumps(_valid_plan(7), ensure_ascii=False), node)
        new_body, _ = gh.apply_plan(node, plan)
        joined = "\n".join(new_body)
        self.assertEqual(len(re.findall(r"^### ", joined, flags=re.M)), 2)

    def test_apply_h2_wrap_inserts_wrapper_h3_and_h4s(self):
        node = gh.collect_leaves(_h2_doc(7))[0]
        plan = gh.parse_group_plan(
            json.dumps(_valid_plan(7), ensure_ascii=False), node)
        new_body, notes = gh.apply_plan(
            node, plan,
            wrap_title="需求覆盖决定投放重心",
            wrap_intro="本部分说明需求覆盖与投放重点。")
        joined = "\n".join(new_body)
        self.assertEqual(len(re.findall(r"^### ", joined, flags=re.M)), 1)
        self.assertIn("### 需求覆盖决定投放重心", joined)
        self.assertEqual(len(re.findall(r"^#### ", joined, flags=re.M)), 2)
        self.assertEqual(notes, [])

    def test_greedy_kmin_and_limits(self):
        self.assertEqual(gh._greedy_kmin([(True, 10)] * 8), 1)
        self.assertEqual(gh._greedy_kmin([(True, 10)] * 17), 3)
        self.assertEqual(gh._greedy_kmin([(True, 1300)]), -1)

    def test_rebalance_moves_cuts_to_satisfy_limits(self):
        weights = [(True, 10)] * 10
        plan = [
            {"start": 1, "end": 9, "title": "增长表现取决于人群资产积累", "intro": ""},
            {"start": 10, "end": 10, "title": "利润平衡决定投放规模上限", "intro": ""},
        ]
        status, new_plan = gh._rebalance_plan(weights, plan)
        self.assertEqual(status, "rebalanced")
        self.assertEqual(len(new_plan), 2)
        self.assertEqual(new_plan[0]["start"], 1)
        self.assertEqual(new_plan[1]["start"], new_plan[0]["end"] + 1)
        self.assertEqual(new_plan[1]["end"], 10)
        self.assertTrue(all(g["end"] - g["start"] + 1 <= 8 for g in new_plan))
        ok_plan = [
            {"start": 1, "end": 5, "title": "增长表现取决于人群资产积累", "intro": ""},
            {"start": 6, "end": 10, "title": "利润平衡决定投放规模上限", "intro": ""},
        ]
        self.assertEqual(gh._rebalance_plan(weights, ok_plan), ("ok", None))

    def test_apply_drops_intro_with_digits(self):
        node = gh.collect_leaves(_h4_doc(8))[0]
        plan = _valid_plan(8)["groups"]
        plan[1]["intro"] = "第二组有3个核心要点。"
        new_body, notes = gh.apply_plan(node, plan)
        joined = "\n".join(new_body)
        self.assertNotIn("第二组有3个核心要点。", joined)
        self.assertTrue(any("intro 丢弃" in n for n in notes))

    def test_apply_drops_intro_with_new_term(self):
        node = gh.collect_leaves(_h4_doc(8))[0]
        plan = _valid_plan(8)["groups"]
        plan[1]["intro"] = "本组引入全新术语量子纠缠。"
        new_body, notes = gh.apply_plan(node, plan, terms=["人群资产", "量子纠缠"])
        joined = "\n".join(new_body)
        self.assertNotIn("量子纠缠", joined)
        self.assertTrue(any("主题" in n or "术语" in n for n in notes))

    def test_conservation_ok_on_insertions(self):
        orig = _paras(3)
        new = orig[:2] + ["", "新增观点小标题说明段。", ""] + orig[2:]
        ok, why = gh.verify_conservation(orig, new)
        self.assertTrue(ok, why)

    def test_conservation_detects_changed_line(self):
        orig = ["第1段讲的是人群资产。", "第2段讲的是利润。"]
        new = ["第1段讲的是人群资产。", "第2段讲的是成本。"]
        ok, why = gh.verify_conservation(orig, new)
        self.assertFalse(ok)
        self.assertIn("逐字保留", why)

    def test_conservation_detects_numeric_change(self):
        orig = ["增长70%的关键。"]
        new = ["增长70%的关键。", "", "新增段落提到80%。"]
        ok, why = gh.verify_conservation(orig, new)
        self.assertFalse(ok)
        self.assertIn("数值", why)

    def test_conservation_detects_list_and_table_change(self):
        orig = ["正文一段。"]
        ok, why = gh.verify_conservation(orig, ["正文一段。", "- 新增列表项"])
        self.assertFalse(ok)
        self.assertIn("列表", why)
        ok2, why2 = gh.verify_conservation(orig, ["正文一段。", "| a | b |"])
        self.assertFalse(ok2)
        self.assertIn("表格", why2)

    def test_conservation_detects_term_change(self):
        orig = ["人群资产决定投放。"]
        ok, why = gh.verify_conservation(
            orig, ["人群资产决定投放。", "还要看方法论。"], terms=["人群资产", "方法论"])
        self.assertFalse(ok)
        self.assertIn("术语", why)

    def test_intro_problem(self):
        self.assertEqual(gh.intro_problem("本组说明利润平衡与投放边界。", "利润平衡"), "")
        self.assertIn("数字", gh.intro_problem("本组有2个要点。", "利润"))
        self.assertIn("超长", gh.intro_problem("字" * 90, "利润"))
        self.assertIn("过短", gh.intro_problem("太短", "利润"))
        self.assertIn("术语", gh.intro_problem("引入量子纠缠概念。", "人群资产", terms=["量子纠缠"]))


class TestRenumber(unittest.TestCase):
    def test_renumber_basic_and_check_passes(self):
        text = (
            "# 文档标题\n\n"
            "## 增长质量\n\n"
            "### 高质量增长\n\n"
            "#### 原小节A\n\n"
            "正文。\n\n"
            "#### 新增小节B\n\n"
            "正文。\n"
        )
        out = gh.renumber_headings_text(text)
        self.assertIn("# 文档标题", out)
        self.assertIn("## 1. 增长质量", out)
        self.assertIn("### 1.1 高质量增长", out)
        self.assertIn("#### 1.1.1 原小节A", out)
        self.assertIn("#### 1.1.2 新增小节B", out)
        self.assertEqual(check_numbering(out), [])

    def test_renumber_skips_code_fence(self):
        text = "## 1. 章\n\n```\n## 代码里的井号\n```\n\n正文。\n"
        out = gh.renumber_headings_text(text)
        self.assertIn("## 代码里的井号", out)
        self.assertEqual(check_numbering(out), [])


class TestGroupDocument(unittest.TestCase):
    def test_h4_end_to_end(self):
        text = _h4_doc(8)
        terms = ["人群资产"]
        res = gh.group_document(text, llm_fn=_fake_llm(_valid_plan(8)), workers=1, terms=terms)
        self.assertEqual(res["summary"]["applied"], 1)
        self.assertEqual(res["summary"]["skipped"], 0)
        self.assertEqual(res["summary"]["added_headings"], 1)
        out = res["text"]
        self.assertIn("#### 1.1.2 利润平衡决定投放规模上限", out)
        self.assertIn("#### 1.1.1 增长表现", out)
        for p in _paras(8):
            self.assertIn(p, out)
        self.assertEqual(check_numbering(out), [])
        self.assertEqual(res["numbering_issues"], [])
        report = gh.render_report(res, "2026-12-27")
        self.assertIn("已分组：1", report)
        self.assertIn("利润平衡决定投放规模上限", report)

    def test_llm_failure_skips_and_does_not_change_body(self):
        text = _h4_doc(8)

        def bad_llm(prompt, images, model=None):
            return "不是 JSON"

        res = gh.group_document(text, llm_fn=bad_llm, workers=1)
        self.assertEqual(res["summary"]["applied"], 0)
        self.assertEqual(res["summary"]["skipped"], 1)
        self.assertEqual(res["text"], text)
        self.assertTrue(res["items"][0]["error"])

    def test_h3_and_h2_leaves(self):
        res3 = gh.group_document(_h3_doc(7), llm_fn=_fake_llm(_valid_plan(7)), workers=1)
        self.assertEqual(res3["summary"]["applied"], 1)
        self.assertEqual(res3["summary"]["added_headings"], 2)
        self.assertIn("#### 1.1.1 增长表现取决于人群资产积累", res3["text"])
        self.assertIn("#### 1.1.2 利润平衡决定投放规模上限", res3["text"])
        self.assertEqual(check_numbering(res3["text"]), [])

        res2 = gh.group_document(_h2_doc(7), llm_fn=_fake_llm(_valid_plan(7)), workers=1)
        self.assertEqual(res2["summary"]["applied"], 1)
        self.assertIn("### 1.1 增长表现取决于人群资产积累", res2["text"])
        self.assertIn("### 1.2 利润平衡决定投放规模上限", res2["text"])
        self.assertEqual(check_numbering(res2["text"]), [])

    def test_h4_density_guard_skips_when_full(self):
        # 同一 H3 下已有 10 个 H4（触及 H4_PER_H3_MAX），再大的 H4 也不能拆
        heads = "\n\n".join(
            f"#### 1.1.{i} 小节{i}\n\n短正文。" for i in range(1, 10)
        )
        big = "#### 1.1.10 长小节\n\n" + "\n\n".join(_paras(8))
        text = f"## 1. 章\n\n### 1.1 节\n\n{heads}\n\n{big}\n"
        res = gh.group_document(text, llm_fn=_fake_llm(_valid_plan(8)), workers=1)
        self.assertEqual(res["summary"]["applied"], 0)
        self.assertEqual(res["summary"]["skipped"], 1)
        self.assertIn("H4 护栏", res["items"][0]["error"])

    def test_limit_processes_first_n(self):
        # 两个候选节
        text = _h4_doc(8).replace(
            "\n\n#### 1.1.1 增长表现",
            "\n\n#### 1.1.0 前置小节\n\n" + "\n\n".join(_paras(7)) + "\n\n#### 1.1.1 增长表现",
        )
        res = gh.group_document(text, llm_fn=_fake_llm(_valid_plan(7)), workers=1, limit=1)
        self.assertEqual(res["summary"]["candidates"], 2)
        self.assertEqual(res["summary"]["selected"], 1)
        self.assertEqual(len(res["items"]), 1)

    def test_title_retry_uses_feedback(self):
        calls: list[str] = []

        def llm(prompt, images, model=None):
            calls.append(prompt)
            if len(calls) == 1:
                return json.dumps({"groups": [
                    {"start": 1, "end": 3, "title": "增长表现取决于人群资产积累"},
                    {"start": 4, "end": 8, "title": "下面我们来看利润平衡"},
                ]}, ensure_ascii=False)
            return json.dumps(_valid_plan(8), ensure_ascii=False)

        res = gh.group_document(_h4_doc(8), llm_fn=llm, workers=1)
        self.assertEqual(res["summary"]["applied"], 1)
        self.assertEqual(len(calls), 2)
        self.assertIn("上一次输出被拒绝", calls[1])

    def test_h2_falls_back_to_wrap_when_h3_budget_tight(self):
        # 19 个 H3 已把 H3 预算（20）占到只剩 1；H2 叶需 2 组 ⇒ 降级为包裹 H3 + 两个 H4
        small_h3s = "\n\n".join(
            f"### 1.{i} 小节{i}\n\n短正文。" for i in range(1, 20)
        )
        big = "## 2. 大章\n\n" + "\n\n".join(_paras(9)) + "\n"
        text = f"## 1. 章\n\n{small_h3s}\n\n{big}"

        def llm(prompt, images, model=None):
            if "上级标题" in prompt:
                return json.dumps({"title": "大章需求覆盖的要点拆解",
                                   "intro": "本部分说明大章的核心做法。"},
                                  ensure_ascii=False)
            return json.dumps({"groups": [
                {"start": 1, "end": 4, "title": "增长表现取决于人群资产积累"},
                {"start": 5, "end": 9, "title": "利润平衡决定投放规模上限"},
            ]}, ensure_ascii=False)

        res = gh.group_document(text, llm_fn=llm, workers=1)
        self.assertEqual(res["summary"]["h2_mode"], "wrap")
        self.assertEqual(res["summary"]["applied"], 1)
        self.assertEqual(res["summary"]["h3_remaining"], 0)
        out = res["text"]
        self.assertIn("### 2.1 大章需求覆盖的要点拆解", out)
        self.assertIn("#### 2.1.1 增长表现取决于人群资产积累", out)
        self.assertIn("#### 2.1.2 利润平衡决定投放规模上限", out)
        self.assertEqual(check_numbering(out), [])

    def test_h3_split_creates_sibling_h3_for_dense_h4(self):
        small = "\n\n".join(f"#### 1.1.{i} 小节{i}\n\n短正文。" for i in range(1, 9))
        big = "\n\n".join(
            f"#### 1.1.{i} 长小节{i}\n\n" + "\n\n".join(_paras(10))
            for i in range(9, 12)
        )
        text = f"## 1. 章\n\n### 1.1 节\n\n{small}\n\n{big}\n"

        def llm(prompt, images, model=None):
            if "上级标题" in prompt:
                return json.dumps({
                    "title": "后半部分投入与产出的判断要点",
                    "intro": "本部分说明后半部分投入与产出的判断要点。"},
                    ensure_ascii=False)
            return json.dumps({"groups": [
                {"start": 1, "end": 5, "title": "增长表现取决于人群资产积累"},
                {"start": 6, "end": 10, "title": "利润平衡决定投放规模上限"},
            ]}, ensure_ascii=False)

        res = gh.group_document(text, llm_fn=llm, workers=1)
        self.assertEqual(res["summary"]["h3_split"], 1)
        self.assertEqual(res["summary"]["applied"], 3)
        out = res["text"]
        self.assertIn("### 1.2 后半部分投入与产出的判断要点", out)
        self.assertEqual(check_numbering(out), [])

    def test_bad_boundaries_fall_back_to_deterministic_split(self):
        def llm(prompt, images, model=None):
            if "已由脚本切成" in prompt:
                return json.dumps({"groups": [
                    {"title": "增长表现取决于人群资产积累", "intro": "本部分说明增长判断。"},
                    {"title": "利润平衡决定投放规模上限", "intro": "本部分说明利润约束。"},
                ]}, ensure_ascii=False)
            return json.dumps({"groups": [
                {"start": 1, "end": 6, "title": "增长表现取决于人群资产积累"},
                {"start": 4, "end": 8, "title": "利润平衡决定投放规模上限"},
            ]}, ensure_ascii=False)

        res = gh.group_document(_h4_doc(8), llm_fn=llm, workers=1)
        self.assertEqual(res["summary"]["applied"], 1)
        out = res["text"]
        self.assertIn("利润平衡决定投放规模上限", out)
        self.assertEqual(check_numbering(out), [])

    def test_intro_dropped_when_group_would_exceed_g21_limit(self):
        node = [n for n in gh.collect_leaves(_h4_doc(16)) if n["level"] == 4][0]
        plan = [
            {"start": 1, "end": 8, "title": "增长表现取决于人群资产积累", "intro": ""},
            {"start": 9, "end": 16, "title": "利润平衡决定投放规模上限",
             "intro": "本部分说明核心做法。"},
        ]
        new_body, notes = gh.apply_plan(node, plan)
        self.assertNotIn("本部分说明核心做法。", "\n".join(new_body))
        self.assertTrue(any("intro 省略" in n for n in notes))

    def test_cli_rejects_same_src_dst(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "a.md"
            p.write_text(_h4_doc(8), encoding="utf-8")
            rc = gh.main([str(p), str(p)])
            self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
