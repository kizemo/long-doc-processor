"""test_quality_gates_wordfidelity.py — v5.8 词法保真门禁（G20a/G20b/G23）。

覆盖：
- G20a：内置规则「品位收割→品类收割」在正文/标题命中 = FAIL；keep:true 规则豁免；
- G20b：asr_todo_listen.md「待确认」词 / lexical_report.md「待确认」「必须修」候选命中 = FAIL；
  占位/正常/已改/已豁免行不触发；
- G23：lexical_report 证据等级 high 且未处置 = FAIL；已改/已豁免/正常放行并显示豁免计数；
  medium 不判；无报告 PASS；
- recap_quote_guard.load_bad_terms 读取 lexicon_lock.json 的 wrong_terms；
- verify_all 薄包装 RuleResult 名称与传递。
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

from scripts.check_quality_gates import (  # noqa: E402
    check_g20,
    check_g20b,
    check_g23,
    extract_lexical_pending_terms,
    extract_pending_terms,
    parse_lexical_report,
)
from scripts.recap_quote_guard import load_bad_terms  # noqa: E402
from scripts.verify_all import (  # noqa: E402
    verify_g20b_pending_terms,
    verify_g23_lexical_high_conf,
)

LEX_HEADER = "| 候选 | 类型 | 出现数 | 建议正词 | 证据等级 | 处置 |\n|---|---|---|---|---|---|\n"


class _TempDirCase(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def _write(self, name: str, text: str) -> Path:
        p = self.tmp / name
        p.write_text(text, encoding="utf-8")
        return p


class TestG20aWordFidelity(_TempDirCase):
    def test_pinwei_shouge_heading_hit_fails(self):
        md = self._write("a.md", "# 标题\n\n#### 12.1.1 品位收割\n\n正文干净。\n")
        r = check_g20(md)
        self.assertFalse(r.passed)
        self.assertIn("品位收割", "\n".join(r.details))

    def test_pinwei_shouge_body_hit_fails(self):
        md = self._write("a.md", "# 标题\n\n这一步叫品位收割。\n")
        r = check_g20(md)
        self.assertFalse(r.passed)

    def test_keep_rule_exempt(self):
        corr = self._write(
            "asr_corrections.yaml",
            "rules:\n"
            "  - {from: \"毛利衫\", to: \"毛利率\", keep: true, reason: \"项目确认保留\"}\n",
        )
        md = self._write("a.md", "# 标题\n\n毛利衫可以保平。\n")
        r = check_g20(md, corrections_paths=[corr])
        self.assertTrue(r.passed, r.details)


class TestG20bPendingTerms(_TempDirCase):
    def test_todo_pending_term_hit_fails(self):
        todo = self._write(
            "asr_todo_listen.md",
            "| 状态 | 原文词 | 建议词 | 出现次数 | 行号 | 原句 | 证据 | 置信度 | 说明 |\n"
            "|---|---|---|---|---|---|---|---|---|\n"
            "| 待确认 | 候补词 | 正词 | 1 | 3 | 原句 | 证据 | high | 仅 1 源 |\n"
            "| 待回听 | 别动词 | 建议词 | 1 | 5 | 原句 | 证据 | low | 无法确认 |\n",
        )
        self.assertEqual(extract_pending_terms(todo), ["候补词"])
        md = self._write("a.md", "# 标题\n\n正文还有候补词没处理。\n")
        r = check_g20b(md, todo_path=todo)
        self.assertFalse(r.passed)
        self.assertIn("候补词", "\n".join(r.details))

        md_ok = self._write("ok.md", "# 标题\n\n正文只有别动词。\n")
        r_ok = check_g20b(md_ok, todo_path=todo)
        self.assertTrue(r_ok.passed, r_ok.details)

    def test_lexical_report_pending_hit_fails(self):
        report = self._write(
            "lexical_report.md",
            "# 词法保真审计报告\n\n" + LEX_HEADER
            + "| 毛利衫 | novel_lowfreq+not_in_source | 2 | - | low | 待确认 |\n"
            + "| 正常词 | novel_lowfreq | 2 | - | low | 正常 |\n",
        )
        self.assertEqual(extract_lexical_pending_terms(report), ["毛利衫"])
        md = self._write("a.md", "# 标题\n\n## 1. 毛利衫测试\n\n正文。\n")
        r = check_g20b(md, todo_path=self.tmp / "none.md", lexical_report=report)
        self.assertFalse(r.passed)
        self.assertIn("毛利衫", "\n".join(r.details))

        md_ok = self._write("ok.md", "# 标题\n\n正文只有正常词。\n")
        r_ok = check_g20b(md_ok, todo_path=self.tmp / "none.md", lexical_report=report)
        self.assertTrue(r_ok.passed, r_ok.details)

    def test_lexical_report_must_fix_hit_fails(self):
        report = self._write(
            "lexical_report.md",
            LEX_HEADER + "| 自造甲 | pinyin_near_source | 2 | 正词甲 | high | 必须修 |\n",
        )
        md = self._write("a.md", "# 标题\n\n正文含自造甲。\n")
        r = check_g20b(md, todo_path=self.tmp / "none.md", lexical_report=report)
        self.assertFalse(r.passed)

    def test_default_auto_discovery_passes_when_absent(self):
        md = self._write("a.md", "# 标题\n\n干净正文。\n")
        r = check_g20b(md)
        self.assertTrue(r.passed, r.details)
        self.assertEqual(r.name, "G20B_PENDING_TERMS")


class TestG23LexicalHighConf(_TempDirCase):
    def test_high_unhandled_fails(self):
        report = self._write(
            "lexical_report.md",
            LEX_HEADER
            + "| 毛利衫 | novel_lowfreq | 2 | 正品甲 | high | 必须修 |\n"
            + "| 正常词 | novel_lowfreq | 2 | - | low | 正常 |\n",
        )
        rows = parse_lexical_report(report)
        self.assertEqual(len(rows), 2)
        md = self._write("a.md", "# 标题\n\n正文。\n")
        r = check_g23(md, lexical_report=report)
        self.assertFalse(r.passed)
        self.assertIn("毛利衫", "\n".join(r.details))

    def test_high_fixed_or_normal_passes(self):
        report = self._write(
            "lexical_report.md",
            LEX_HEADER
            + "| 毛利衫 | novel_lowfreq | 2 | 正品甲 | high | 已改 |\n"
            + "| 正常词 | novel_lowfreq | 2 | - | high | 正常 |\n",
        )
        md = self._write("a.md", "# 标题\n\n正文。\n")
        r = check_g23(md, lexical_report=report)
        self.assertTrue(r.passed, r.details)

    def test_high_exempt_passes_with_count(self):
        report = self._write(
            "lexical_report.md",
            LEX_HEADER + "| 保留词 | novel_lowfreq | 2 | - | high | 已豁免 |\n",
        )
        md = self._write("a.md", "# 标题\n\n正文。\n")
        r = check_g23(md, lexical_report=report)
        self.assertTrue(r.passed, r.details)
        self.assertIn("豁免 1", r.message)

    def test_medium_unhandled_not_judged(self):
        report = self._write(
            "lexical_report.md",
            LEX_HEADER + "| 弱候选 | novel_lowfreq | 2 | - | medium | 待确认 |\n",
        )
        md = self._write("a.md", "# 标题\n\n正文。\n")
        r = check_g23(md, lexical_report=report)
        self.assertTrue(r.passed, r.details)

    def test_missing_report_passes(self):
        md = self._write("a.md", "# 标题\n\n正文。\n")
        r = check_g23(md)
        self.assertTrue(r.passed, r.details)
        self.assertEqual(r.name, "G23_LEXICAL_HIGH_CONF")


class TestRecapQuoteGuardLexiconLock(_TempDirCase):
    def test_lexicon_lock_wrong_terms_loaded(self):
        lock = self._write(
            "lexicon_lock.json",
            json.dumps({
                "protected_terms": {},
                "wrong_terms": {"品位收割": "品类收割", "毛利衫": "毛利率"},
                "paraphrase_ok": [],
            }, ensure_ascii=False),
        )
        terms = load_bad_terms(extra_paths=[str(lock)], include_defaults=False)
        self.assertEqual(terms.get("品位收割"), "品类收割")
        self.assertEqual(terms.get("毛利衫"), "毛利率")

    def test_default_load_still_works(self):
        terms = load_bad_terms(include_defaults=True)
        self.assertEqual(terms.get("品位收割"), "品类收割")

    def test_block_style_yaml_rules_supported(self):
        from scripts.recap_quote_guard import parse_inline_yaml_rules
        block = "rules:\n- from: 品位收割\n  to: 品类收割\n- from: 测词\n  to: 正词\n  context: 某场景\n"
        rules = parse_inline_yaml_rules(block)
        self.assertEqual(rules[0]["from"], "品位收割")
        self.assertEqual(rules[0]["to"], "品类收割")
        self.assertFalse(rules[0]["context"])
        self.assertEqual(rules[1]["from"], "测词")
        self.assertEqual(rules[1]["to"], "正词")
        self.assertTrue(rules[1]["context"])


class TestVerifyAllWordFidelityWrappers(_TempDirCase):
    def test_wrappers_names_and_pass(self):
        md = self._write("a.md", "# 标题\n\n正文干净。\n")
        r20b = verify_g20b_pending_terms(md)
        r23 = verify_g23_lexical_high_conf(md)
        self.assertEqual(r20b.name, "G20B_PENDING_TERMS")
        self.assertEqual(r23.name, "G23_LEXICAL_HIGH_CONF")
        self.assertTrue(r20b.passed, r20b.message)
        self.assertTrue(r23.passed, r23.message)

    def test_g20b_wrapper_fails(self):
        self._write(
            "lexical_report.md",
            LEX_HEADER + "| 毛利衫 | novel_lowfreq | 2 | - | low | 待确认 |\n",
        )
        md = self._write("a.md", "# 标题\n\n这里说毛利衫。\n")
        r = verify_g20b_pending_terms(md)
        self.assertFalse(r.passed)


if __name__ == "__main__":
    unittest.main()
