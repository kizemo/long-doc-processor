"""tests/test_post_pass_terms.py — P0-1 术语防线误替换修复的判别性测试。

事故（2026-12-26 三胖_全店布局实测）：默认库 `心里→新客`/`心客→新客` 无 context 保护，
把「中心里面」改成「中新客面」、把「你心里有个答法」改成「你新客有个答法」。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import post_pass_terms as ppt  # noqa: E402


def test_default_library_has_no_unprotected_short_rules():
    rules, skipped = ppt.load_rules(include_default=True)
    assert skipped == [], f"默认库不应再收 ≤2 字无 context 规则：{skipped}"
    keys = {r["from"] for r in rules}
    assert "心里" not in keys and "心客" not in keys


def test_default_rules_keep_center_text_untouched():
    rules, _ = ppt.load_rules(include_default=True)
    text = "中心里面有个东西，你心里有个答法，万象台投流。"
    out, counts = ppt.apply_context_safe_replace(text, rules)
    assert "中心里面" in out and "你心里有个答法" in out
    assert "万相台投流" in out
    assert counts.get("万象台→万相台") == 1


def test_risky_short_rule_in_default_file_is_skipped(tmp_path):
    f = tmp_path / "defaults.json"
    f.write_text(json.dumps({"rules": [
        {"from": "心里", "to": "新客", "context": ""},
        {"from": "万象台", "to": "万相台", "context": ""},
        {"from": "打爆", "to": "打散", "context": "同店"},
        {"from": "心客", "to": "新客"},
    ]}, ensure_ascii=False), encoding="utf-8")
    rules, skipped = ppt.load_rules(include_default=True, default_path=f)
    assert [r["from"] for r in rules] == ["万象台", "打爆"]
    assert [r["from"] for r in skipped] == ["心里", "心客"]


def test_terms_file_applies_short_rule_explicitly(tmp_path):
    terms = tmp_path / "terms.json"
    terms.write_text(json.dumps(
        {"rules": [{"from": "心里", "to": "新客", "context": ""}]},
        ensure_ascii=False), encoding="utf-8")
    rules, skipped = ppt.load_rules(include_default=True, terms_paths=[terms])
    assert skipped == []
    out, counts = ppt.apply_context_safe_replace("你心里有个答法", rules)
    assert out == "你新客有个答法"
    assert counts["心里→新客"] == 1


def test_cli_no_default_rules_and_terms(tmp_path):
    src = tmp_path / "in.md"
    src.write_text("中心里面，万象台。", encoding="utf-8")
    terms = tmp_path / "terms.json"
    terms.write_text(json.dumps(
        {"rules": [{"from": "里面", "to": "内", "context": "中心"}]},
        ensure_ascii=False), encoding="utf-8")
    rc = ppt.main(["--file", str(src), "--no-default-rules", "--terms", str(terms)])
    assert rc == 0
    assert src.read_text(encoding="utf-8") == "中心内，万象台。"


def test_cli_file_default_keeps_center(tmp_path):
    src = tmp_path / "in.md"
    src.write_text("中心里面，万象台。", encoding="utf-8")
    rc = ppt.main(["--file", str(src)])
    assert rc == 0
    txt = src.read_text(encoding="utf-8")
    assert "中心里面" in txt and "万相台" in txt


def test_context_rule_requires_context_window():
    rules = [{"from": "打爆", "to": "打散", "context": "同店"}]
    out, counts = ppt.apply_context_safe_replace("同店打爆了", rules)
    assert out == "同店打散了" and counts["打爆→打散"] == 1
    out2, counts2 = ppt.apply_context_safe_replace("把销量打爆", rules)
    assert out2 == "把销量打爆" and counts2["打爆→打散"] == 0
