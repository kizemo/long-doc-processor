"""test_quality_gates_g20_g22.py — 全文版表达质量三道门禁（G20/G21/G22）。

覆盖：
- G20 疑似误听词：已知错词规则（含 context ±50 窗口）、待回听「必须修」条目命中；
  代码块内豁免；check_g20 自定义规则文件；extract_must_fix_terms 表格解析。
- G21 单节段落数：叶子节散文段 > 8 或正文 > 1200 字判红；列表/表格/引用不算散文段；
  非叶子节（有子标题）不判。
- G22 口语残留：refine_stage.ORAL + 扩展词；行首时间戳。
- verify_all 薄包装：RuleResult 名称与传递。
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

from scripts.check_quality_gates import (  # noqa: E402
    G21_MAX_PROSE_PARAS,
    G21_MAX_SECTION_CHARS,
    check_g20,
    check_g21,
    check_g22,
    extract_must_fix_terms,
)
from scripts.verify_all import (  # noqa: E402
    verify_g20_asr_suspect,
    verify_g21_section_paragraphs,
    verify_g22_oral_residue,
)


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


class TestG20AsrSuspect(_TempDirCase):
    def test_builtin_rule_hit_fails(self):
        md = self._write("a.md", "# 标题\n\n这里讲到皮气护理的关键点。\n")
        r = check_g20(md)
        self.assertFalse(r.passed)
        self.assertIn("皮气护理", "\n".join(r.details))

    def test_clean_text_passes(self):
        md = self._write("a.md", "# 标题\n\n这里讲到皮质护理的关键点。\n")
        r = check_g20(md)
        self.assertTrue(r.passed, r.details)

    def test_custom_rule_and_context_window(self):
        corr = self._write(
            "asr_corrections.yaml",
            "rules:\n"
            "  - {from: \"密语词\", to: \"正词\", context: \"增长\"}\n",
        )
        hit = self._write("hit.md", "# 标题\n\n店铺增长的关键在于密语词。\n")
        r_hit = check_g20(hit, corrections_paths=[corr])
        self.assertFalse(r_hit.passed)

        miss = self._write("miss.md", "# 标题\n\n这里只有密语词而已。\n")
        r_miss = check_g20(miss, corrections_paths=[corr])
        self.assertTrue(r_miss.passed, r_miss.details)

    def test_rule_without_context_matches_anywhere(self):
        corr = self._write(
            "asr_corrections.yaml",
            "rules:\n  - {from: \"测试错词\", to: \"测试正词\"}\n",
        )
        md = self._write("a.md", "# 标题\n\n测试错词出现在正文。\n")
        r = check_g20(md, corrections_paths=[corr])
        self.assertFalse(r.passed)

    def test_code_fence_exempt(self):
        corr = self._write(
            "asr_corrections.yaml",
            "rules:\n  - {from: \"测试错词\", to: \"测试正词\"}\n",
        )
        md = self._write("a.md", "# 标题\n\n```\n测试错词\n```\n\n正文干净。\n")
        r = check_g20(md, corrections_paths=[corr])
        self.assertTrue(r.passed, r.details)

    def test_self_mapping_rule_is_ignored(self):
        corr = self._write(
            "asr_corrections.yaml",
            "rules:\n  - {from: \"主图\", to: \"主图\"}\n",
        )
        md = self._write("a.md", "# 标题\n\n主图点击率需要优化。\n")
        r = check_g20(md, corrections_paths=[corr])
        self.assertTrue(r.passed, r.details)

    def test_todo_must_fix_hits_and_other_rows_ignored(self):
        todo = self._write(
            "asr_todo_listen.md",
            "# ASR 待回听清单\n\n"
            "| 状态 | 原文词 | 建议词 | 出现次数 | 行号 | 原句 | 证据 | 置信度 | 说明 |\n"
            "|---|---|---|---|---|---|---|---|---|\n"
            "| 必须修 | 必改词 | 正确词 | 1 | 3 | 原句 | 证据 | high | 数值冲突 |\n"
            "| 待回听 | 别动词 | 建议词 | 1 | 5 | 原句 | 证据 | low | 无法确认 |\n",
        )
        self.assertEqual(extract_must_fix_terms(todo), ["必改词"])

        md_bad = self._write("bad.md", "# 标题\n\n正文里还有必改词没处理。\n")
        r_bad = check_g20(md_bad, todo_path=todo)
        self.assertFalse(r_bad.passed)

        md_ok = self._write("ok.md", "# 标题\n\n正文里只有别动词。\n")
        r_ok = check_g20(md_ok, todo_path=todo)
        self.assertTrue(r_ok.passed, r_ok.details)

    def test_must_fix_explicit_list(self):
        md = self._write("a.md", "# 标题\n\n正文含强制词。\n")
        r = check_g20(md, must_fix_terms=["强制词"])
        self.assertFalse(r.passed)

    def test_extract_must_fix_synonym_header(self):
        todo = self._write(
            "todo.md",
            "| 状态 | 原词 | 建议词 |\n|---|---|---|\n"
            "| 必须修 | 坏词 | 好词 |\n"
            "| 待回听 | 另词 | 好词 |\n",
        )
        self.assertEqual(extract_must_fix_terms(todo), ["坏词"])

    def test_extract_must_fix_missing_file(self):
        self.assertEqual(extract_must_fix_terms(self.tmp / "nope.md"), [])


def _leaf_md(n_paras: int, para_len: int = 30, level: int = 4) -> str:
    head = "#### 1.1.1 小节\n\n" if level == 4 else "### 1.1 节\n\n"
    body = "\n\n".join("字" * para_len for _ in range(n_paras))
    return f"## 1. 章\n\n{head}{body}\n"


class TestG21SectionParagraphs(_TempDirCase):
    def test_nine_prose_paragraphs_fails(self):
        md = self._write("a.md", _leaf_md(9))
        r = check_g21(md)
        self.assertFalse(r.passed)
        self.assertIn("散文段", "\n".join(r.details))

    def test_eight_prose_paragraphs_passes(self):
        md = self._write("a.md", _leaf_md(8))
        r = check_g21(md)
        self.assertTrue(r.passed, r.details)

    def test_long_single_section_chars_fails(self):
        md = self._write("a.md", _leaf_md(1, para_len=G21_MAX_SECTION_CHARS + 10))
        r = check_g21(md)
        self.assertFalse(r.passed)
        self.assertIn("字", "\n".join(r.details))

    def test_list_and_table_not_prose(self):
        bullets = "\n".join(f"- 要点 {i}" for i in range(12))
        table = "\n".join(["| A | B |", "|---|---|"] + [f"| x{i} | y{i} |" for i in range(5)])
        md = self._write(
            "a.md",
            f"## 1. 章\n\n#### 1.1.1 小节\n\n{bullets}\n\n{table}\n",
        )
        r = check_g21(md)
        self.assertTrue(r.passed, r.details)

    def test_non_leaf_parent_exempt(self):
        paras = "\n\n".join("字" * 30 for _ in range(9))
        md = self._write(
            "a.md",
            f"## 1. 章\n\n### 1.1 节\n\n{paras}\n\n#### 1.1.1 小节\n\n短正文。\n",
        )
        r = check_g21(md)
        self.assertTrue(r.passed, r.details)

    def test_code_fence_not_prose(self):
        md = self._write("a.md", _leaf_md(9))
        orig = md.read_text(encoding="utf-8")
        md.write_text(orig + "\n```\ncode line\n```\n", encoding="utf-8")
        # 代码块独立成块且不算散文段（前置 9 段仍判红）
        self.assertFalse(check_g21(md).passed)


class TestG22OralResidue(_TempDirCase):
    def test_oral_word_fails(self):
        md = self._write("a.md", "# 标题\n\n其实这件事很简单。\n")
        r = check_g22(md)
        self.assertFalse(r.passed)
        self.assertIn("口语残留", r.message)

    def test_extended_oral_word_fails(self):
        md = self._write("a.md", "# 标题\n\n能理解吗，这里就是转化力。\n")
        r = check_g22(md)
        self.assertFalse(r.passed)

    def test_timestamp_line_fails(self):
        md = self._write("a.md", "# 标题\n\n00:12 大家好，开始上课。\n")
        r = check_g22(md)
        self.assertFalse(r.passed)
        self.assertIn("时间戳", r.message)

    def test_clean_passes(self):
        md = self._write("a.md", "# 标题\n\n人群资产决定投放边界。\n")
        r = check_g22(md)
        self.assertTrue(r.passed, r.details)

    def test_code_fence_exempt(self):
        md = self._write("a.md", "# 标题\n\n```\n其实 00:12 示例\n```\n\n正文干净。\n")
        r = check_g22(md)
        self.assertTrue(r.passed, r.details)

    def test_custom_oral_terms(self):
        md = self._write("a.md", "# 标题\n\n自定义填充词出现了。\n")
        r = check_g22(md, oral_terms=["自定义填充词"], check_timestamps=False)
        self.assertFalse(r.passed)


class TestG21Placeholders(_TempDirCase):
    def test_table_placeholder_not_counted_as_prose(self):
        body = "\n\n".join(f"第{i}段正文说明。" for i in range(1, 9))
        md = self._write(
            "a.md",
            "# 标题\n\n## 1. 章\n\n### 1.1 节\n\n#### 1.1.1 小节\n\n"
            + body + "\n\n[[TABLE_0]]\n")
        r = check_g21(md)
        self.assertTrue(r.passed, r.details)


class TestVerifyAllWrappers(_TempDirCase):
    def test_wrappers_names_and_pass(self):
        md = self._write("a.md", "# 标题\n\n人群资产决定投放边界。\n")
        r20 = verify_g20_asr_suspect(md)
        r21 = verify_g21_section_paragraphs(md)
        r22 = verify_g22_oral_residue(md)
        self.assertEqual(r20.name, "G20_ASR_SUSPECT")
        self.assertEqual(r21.name, "G21_SECTION_PARAGRAPHS")
        self.assertEqual(r22.name, "G22_ORAL_RESIDUE")
        self.assertTrue(r20.passed, r20.message)
        self.assertTrue(r21.passed, r21.message)
        self.assertTrue(r22.passed, r22.message)

    def test_g22_wrapper_fails_on_oral(self):
        md = self._write("a.md", "# 标题\n\n对吧，这个很关键。\n")
        r = verify_g22_oral_residue(md)
        self.assertFalse(r.passed)


if __name__ == "__main__":
    unittest.main()
