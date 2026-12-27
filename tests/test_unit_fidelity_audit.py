"""test_unit_fidelity_audit.py — v5.9 单位保真审计 + G24 门禁。

覆盖：
- unit_conflict：源「66.8 万人」 vs 成品「66.8 万元」→ high / 必须修；
- 源单位一致 → 不报；不同量级/「亿人力」不误报；
- unit_unattested：源只有裸「515万」成品补「515 万元」→ medium / 待确认；
- internal_conflict：无源时成品内同数值混用 1.4 万元 + 1.4 万人 → medium；
- AI 笔记源冲突（1.4 万人 vs 成品 1.4 万元）→ high；
- --keep 豁免 → 已豁免、退出码 0；
- 报告表格字段与 CLI 退出码（1 有 high / 0 无 high / 2 缺文件）；
- G24 门禁：high 未处置 FAIL、已改/已豁免/正常放行、medium 不判、无报告 PASS；
- verify_all 薄包装 RuleResult 名 G24_UNIT_FIDELITY。
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

import unit_fidelity_audit as ufa  # noqa: E402
from scripts.check_quality_gates import check_g24, parse_unit_report  # noqa: E402
from scripts.verify_all import verify_g24_unit_fidelity  # noqa: E402

UNIT_HEADER = (
    "| 数值 | 成品单位 | 次数 | 源单位 | 等级 | 处置 | 示例 |\n"
    "|---|---|---|---|---|---|---|\n"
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


class TestUnitAudit(_TempDirCase):
    def test_raw_unit_conflict_high(self):
        res = ufa.audit_units("9 月需要 66.8 万元的人群资产。", raw_text="需要 66.8 万人来承接。")
        self.assertEqual(res["high_count"], 1)
        issue = res["issues"][0]
        self.assertEqual(issue["kind"], "unit_conflict")
        self.assertEqual(issue["level"], "high")
        self.assertEqual(issue["action"], "必须修")
        self.assertEqual(issue["source_units"], ["万人"])
        self.assertIn("66.8 万人", issue["suggestion"])

    def test_matching_unit_ok(self):
        res = ufa.audit_units("9 月需要 66.8 万人的人群资产。", raw_text="需要 66.8 万人来承接。")
        self.assertEqual(res["high_count"], 0)
        self.assertEqual([i for i in res["issues"] if i["token"] == "66.8万人"], [])

    def test_bare_source_medium(self):
        res = ufa.audit_units("这里是 515 万元的人群资产。", raw_text="这里的 515万 怎么分配。")
        self.assertEqual(res["high_count"], 0)
        self.assertEqual(res["medium_count"], 1)
        issue = res["issues"][0]
        self.assertEqual(issue["kind"], "unit_unattested")
        self.assertEqual(issue["action"], "待确认")

    def test_internal_conflict_medium(self):
        # 无源时成品内混用仅判 medium（可能并存两个真实数量），不判红
        res = ufa.audit_units("先写 1.4 万元，后写 1.4 万人。")
        self.assertEqual(res["high_count"], 0)
        mids = [i for i in res["issues"] if i["level"] == "medium"]
        self.assertEqual(len(mids), 2)
        self.assertTrue(all(i["kind"] == "internal_conflict" for i in mids))

    def test_money_context_downgrades_to_medium(self):
        res = ufa.audit_units("预计利润为 6.8 万元。", raw_text="6.8 万人当中只有一部分购买。")
        self.assertEqual(res["high_count"], 0)
        self.assertEqual(res["medium_count"], 1)
        issue = res["issues"][0]
        self.assertEqual(issue["kind"], "unit_context_money")
        self.assertEqual(issue["action"], "待确认")

    def test_different_scale_or_other_unit_not_conflict(self):
        # 1.4 元 与 1.4 万人 量级不同，不算单位错误
        res = ufa.audit_units("单价 1.4 元，人群 1.4 万人。", raw_text="人群 1.4 万人。")
        self.assertEqual(res["high_count"], 0)
        self.assertEqual(res["medium_count"], 0)
        # 源 100 元、成品 100 万元 不同量级，不按冲突报
        res2 = ufa.audit_units("预算 100 万元。", raw_text="单价 100 元。")
        self.assertEqual(res2["high_count"], 0)
        # 「亿人力」不是单位「亿人」
        res3 = ufa.audit_units("目标是 1.56 亿元。", raw_text="干 1.56亿人力减了。")
        self.assertEqual(res3["high_count"], 0)

    def test_ai_note_conflict_high(self):
        res = ufa.audit_units("实际承接只有 1.4 万元。", note_text="最多承接 1.4 万人（约 2%）")
        self.assertEqual(res["high_count"], 1)
        self.assertEqual(res["issues"][0]["kind"], "unit_conflict")

    def test_keep_exempts(self):
        res = ufa.audit_units("需要 66.8 万元。", raw_text="需要 66.8 万人。", keep=["66.8万元"])
        self.assertEqual(res["high_count"], 0)
        self.assertEqual(res["issues"][0]["action"], "已豁免")

    def test_cli_outputs_and_exit_codes(self):
        md = self._write("clean.md", "需要 66.8 万元的人群资产。\n")
        raw = self._write("raw.md", "需要 66.8 万人。\n")
        rc = ufa.main(["--cleaned", str(md), "--raw", str(raw)])
        self.assertEqual(rc, 1)
        rep = self.tmp / "unit_report.md"
        js = self.tmp / "unit_candidates.json"
        self.assertTrue(rep.exists() and js.exists())
        text = rep.read_text(encoding="utf-8")
        self.assertIn("| 66.8 | 万元 | 1 | 万人 | high | 必须修 |", text)
        rows = parse_unit_report(rep)
        self.assertEqual(len(rows), 1)
        # keep 后退出码 0
        rc2 = ufa.main(["--cleaned", str(md), "--raw", str(raw), "--keep", "66.8万元"])
        self.assertEqual(rc2, 0)
        self.assertEqual(ufa.main(["--cleaned", str(self.tmp / "missing.md")]), 2)


class TestG24Gate(_TempDirCase):
    def _md(self):
        return self._write("clean.md", "# 标题\n\n正文。\n")

    def test_high_unresolved_fails(self):
        md = self._md()
        self._write("unit_report.md", UNIT_HEADER
                    + "| 66.8 | 万元 | 15 | 万人 | high | 必须修 | L216 x |\n")
        r = check_g24(md)
        self.assertFalse(r.passed)
        self.assertEqual(r.name, "G24_UNIT_FIDELITY")
        self.assertIn("66.8", "\n".join(r.details))
        self.assertEqual(verify_g24_unit_fidelity(md).name, "G24_UNIT_FIDELITY")

    def test_resolved_and_exempt_pass(self):
        md = self._md()
        self._write("unit_report.md", UNIT_HEADER
                    + "| 66.8 | 万元 | 15 | 万人 | high | 已改 | L216 x |\n"
                    + "| 1.4 | 万元 | 1 | 万人 | high | 已豁免 | L813 x |\n"
                    + "| 515 | 万元 | 2 | 裸万 | medium | 待确认 | L1605 x |\n")
        r = check_g24(md)
        self.assertTrue(r.passed)
        self.assertIn("豁免 1", r.message)

    def test_missing_report_passes(self):
        md = self._md()
        r = check_g24(md)
        self.assertTrue(r.passed)
        self.assertIn("无 unit_report.md", r.message)


if __name__ == "__main__":
    unittest.main()
