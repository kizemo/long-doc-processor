#!/usr/bin/env python3
"""test_recap_quote_guard.py — v5.4（P1-4）：recap 引文质量守卫 + check_recap R13。"""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

import recap_quote_guard as rqg  # noqa: E402
import check_recap  # noqa: E402


class TestBadTermLoading(unittest.TestCase):
    def test_default_bad_terms_filtered(self):
        terms = rqg.load_bad_terms()
        self.assertTrue(terms, "默认错词库不应为空（asr_corrections.yaml / safe_replacements_2.json）")
        for k, v in terms.items():
            self.assertNotEqual(k, v)
            self.assertGreaterEqual(len(k), 3)
        self.assertNotIn("打爆", terms, "带 context 的规则不应进默认库")

    def test_extra_terms_json_yaml_txt_and_missing(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            pj = tmp / "terms.json"
            pj.write_text(
                json.dumps(
                    {
                        "rules": [
                            {"from": "错词甲", "to": "正确甲"},
                            {"from": "错词乙", "to": "正确乙", "context": "同行"},
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            terms = rqg.load_bad_terms(extra_paths=[str(pj)], include_defaults=False)
            self.assertEqual(terms.get("错词甲"), "正确甲")
            self.assertEqual(terms.get("错词乙"), "正确乙", "显式词表不受 context 过滤")

            py = tmp / "terms.yaml"
            py.write_text('- {from: "错词丙", to: "正确丙"}\n', encoding="utf-8")
            terms_y = rqg.load_bad_terms(extra_paths=[str(py)], include_defaults=False)
            self.assertEqual(terms_y.get("错词丙"), "正确丙")

            pt = tmp / "terms.txt"
            pt.write_text("# 注释\n单错词\n错词丁=>正确丁\n", encoding="utf-8")
            terms_t = rqg.load_bad_terms(extra_paths=[str(pt)], include_defaults=False)
            self.assertIn("单错词", terms_t)
            self.assertEqual(terms_t.get("错词丁"), "正确丁")

            with self.assertRaises(FileNotFoundError):
                rqg.load_bad_terms(
                    extra_paths=[str(tmp / "missing.json")], include_defaults=False
                )


class TestQuoteQuality(unittest.TestCase):
    def test_clean_sentence_passes(self):
        clean = "真正的转折点不是钱，而是砍掉低毛利业务。"
        self.assertEqual(rqg.quote_quality_issues(clean, {}), [])
        self.assertGreaterEqual(rqg.score_quote_candidate(clean, {}), 0)

    def test_bad_quotes_are_flagged(self):
        bad_terms = {"万象点睛": "万相点睛"}
        wrong = rqg.quote_quality_issues("我们用万象点睛来做投流。", bad_terms)
        self.assertTrue(any("万象点睛" in x and "万相点睛" in x for x in wrong), wrong)

        short = rqg.quote_quality_issues("嗯好", {})
        self.assertTrue(any("too short" in x for x in short), short)

        dangling_punct = rqg.quote_quality_issues("这是完整句子的前半部分，", {})
        self.assertTrue(any("dangling punctuation" in x for x in dangling_punct), dangling_punct)

        dangling_word = rqg.quote_quality_issues("我们先把这一步做完然后", {})
        self.assertTrue(any("dangling connector" in x for x in dangling_word), dangling_word)

        filler = rqg.quote_quality_issues("嗯，这个我们下节课再详细讲。", {})
        self.assertTrue(any("filler fragment" in x for x in filler), filler)

        repeat = rqg.quote_quality_issues("这个这个我们后面再详细说一遍。", {})
        self.assertTrue(any("filler fragment" in x for x in repeat), repeat)

    def test_unbalanced_quotes_and_brackets(self):
        q = rqg.quote_quality_issues("他当时说“这件事要慢慢来。", {})
        self.assertTrue(any("unbalanced" in x for x in q), q)
        p = rqg.quote_quality_issues("我们做了（三件事）但漏了。", {})
        self.assertEqual(p, [])

    def test_filter_and_pick(self):
        cands = [
            "嗯，这个太短",
            "这是完整的第一句引文。",
            "这是完整的第二句引文，信息量更足一些。",
            "半句话然后",
        ]
        good = rqg.filter_quote_candidates(cands, {})
        self.assertEqual(good, ["这是完整的第一句引文。", "这是完整的第二句引文，信息量更足一些。"])
        self.assertEqual(rqg.pick_quote(cands, {}), "这是完整的第二句引文，信息量更足一些。")
        self.assertIsNone(rqg.pick_quote(["半句话然后"], {}))
        self.assertIsNone(rqg.pick_quote(["这是完整的第一句引文。"], {}, used={"这是完整的第一句引文。"}))

    def test_scan_recap_quotes_across_modules(self):
        md = (
            "### 第一节\n> [!quote] 这是完整的第一句引文。\n\n"
            "### 第二节\n> [!quote] 我们把这套方案落地之后再去做投放然后\n"
        )
        total, issues = rqg.scan_recap_quotes(md, {})
        self.assertEqual(total, 2)
        self.assertEqual(len(issues), 1)
        self.assertIn("module#2", issues[0])

    def test_cli_pick_and_check(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "cleaned.md"
            src.write_text(
                "我们做了很多尝试。嗯，这个不行。真正的转折点是砍掉了低毛利业务。\n",
                encoding="utf-8",
            )
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = rqg.main(["--pick-from", str(src), "--no-default-terms", "--limit", "2"])
            self.assertEqual(rc, 0)
            self.assertIn("真正", buf.getvalue())  # 输出含候选行
            self.assertIn("picked", buf.getvalue())

            recap_md = tmp / "recap.md"
            recap_md.write_text("### 第一节\n> [!quote] 半句话然后\n", encoding="utf-8")
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                rc2 = rqg.main(["--recap", str(recap_md), "--no-default-terms"])
            self.assertEqual(rc2, 1)
            self.assertIn("[FAIL]", buf2.getvalue())

            recap_md.write_text("### 第一节\n> [!quote] 这是完整的第一句引文。\n", encoding="utf-8")
            buf3 = io.StringIO()
            with contextlib.redirect_stdout(buf3):
                rc3 = rqg.main(["--recap", str(recap_md), "--no-default-terms"])
            self.assertEqual(rc3, 0)
            self.assertIn("1 quote(s), 0 issue(s)", buf3.getvalue())


class TestCheckRecapR13(unittest.TestCase):
    def _run(self, html_path: str, *extra: str) -> str:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            check_recap.main(["check_recap.py", html_path, *extra])
        return buf.getvalue()

    def test_r13_catches_bad_quote_and_passes_clean(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            html = tmp / "recap.html"
            html.write_text("<html><body><h1>x</h1></body></html>", encoding="utf-8")

            clean_md = tmp / "clean.md"
            clean_md.write_text("### 第一节\n> [!quote] 这是完整的第一句引文。\n", encoding="utf-8")
            out_clean = self._run(str(html), "--input-md", str(clean_md))
            self.assertIn("R13 quote quality: OK (1 quote(s) pass)", out_clean)

            bad_md = tmp / "bad.md"
            bad_md.write_text("### 第一节\n> [!quote] 嗯，我们用万象点睛投流，\n", encoding="utf-8")
            out_bad = self._run(str(html), "--input-md", str(bad_md))
            self.assertIn("R13: quote quality:", out_bad)
            self.assertIn("module#1", out_bad)

            skipped = self._run(str(html))
            self.assertIn("R13 quote quality: SKIPPED (no --input-md)", skipped)

    def test_r13_quote_terms_option(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            html = tmp / "recap.html"
            html.write_text("<html><body><h1>x</h1></body></html>", encoding="utf-8")
            md = tmp / "r.md"
            md.write_text("### 第一节\n> [!quote] 这是带项目错词的完整句子。\n", encoding="utf-8")
            terms = tmp / "terms.json"
            terms.write_text(
                json.dumps([{"from": "项目错词", "to": "项目正词"}], ensure_ascii=False),
                encoding="utf-8",
            )
            out = self._run(str(html), "--input-md", str(md), "--quote-terms", str(terms))
            self.assertIn("R13: quote quality:", out)
            self.assertIn("项目错词", out)


if __name__ == "__main__":
    unittest.main()
