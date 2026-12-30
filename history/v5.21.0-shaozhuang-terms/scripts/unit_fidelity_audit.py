# -*- coding: utf-8 -*-
"""unit_fidelity_audit.py — v5.9 单位保真审计（防止「66.8 万」被擅自补成「66.8 万元」）。

背景：ASR 转写常写「66.8 万」不带量词单位，后续 LLM 改写会按语境猜成「万元 / 万人」；
原文 / AI 笔记其实已给出正确单位（如 raw 57 次「66.8 万人」、0 次「66.8 万元」），
但旧管线只查词与数字守恒，不查「数值 + 单位」是否与源一致。

判定（只比较同量级的「元↔人」对：万元↔万人、亿元↔亿人；不带 万/亿 的单字元/人碰撞多不判红）：
- high / unit_conflict：同一数值在源（raw 转写 / AI 笔记）带对侧单位、且没有成品单位（如源 66.8 万人 → 成品 66.8 万元）；
- medium / unit_context_money：同上但成品处于支出/利润/金额等金额语境（可能是另一笔真实金额，降级待确认）；
- medium / internal_conflict：同一数值在成品内同时出现对侧单位（如 1.4 万元 + 1.4 万人，需结合语境确认）；
- medium / unit_unattested：源只有不带单位的「X 万 / X 亿」，成品擅自补了「万元 / 亿元 / 万人 / 亿人」；
- 不同量级（1.4 元 vs 1.4 万人）、其它单位共现或源未见数值都不报。

输出：tmp/unit_report.md（G24 读取）+ tmp/unit_candidates.json。
处置写进报告「处置」列：必须修 / 待确认 / 已改 / 已豁免 / 正常；`--keep 66.8万元` 标已豁免。
退出码：0 无 high 必须修；1 有 high 必须修；2 输入缺失。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

_UNIT_ALT = "亿元|万元|万人|亿人|元|人"
_NUM = r"(?<![\d.,])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
_TARGET_RE = re.compile(_NUM + r"\s*(" + _UNIT_ALT + r")(?![力民口员工次均数])")
_BARE_RE = re.compile(_NUM + r"\s*[万亿](?![元人])")
# 只比较同量级的「元↔人」对（万元↔万人、亿元↔亿人）；
# 不带 万/亿 的单字「元/人」（1 元 / 5 人）数值碰撞多，不判 red，避免误报。
_COUNTERPART = {"万元": "万人", "万人": "万元", "亿元": "亿人", "亿人": "亿元"}
# 金额语境护：成品处在这些词附近时，「X 万元」很可能确实是金额（利润/投入/支出…），降级为待确认。
_MONEY_CUES = re.compile(
    r"支出|投入|利润|金额|收入层级|费用|成本|广告费|预算|花费|工资|领取|定价|售价|客单价|销售额|营收|亏损|投产|付费"
)


def norm_num(s: str) -> str:
    s = s.replace(",", "")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s or "0"


def _collect_units(text: str) -> tuple[dict[str, set[str]], dict[str, int]]:
    """从源文本抽取 {数值: {单位...}} 与 {数值: 裸万/亿次数}。"""
    units: dict[str, set[str]] = {}
    bare: dict[str, int] = {}
    for m in _TARGET_RE.finditer(text):
        n = norm_num(m.group(1))
        units.setdefault(n, set()).add(m.group(2))
    for m in _BARE_RE.finditer(text):
        n = norm_num(m.group(1))
        bare[n] = bare.get(n, 0) + 1
    return units, bare


def _doc_lines(text: str):
    in_fence = False
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield i, line


def extract_target_tokens(text: str) -> list[dict]:
    out: list[dict] = []
    lines = text.splitlines()
    for lineno, line in _doc_lines(text):
        # 普通正文只看本行（避免相邻行金额词误降级）；表格行看 ±3 行以取表头/说明语境
        if line.lstrip().startswith("|"):
            window = " ".join(lines[max(0, lineno - 4):lineno + 3])
        else:
            window = line
        for m in _TARGET_RE.finditer(line):
            out.append({
                "num": norm_num(m.group(1)),
                "unit": m.group(2),
                "token": norm_num(m.group(1)) + m.group(2),
                "line": lineno,
                "context": line.strip()[:80],
                "window": window,
            })
    return out


def _suggest(num: str, src_units: set[str]) -> str:
    if not src_units:
        return "对照转写原文/AI 笔记确认单位"
    prefs = [u for u in ("万人", "万元", "人", "元", "亿人", "亿元") if u in src_units]
    return " / ".join(f"{num} {u}" for u in prefs) or " / ".join(sorted(src_units))


def audit_units(text: str, raw_text: str = "", note_text: str = "",
                keep: list[str] | None = None) -> dict:
    keep_set = {k.replace(" ", "") for k in (keep or [])}
    src_units, src_bare = _collect_units((raw_text or "") + "\n" + (note_text or ""))
    tokens = extract_target_tokens(text)
    doc_units: dict[str, set[str]] = {}
    grouped: dict[tuple[str, str], list[dict]] = {}
    for t in tokens:
        doc_units.setdefault(t["num"], set()).add(t["unit"])
        grouped.setdefault((t["num"], t["unit"]), []).append(t)

    issues: list[dict] = []
    for (num, unit), items in sorted(grouped.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        src = src_units.get(num, set())
        cp = _COUNTERPART.get(unit)
        kind = ""
        level = ""
        action = ""
        if cp and cp in src and unit not in src:
            # 只有该 (数值,单位) 的**全部**出现都处于金额语境时才降级；只要有一处非金额语境就按 high 处理
            money_ctx = unit in ("万元", "亿元") and all(
                bool(_MONEY_CUES.search(it.get("window", it["context"]))) for it in items)
            if money_ctx:
                kind, level, action = "unit_context_money", "medium", "待确认"
                suggestion = f"源为 {_suggest(num, {cp})}；成品处于金额语境，需确认是否同指"
            else:
                kind, level, action = "unit_conflict", "high", "必须修"
                suggestion = f"源为 {_suggest(num, {cp})}"
        elif cp and cp in doc_units.get(num, set()):
            kind, level, action = "internal_conflict", "medium", "待确认"
            suggestion = f"同数值混用单位：{unit} / {cp}（元↔人，需结合语境确认）"
        elif unit in ("万元", "亿元", "万人", "亿人") and not src and src_bare.get(num):
            kind, level, action = "unit_unattested", "medium", "待确认"
            suggestion = f"源仅见「{num} 万/亿」未带单位，不得擅自补「{unit}」"
        else:
            continue
        token = num + unit
        if token in keep_set or token.replace(" ", "") in keep_set:
            action = "已豁免"
        issues.append({
            "num": num,
            "unit": unit,
            "token": token,
            "count": len(items),
            "source_units": sorted(src) if src else [],
            "source_bare": bool(src_bare.get(num)),
            "kind": kind,
            "level": level,
            "action": action,
            "suggestion": suggestion,
            "examples": [f"L{x['line']} {x['context']}" for x in items[:2]],
        })

    high = [i for i in issues if i["level"] == "high" and i["action"] == "必须修"]
    medium = [i for i in issues if i["level"] == "medium" and i["action"] == "待确认"]
    return {"issues": issues, "high_count": len(high), "medium_count": len(medium),
            "total_tokens": len(tokens)}


def render_report(result: dict, cleaned: Path, raw: Path | None, note: Path | None,
                  date_str: str | None = None) -> str:
    date_str = date_str or _dt.date.today().isoformat()
    issues = result["issues"]
    lines = [
        "# 单位保真审计报告（unit_fidelity_audit v5.9）",
        "",
        f"- 日期：{date_str}",
        f"- 成品：`{cleaned}`",
        f"- 转写源：`{raw}`" if raw else "- 转写源：未提供",
        f"- AI 笔记源：`{note}`" if note else "- AI 笔记源：未提供",
        f"- 汇总：high={result['high_count']} / medium={result['medium_count']} / 检查 token={result['total_tokens']}",
        "",
        "| 数值 | 成品单位 | 次数 | 源单位 | 等级 | 处置 | 示例 |",
        "|---|---|---|---|---|---|---|",
    ]
    if not issues:
        lines.append("| - | - | 0 | - | - | 正常 | 无单位冲突 |")
    for i in issues:
        ex = "<br>".join(x.replace("|", "\\|") for x in i["examples"])
        lines.append(
            f"| {i['num']} | {i['unit']} | {i['count']} | "
            f"{'、'.join(i['source_units']) or ('裸万' if i['source_bare'] else '-')} | "
            f"{i['level']} | {i['action']} | {ex} |"
        )
    lines += [
        "",
        "> 判定（只比较同量级「元↔人」对：万元↔万人、亿元↔亿人、元↔人）：`unit_conflict`=源为对侧单位（必须修）；",
        "> `internal_conflict`=成品内同数值混用对侧单位（必须修）；`unit_unattested`=源仅见裸「X 万/亿」成品擅自补单位（待确认）。",
        "> G24 只对 `high` 且处置非 已改/已豁免/正常 的条目判红。项目确认保留可 `--keep 66.8万元` 标已豁免。",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="v5.9 单位保真审计（数值+单位与源一致性）")
    ap.add_argument("--cleaned", type=Path, required=True)
    ap.add_argument("--raw", type=Path, default=None)
    ap.add_argument("--note", type=Path, default=None)
    ap.add_argument("--report", type=Path, default=None)
    ap.add_argument("--json", dest="json_out", type=Path, default=None)
    ap.add_argument("--keep", action="append", default=[])
    args = ap.parse_args(argv)
    if not args.cleaned.exists():
        print(f"ERROR: 文件不存在: {args.cleaned}", file=sys.stderr)
        return 2
    text = args.cleaned.read_text(encoding="utf-8")
    raw_text = args.raw.read_text(encoding="utf-8") if args.raw and args.raw.exists() else ""
    note_text = args.note.read_text(encoding="utf-8") if args.note and args.note.exists() else ""
    result = audit_units(text, raw_text, note_text, keep=args.keep)
    report = args.report or args.cleaned.parent / "unit_report.md"
    js = args.json_out or args.cleaned.parent / "unit_candidates.json"
    report.write_text(render_report(result, args.cleaned.resolve(), args.raw, args.note),
                      encoding="utf-8", newline="\n")
    js.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    for i in result["issues"]:
        print(f"[{i['level']}] {i['token']} ×{i['count']} -> {i['action']} | {i['suggestion']}")
    print(f"unit fidelity: high={result['high_count']} medium={result['medium_count']} "
          f"report={report}")
    return 1 if result["high_count"] else 0


if __name__ == "__main__":
    sys.exit(main())
