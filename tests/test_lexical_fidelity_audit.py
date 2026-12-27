"""test_lexical_fidelity_audit.py — v5.8 层 1/层 3：词元台账 + 自造词审计。

覆盖：
- lexicon_lock.build_lock：protected_terms 来源标注、wrong_terms 含内置确认规则、paraphrase_ok；
- mine_lexical_candidates：novel_lowfreq+not_in_source、白名单/术语跳过、pinyin_near_source、
  碎片（左右邻字不分散）过滤；
- audit_lexical：high+≥2 源自动替换（正文+标题）→ 已改；high 仅 1 源 → 必须修；
  keep → 已豁免；LLM low 无 to → 正常；无 LLM 无触发 → 候选；
- render_report 表头与含「毛利衫」行。
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts.lexicon_lock import build_lock  # noqa: E402
from scripts.lexical_fidelity_audit import (  # noqa: E402
    audit_lexical,
    mine_lexical_candidates,
    render_report,
)


def _cands_by_word(cands: list[dict]) -> dict[str, dict]:
    return {c["from"]: c for c in cands}


def _item_by_word(result: dict, word: str) -> dict:
    for it in result["items"]:
        if it["from"] == word:
            return it
    raise AssertionError(f"candidate item not found: {word}")


def _mock_llm(payload: dict):
    """返回固定 JSON 的 llm_fn——只对包含 payload['from'] 的词给出判定。"""
    def _fn(prompt: str, images, model=None):
        if payload["from"] in prompt:
            return json.dumps(payload, ensure_ascii=False)
        return json.dumps({"from": "", "to": None, "confidence": "low",
                           "evidence": "", "reason": "not target"}, ensure_ascii=False)
    return _fn


class TestLexiconLock(unittest.TestCase):
    def test_build_lock_sources_and_wrong_terms(self):
        lock = build_lock(
            raw_text="这里讲品类收割很重要。品类收割是关键。",
            note_text="",
            terms=["测试术语甲"],
        )
        protected = lock["protected_terms"]
        self.assertIn("测试术语甲", protected)
        self.assertIn("terms", protected["测试术语甲"])
        self.assertIn("品类收割", protected)
        self.assertIn("raw", protected["品类收割"])
        # 内置已确认规则
        self.assertEqual(lock["wrong_terms"].get("品位收割"), "品类收割")
        self.assertEqual(lock["wrong_terms"].get("帕品类收购"), "品类收购")
        # 正词进入白名单
        self.assertIn("品类收割", lock["paraphrase_ok"])


class TestMineCandidates(unittest.TestCase):
    def test_novel_lowfreq_and_not_in_source(self):
        text = "这里说毛利衫可以保平。\n\n那件毛利衫很特殊。\n"
        cands = mine_lexical_candidates(
            text, {}, source_text="完全无关的另一段内容。", note_text="", terms=[],
        )
        m = _cands_by_word(cands).get("毛利衫")
        self.assertIsNotNone(m, [c["from"] for c in cands])
        self.assertEqual(m["count"], 2)
        self.assertIn("novel_lowfreq", m["triggers"])
        self.assertIn("not_in_source", m["triggers"])

    def test_protected_or_whitelist_skipped(self):
        text = "这里说毛利衫可以保平。\n\n那件毛利衫很特殊。\n"
        lock = {"protected_terms": {"毛利衫": ["raw"]}, "wrong_terms": {}, "paraphrase_ok": []}
        cands = mine_lexical_candidates(
            text, lock, source_text="完全无关的另一段内容。", note_text="", terms=[],
        )
        self.assertNotIn("毛利衫", _cands_by_word(cands))

        cands2 = mine_lexical_candidates(
            text, {}, source_text="完全无关的另一段内容。", note_text="", terms=["毛利衫"],
        )
        self.assertNotIn("毛利衫", _cands_by_word(cands2))

    def test_pinyin_near_source(self):
        text = "这里讲：品位收割。再说一次：品位收割。"
        source = "这里说品类收割很重要。品类收割是关键。"
        cands = mine_lexical_candidates(text, {}, source_text=source, note_text="", terms=[])
        m = _cands_by_word(cands).get("品位收割")
        self.assertIsNotNone(m, [c["from"] for c in cands])
        self.assertIn("pinyin_near_source", m["triggers"])
        self.assertIn("品类收割", m["suggestions"])

    def test_fragment_with_same_neighbors_filtered(self):
        text = "大毛利衫小大毛利衫小"
        cands = mine_lexical_candidates(
            text, {}, source_text="完全无关内容测试样本。", note_text="", terms=[],
        )
        self.assertNotIn("毛利衫", _cands_by_word(cands))


class TestAuditLexical(unittest.TestCase):
    TEXT = (
        "# 标题\n\n"
        "## 1. 毛利衫测试\n\n"
        "正文说毛利衫可以保平。\n\n"
        "另一段说毛利衫很关键。\n"
    )

    def test_high_two_sources_auto_replace_body_and_heading(self):
        llm = _mock_llm({"from": "毛利衫", "to": "正品甲", "confidence": "high",
                         "evidence": "毛利衫可以保平", "reason": "test"})
        res = audit_lexical(
            self.TEXT, {}, source_text="完全无关的另一段内容。", note_text="这里提到正品甲",
            terms=["正品甲"], llm_fn=llm,
        )
        it = _item_by_word(res, "毛利衫")
        self.assertEqual(it["status"], "已改")
        self.assertGreaterEqual(it["applied_count"], 3)
        self.assertNotIn("毛利衫", res["text"])
        self.assertIn("正品甲", res["text"])
        # 标题也被替换，且 # 数量不变
        self.assertIn("## 1. 正品甲测试", res["text"])

    def test_high_one_source_must_fix(self):
        llm = _mock_llm({"from": "毛利衫", "to": "正品乙", "confidence": "high",
                         "evidence": "毛利衫可以保平", "reason": "test"})
        res = audit_lexical(
            self.TEXT, {}, source_text="完全无关的另一段内容。", note_text="",
            terms=["正品乙"], llm_fn=llm,
        )
        it = _item_by_word(res, "毛利衫")
        self.assertEqual(it["status"], "必须修")
        self.assertIn("毛利衫", res["text"])

    def test_keep_exempt(self):
        llm = _mock_llm({"from": "毛利衫", "to": "正品丙", "confidence": "high",
                         "evidence": "", "reason": ""})
        res = audit_lexical(
            self.TEXT, {}, source_text="无关内容。", note_text="", terms=["正品丙"],
            llm_fn=llm, keep={"毛利衫"},
        )
        it = _item_by_word(res, "毛利衫")
        self.assertEqual(it["status"], "已豁免")
        self.assertIn("毛利衫", res["text"])

    def test_llm_low_no_to_is_normal(self):
        llm = _mock_llm({"from": "毛利衫", "to": None, "confidence": "low",
                         "evidence": "", "reason": "普通改写词"})
        res = audit_lexical(
            self.TEXT, {}, source_text="无关内容。", note_text="", terms=[], llm_fn=llm,
        )
        it = _item_by_word(res, "毛利衫")
        self.assertEqual(it["status"], "正常")

    def test_no_llm_without_suspicious_trigger_is_candidate(self):
        res = audit_lexical(
            self.TEXT, {}, source_text="完全无关的另一段内容。", note_text="", terms=[],
            llm_fn=None,
        )
        it = _item_by_word(res, "毛利衫")
        self.assertEqual(it["status"], "候选")


class TestRenderReport(unittest.TestCase):
    def test_report_header_and_row(self):
        cands = [{
            "from": "毛利衫", "count": 2,
            "triggers": ["novel_lowfreq", "not_in_source", "llm_introduced"],
            "suggestions": [], "lines": [4, 6],
        }]
        result = {
            "candidates": cands,
            "items": [{
                "from": "毛利衫", "to": "", "confidence": "low",
                "evidence": "", "reason": "", "count": 2, "lines": [4, 6],
                "triggers": ["novel_lowfreq", "not_in_source", "llm_introduced"],
                "suggestions": [], "sources": [], "status": "待确认", "note": "",
                "applied_count": 0,
            }],
            "summary": {"candidates": 1, "fixed": 0, "must_fix": 0, "pending": 1,
                        "exempt": 0, "normal": 0, "observed": 0},
        }
        md = render_report(result, "2026-12-27 12:00:00")
        self.assertIn("| 候选 | 类型 | 出现数 | 建议正词 | 证据等级 | 处置 |", md)
        self.assertIn("| 毛利衫 |", md)
        self.assertIn("待确认", md)
        self.assertIn("候选：1", md)


if __name__ == "__main__":
    unittest.main()
