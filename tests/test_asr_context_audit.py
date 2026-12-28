"""test_asr_context_audit.py — S1 语境级 ASR 误听审查（scripts/asr_context_audit.py）。

覆盖：
- 候选挖掘：已知错词规则（含 context 过滤）/ 近形术语（编辑距离 ≤1，排除术语子串）/
  低频数字句 n-gram；排序（known_rule 优先）。
- LLM 判定解析：代码围栏 JSON、null/无/正常 → None、非法置信度降级 low、坏响应抛错。
- 证据门槛：规则 / 术语表命中 / AI 笔记逐字出现 / 近邻+证据逐字在语境；含数字一律拒绝。
- 应用：高置信+硬证据自动改；低/中置信或高置信无证据 → 待回听；命中全在标题行 → 必须修；
  数值 token 守恒被破坏 → 回退并标必须修；正常词 → normal。
- 报告：三段表 + 待回听清单表头；项目级 yaml 回写去重。
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts import asr_context_audit as aca  # noqa: E402


class TestUtilities(unittest.TestCase):
    def test_num_tokens(self):
        self.assertEqual(aca.num_tokens("增长70%，做到 1,200 单"), {"70%", "1200"})

    def test_new_digits(self):
        self.assertTrue(aca.new_digits("方法论2"))
        self.assertFalse(aca.new_digits("方法论"))

    def test_parse_judgment_fenced_json(self):
        raw = '```json\n{"from":"双法论","to":"方法论","confidence":"high","evidence":"原句","reason":"近音"}\n```'
        j = aca.parse_judgment(raw)
        self.assertEqual(j["from"], "双法论")
        self.assertEqual(j["to"], "方法论")
        self.assertEqual(j["confidence"], "high")

    def test_parse_judgment_null_like_to(self):
        for null_word in ("null", "None", "无", "正常", ""):
            raw = json.dumps({"from": "某词", "to": null_word, "confidence": "high"}, ensure_ascii=False)
            j = aca.parse_judgment(raw)
            self.assertIsNone(j["to"], null_word)

    def test_parse_judgment_bad_confidence_downgrades(self):
        j = aca.parse_judgment('{"from":"某词","to":"正词","confidence":"very-high"}')
        self.assertEqual(j["confidence"], "low")

    def test_parse_judgment_rejects_garbage(self):
        with self.assertRaises(ValueError):
            aca.parse_judgment("完全不是 JSON")
        with self.assertRaises(ValueError):
            aca.parse_judgment("")


class TestMining(unittest.TestCase):
    def test_mine_known_rule_respects_context(self):
        text = "店铺增长要看双法论。" + "填充" * 30 + "。\n另一处双法论与增长无关也太远了吧。"
        rules = [{"from": "双法论", "to": "方法论", "context": "店铺增长"}]
        found = aca.mine_known_rule(text, rules)
        self.assertIn("双法论", found)
        self.assertEqual(found["双法论"]["rule_to"], "方法论")
        self.assertEqual(found["双法论"]["rule_context"], "店铺增长")
        self.assertEqual(found["双法论"]["count"], 1)

    def test_mine_near_terms_edit_distance_one(self):
        text = "店主说双法论至少应能支持70%的店铺增长，人均资产也很关键。"
        terms = ["方法论", "人群资产"]
        found = aca.mine_near_terms(text, terms)
        self.assertIn("双法论", found)
        self.assertIn("方法论", found["双法论"]["suggestions"])
        self.assertIn("人均资产", found)
        self.assertIn("人群资产", found["人均资产"]["suggestions"])

    def test_mine_near_terms_skips_term_substrings(self):
        text = "人群资产决定投放边界。"
        found = aca.mine_near_terms(text, ["人群资产"])
        # "群资产" 等是正确术语的子串，不应成为候选
        self.assertNotIn("群资产", found)
        self.assertNotIn("人群资", found)

    def test_mine_near_terms_freq_cap(self):
        text = "双法论" * 9
        found = aca.mine_near_terms(text, ["方法论"], max_freq=8)
        self.assertNotIn("双法论", found)

    def test_mine_candidates_prioritizes_known_rule(self):
        text = "店铺增长看双法论。\n" + "人群资产决定投放。" * 2
        rules = [{"from": "双法论", "to": "方法论", "context": ""}]
        terms = ["方法论", "人群资产"]
        cands = aca.mine_candidates(text, rules, terms)
        self.assertEqual(cands[0]["from"], "双法论")
        self.assertIn("known_rule", cands[0]["triggers"])

    def test_mine_low_freq_numeric(self):
        text = "结论是归本值达到 70%，所以要看归本值。"
        found = aca.mine_low_freq_numeric(text, set(), max_freq=3)
        self.assertTrue(any("归本值" in w for w in found) or found != {})


class TestEvidenceGate(unittest.TestCase):
    def _cand(self, **kw):
        c = aca._new_cand("双法论")
        c.update(kw)
        return c

    def test_rule_to_is_hard_evidence(self):
        c = self._cand(rule_to="方法论", suggestions=["方法论"])
        ok, kind = aca.has_hard_evidence(c, {"to": "方法论"}, ["方法论"])
        self.assertTrue(ok)
        self.assertIn("已知错词规则", kind)

    def test_term_hit(self):
        c = self._cand()
        ok, kind = aca.has_hard_evidence(c, {"to": "方法论"}, ["方法论"])
        self.assertTrue(ok)
        self.assertEqual(kind, "术语表命中")

    def test_note_exact(self):
        c = self._cand()
        ok, kind = aca.has_hard_evidence(c, {"to": "方法论"}, [], note_text="AI 笔记：方法论很重要")
        self.assertTrue(ok)
        self.assertEqual(kind, "AI 笔记逐字出现")

    def test_near_term_requires_evidence_in_context(self):
        c = self._cand(suggestions=["方法论"], contexts=["这里讲方法论与增长"])
        ok, kind = aca.has_hard_evidence(
            c, {"to": "方法论", "evidence": "方法论与增长"}, [], note_text="")
        self.assertTrue(ok)
        self.assertEqual(kind, "同音近邻+语境自洽")

        c2 = self._cand(suggestions=["方法论"], contexts=["这里只提双法论"])
        ok2, _ = aca.has_hard_evidence(
            c2, {"to": "方法论", "evidence": "语境外的话"}, [], note_text="")
        self.assertFalse(ok2)

    def test_digits_in_to_rejected(self):
        c = self._cand(rule_to="方法论2")
        ok, _ = aca.has_hard_evidence(c, {"to": "方法论2"}, ["方法论2"])
        self.assertFalse(ok)

    def test_no_evidence(self):
        c = self._cand()
        ok, _ = aca.has_hard_evidence(c, {"to": "随便一个词"}, [])
        self.assertFalse(ok)


class TestReplaceAndApply(unittest.TestCase):
    def test_replace_in_body_covers_heading_and_skips_fence(self):
        text = "# 标题双法论\n\n正文双法论出现。\n\n```\n双法论\n```\n"
        new_text, replaced, heading_hits = aca.replace_in_body(text, "双法论", "方法论")
        self.assertEqual(replaced, 2)
        self.assertEqual(heading_hits, 1)
        self.assertIn("# 标题方法论", new_text)
        self.assertIn("正文方法论出现", new_text)
        self.assertIn("```\n双法论\n```", new_text)
        # 标题层级 # 数不变
        self.assertTrue(new_text.startswith("# 标题方法论"))

    def test_replace_in_body_with_context_window(self):
        text = "店铺增长看双法论。\n" + "填充" * 30 + "\n另一个双法论不相关。\n"
        new_text, replaced, _ = aca.replace_in_body(text, "双法论", "方法论", context="店铺增长")
        self.assertEqual(replaced, 1)
        self.assertIn("镜像" if False else "店铺增长看方法论", new_text)
        self.assertIn("另一个双法论不相关", new_text)

    def test_classify_high_with_rule_fixed(self):
        text = "这里讲双法论至少支持70%增长。\n"
        cand = aca._new_cand("双法论")
        cand.update({"count": 1, "lines": [1], "rule_to": "方法论", "rule_context": "",
                     "suggestions": ["方法论"], "triggers": ["known_rule"]})
        judg = {"双法论": {"from": "双法论", "to": "方法论", "confidence": "high",
                          "evidence": "双法论至少支持70%增长", "reason": "近音"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, ["方法论"], "")
        self.assertIn("方法论", new_text)
        self.assertNotIn("双法论", new_text)
        self.assertEqual(items[0]["category"], "fixed")
        self.assertEqual(items[0]["status"], "已改")
        self.assertEqual(items[0]["applied_count"], 1)

    def test_classify_low_confidence_not_changed(self):
        text = "这里讲双法论。\n"
        cand = aca._new_cand("双法论")
        cand.update({"count": 1, "lines": [1], "suggestions": ["方法论"], "triggers": ["near_term"]})
        judg = {"双法论": {"from": "双法论", "to": "方法论", "confidence": "low",
                          "evidence": "", "reason": "不确定"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, ["方法论"], "")
        self.assertEqual(new_text, text)
        self.assertEqual(items[0]["category"], "todo_listen")
        self.assertEqual(items[0]["status"], "待回听")

    def test_classify_high_without_evidence_not_changed(self):
        text = "这里讲双法论。\n"
        cand = aca._new_cand("双法论")
        cand.update({"count": 1, "lines": [1], "suggestions": [], "triggers": ["low_freq_numeric"]})
        judg = {"双法论": {"from": "双法论", "to": "某个词", "confidence": "high",
                          "evidence": "x", "reason": "猜"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, ["方法论"], "")
        self.assertEqual(new_text, text)
        self.assertEqual(items[0]["category"], "todo_listen")
        # 2026-12-28 老草：连排中文里的候选一律非完整词边界 → 先落「待回听」，
        # 不自动改、也不进人工裁决队列（待确认只留给有边界/规则命中的候选）
        self.assertEqual(items[0]["status"], "待回听")
        self.assertIn("词边界", items[0]["note"])

    def test_classify_heading_only_now_replaced(self):
        text = "#### 1.1 双法论\n\n正文没有该词。\n"
        cand = aca._new_cand("双法论")
        cand.update({"count": 1, "lines": [1], "rule_to": "方法论", "rule_context": "",
                     "suggestions": ["方法论"], "triggers": ["known_rule"]})
        judg = {"双法论": {"from": "双法论", "to": "方法论", "confidence": "high",
                          "evidence": "双法论", "reason": "近音"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, ["方法论"], "")
        self.assertEqual(new_text, "#### 1.1 方法论\n\n正文没有该词。\n")
        self.assertEqual(items[0]["status"], "已改")
        self.assertEqual(items[0]["category"], "fixed")
        self.assertIn("标题行", items[0]["note"])

    def test_classify_numeric_change_reverts(self):
        text = "这是第1个要点。\n"
        cand = aca._new_cand("第1个")
        cand.update({"count": 1, "lines": [1], "rule_to": "第一个", "rule_context": "",
                     "suggestions": ["第一个"], "triggers": ["known_rule"]})
        judg = {"第1个": {"from": "第1个", "to": "第一个", "confidence": "high",
                         "evidence": "第1个要点", "reason": "测试"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, ["第一个"], "")
        self.assertEqual(new_text, text)
        self.assertEqual(items[0]["status"], "必须修")
        self.assertIn("数值", items[0]["note"])

    def test_classify_normal_word(self):
        text = "这里讲双法论。\n"
        cand = aca._new_cand("双法论")
        cand.update({"count": 1, "lines": [1], "suggestions": [], "triggers": ["near_term"]})
        judg = {"双法论": {"from": "双法论", "to": None, "confidence": "high",
                          "evidence": "", "reason": "正常词"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, [], "")
        self.assertEqual(new_text, text)
        self.assertEqual(items[0]["category"], "normal")

    def test_classify_non_rule_fragment_not_applied(self):
        # 「推广负」是「推广负责」的片段：非 known_rule 候选不得自动改
        text = "推广负责引入流量。\n"
        cand = aca._new_cand("推广负")
        cand.update({"count": 1, "lines": [1], "suggestions": ["推广只"], "triggers": ["near_term"]})
        judg = {"推广负": {"from": "推广负", "to": "推广只", "confidence": "high",
                          "evidence": "推广负责引入流量", "reason": "误判"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, ["推广只"], "")
        self.assertEqual(new_text, text)
        self.assertEqual(items[0]["category"], "todo_listen")
        # 2026-12-28 老草：正文切片不进入人工裁决队列（否则 G20b 永久 FAIL）
        self.assertEqual(items[0]["status"], "待回听")
        self.assertIn("词边界", items[0]["note"])

    def test_classify_non_rule_bounded_word_applied(self):
        # 两侧都是边界（标点）的独立词，可通过自动改
        text = "先看：双法论，至少支持70%增长。\n"
        cand = aca._new_cand("双法论")
        cand.update({"count": 1, "lines": [1], "suggestions": ["方法论"], "triggers": ["near_term"]})
        judg = {"双法论": {"from": "双法论", "to": "方法论", "confidence": "high",
                          "evidence": "先看：双法论", "reason": "近音"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, ["方法论"], "笔记：方法论")
        self.assertIn("方法论", new_text)
        self.assertEqual(items[0]["category"], "fixed")

    def test_all_occurrences_bounded(self):
        self.assertFalse(aca.all_occurrences_bounded("推广负责引流。", "推广负"))
        self.assertTrue(aca.all_occurrences_bounded("先看：双法论，再讲。", "双法论"))
        # 「有」不是边界虚字：「推广没有」里的「推广没」不得视作完整词
        self.assertFalse(aca.all_occurrences_bounded("与推广没有关系。", "推广没"))
        self.assertFalse(aca.all_occurrences_bounded("消费率或购买率。", "消费率"))
        # 「了」等虚词也不算边界：「转化出了问题」里的「转化出」不得当完整词
        self.assertFalse(aca.all_occurrences_bounded("转化出了问题。", "转化出"))
        self.assertFalse(aca.all_occurrences_bounded("双法论至少应能。", "双法论"))
        # 标题行同样校验（片段「羽绒服案」在「羽绒服案例」里不是完整词）
        self.assertFalse(aca.all_occurrences_bounded("# 15.1 羽绒服案例与投入测算\n", "羽绒服案"))
        # 代码块不参与判定
        self.assertTrue(aca.all_occurrences_bounded("正文\n```\n推广负\n```\n", "推广负"))

    def test_title_only_fragment_not_must_fix(self):
        text = "# 15.1 羽绒服案例与投入测算\n\n正文无关。\n"
        cand = aca._new_cand("羽绒服案")
        cand.update({"count": 1, "lines": [1], "suggestions": ["羽绒服"], "triggers": ["near_term"]})
        judg = {"羽绒服案": {"from": "羽绒服案", "to": "羽绒服", "confidence": "high",
                           "evidence": "# 15.1 羽绒服案例与投入测算", "reason": "片段"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, ["羽绒服"], "")
        self.assertEqual(new_text, text)
        self.assertEqual(items[0]["category"], "todo_listen")
        # 2026-12-28 老草：片段/普通词降级为待回听，不再要求人工裁决
        self.assertEqual(items[0]["status"], "待回听")
        self.assertNotEqual(items[0]["status"], "必须修")
        self.assertIn("词边界", items[0]["note"])

    def test_mine_known_rule_pipe_context(self):
        text = "店铺增长看双法论。"
        rules = [{"from": "双法论", "to": "方法论", "context": "店铺|增长|运营|策略"}]
        self.assertIn("双法论", aca.mine_known_rule(text, rules))
        self.assertNotIn("双法论", aca.mine_known_rule("无关的一句话双法论。", rules))

    def test_mining_skips_note_fragments_and_self_map_rules(self):
        note = "旺季月份额决定投入，旺季月份额很重要。"
        terms = aca.extract_note_terms(note)
        self.assertIn("旺季月份额", terms)
        self.assertNotIn("月份额", terms)
        rules = [{"from": "主图", "to": "主图", "context": ""},
                 {"from": "双法论", "to": "方法论", "context": ""}]
        self.assertNotIn("主图", aca.mine_known_rule("主图和双法论都要看", rules))
        self.assertIn("双法论", aca.mine_known_rule("主图和双法论都要看", rules))


class TestReportsAndAudit(unittest.TestCase):
    def test_render_reports_sections_and_todo_table(self):
        items = [
            {"from": "双法论", "to": "方法论", "confidence": "high", "evidence": "e",
             "reason": "r", "count": 1, "lines": [3], "triggers": ["known_rule"],
             "suggestions": ["方法论"], "line_text": "原句", "category": "fixed",
             "status": "已改", "applied_count": 1, "hard_evidence": "已知错词规则", "note": ""},
            {"from": "有铜铁", "to": "有铜铁", "confidence": "low", "evidence": "",
             "reason": "待回听", "count": 2, "lines": [5], "triggers": [],
             "suggestions": [], "line_text": "原句2", "category": "todo_listen",
             "status": "必须修", "applied_count": 0, "hard_evidence": "", "note": "x"},
        ]
        res = {"summary": aca.summarize(items, 3), "items": items}
        rep, todo = aca.render_reports(res, "2026-12-27 10:00:00")
        self.assertIn("## 已改", rep)
        self.assertIn("## 待回听", rep)
        self.assertIn("## 判定正常", rep)
        self.assertIn("| 状态 | 原文词 | 建议词 |", todo)
        self.assertIn("必须修", todo)
        self.assertEqual(res["summary"]["fixed"], 1)
        self.assertEqual(res["summary"]["todo"], 1)
        self.assertEqual(res["summary"]["must_fix"], 1)

    def test_update_project_corrections_dedup(self):
        items = [{"category": "fixed", "from": "双法论", "to": "方法论"},
                 {"category": "todo_listen", "from": "待定", "to": "x"}]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sub" / "asr_corrections.yaml"
            self.assertEqual(aca.update_project_corrections(p, items), 1)
            self.assertEqual(aca.update_project_corrections(p, items), 0)
            import yaml
            data = yaml.safe_load(p.read_text(encoding="utf-8"))
            self.assertEqual(len(data["rules"]), 1)
            self.assertEqual(data["rules"][0]["from"], "双法论")
            self.assertEqual(data["rules"][0]["to"], "方法论")

    def test_audit_document_end_to_end_with_fake_llm(self):
        text = "这里讲双法论至少应能支持70%的店铺增长。\n"
        rules = [{"from": "双法论", "to": "方法论", "context": ""}]
        terms = ["方法论", "人群资产"]

        def fake_llm(prompt, images, model=None):
            if "双法论" in prompt:
                return '{"from":"双法论","to":"方法论","confidence":"high",' \
                       '"evidence":"双法论至少应能支持70%的店铺增长","reason":"近音误听"}'
            return '{"from":"x","to":null,"confidence":"high","evidence":"","reason":"正常"}'

        res = aca.audit_document(text, rules=rules, terms=terms, note_text="",
                                 llm_fn=fake_llm, workers=1)
        self.assertNotIn("双法论", res["text"])
        self.assertIn("方法论", res["text"])
        self.assertIn("70%", res["text"])
        self.assertEqual(res["summary"]["fixed"], 1)

    def test_audit_document_llm_failure_not_silent(self):
        text = "这里讲双法论。\n"
        rules = [{"from": "双法论", "to": "方法论", "context": ""}]

        def bad_llm(prompt, images, model=None):
            return "不是JSON"

        res = aca.audit_document(text, rules=rules, terms=["方法论"], note_text="",
                                 llm_fn=bad_llm, workers=1, max_candidates=1)
        self.assertEqual(res["text"], text)  # 低置信不改
        self.assertTrue(res["judgment_errors"])
        self.assertTrue(all(i["category"] != "fixed" for i in res["items"]))


class TestWordFidelityV58(unittest.TestCase):
    def test_pinyin_match_fuzzy(self):
        self.assertTrue(aca.pinyin_match("品位收割", "品类收割"))
        self.assertFalse(aca.pinyin_match("双法论", "完美世界"))
        self.assertTrue(aca.pinyin_match("磁包", "次包"))  # 声调不计
        self.assertTrue(aca.pinyin_match("双法论", "双法轮"))
        self.assertFalse(aca.pinyin_match("帕品类收购", "品类收购"))  # 长度不同

    def test_fuzzy_syllable_rules(self):
        self.assertEqual(aca._fuzzy_syllable("zhi"), "zi")
        self.assertEqual(aca._fuzzy_syllable("shi"), "si")
        self.assertEqual(aca._fuzzy_syllable("ni"), "li")
        self.assertEqual(aca._fuzzy_syllable("qing"), "qin")
        self.assertEqual(aca._fuzzy_syllable("cheng"), "cen")

    def test_evidence_sources_two_sources(self):
        c = aca._new_cand("品位收割")
        c.update({"suggestions": ["品类收割"], "contexts": ["讲品类收割与帕品类收购"]})
        j = {"to": "品类收割", "evidence": "讲品类收割"}
        src = aca.evidence_sources(c, j, [], note_text="笔记：品类收割", doc_text="正文提到品类收割")
        self.assertIn("AI 笔记逐字出现", src)
        self.assertIn("同音近邻+语境自洽", src)
        self.assertIn("同音词正文对齐", src)
        self.assertGreaterEqual(len(src), 2)

    def test_high_with_one_source_is_pending_confirm(self):
        text = "先看：品位收割，再讲。\n"
        cand = aca._new_cand("品位收割")
        cand.update({"count": 1, "lines": [1], "suggestions": ["品类收割"], "triggers": ["near_term"],
                     "contexts": ["先看：品位收割，再讲。"]})
        judg = {"品位收割": {"from": "品位收割", "to": "品类收割", "confidence": "high",
                           "evidence": "先看：品位收割，再讲。", "reason": "同音"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, [], "")
        self.assertEqual(new_text, text)
        self.assertEqual(items[0]["category"], "todo_listen")
        self.assertEqual(items[0]["status"], "待确认")
        self.assertIn("仅 1 源", items[0]["note"])

    def test_high_with_two_sources_auto_fixed_with_heading(self):
        text = "#### 12.1.1 品位收割\n\n先看：品位收割，再讲。\n"
        cand = aca._new_cand("品位收割")
        cand.update({"count": 2, "lines": [1, 3], "suggestions": ["品类收割"], "triggers": ["near_term"],
                     "contexts": ["先看：品位收割，再讲。"]})
        judg = {"品位收割": {"from": "品位收割", "to": "品类收割", "confidence": "high",
                           "evidence": "先看：品位收割，再讲。", "reason": "同音"}}
        new_text, items = aca.classify_and_apply(
            text, [cand], judg, ["品类收割"], "AI 笔记：品类收割")
        self.assertNotIn("品位收割", new_text)
        self.assertIn("#### 12.1.1 品类收割", new_text)
        self.assertEqual(items[0]["category"], "fixed")
        self.assertEqual(items[0]["applied_count"], 2)

    def test_keep_rule_skipped_from_candidates(self):
        rules = [{"from": "某词", "to": "", "context": "", "keep": True, "reason": "项目保留词"},
                 {"from": "双法论", "to": "方法论", "context": ""}]
        found = aca.mine_known_rule("某词和双法论都在。", rules)
        self.assertNotIn("某词", found)
        self.assertIn("双法论", found)

    def test_rule_missing_from_terms_still_two_sources_with_rule_and_note(self):
        text = "这里讲双法论至少应能支持70%的店铺增长。\n"
        cand = aca._new_cand("双法论")
        cand.update({"count": 1, "lines": [1], "rule_to": "方法论", "rule_context": "",
                     "suggestions": ["方法论"], "triggers": ["known_rule"]})
        judg = {"双法论": {"from": "双法论", "to": "方法论", "confidence": "high",
                          "evidence": "双法论至少应能支持70%的店铺增长", "reason": "近音"}}
        new_text, items = aca.classify_and_apply(text, [cand], judg, [], "AI 笔记：方法论")
        self.assertIn("方法论", new_text)
        self.assertEqual(items[0]["status"], "已改")


if __name__ == "__main__":
    unittest.main()
