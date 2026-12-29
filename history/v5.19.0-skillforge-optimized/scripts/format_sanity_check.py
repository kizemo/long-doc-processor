#!/usr/bin/env python3
"""format_sanity_check.py — P1-4 格式自洽检查（v5.16）。

规则型检查（离线、可单测、只报不改、不调 LLM）：
  1. IPV4_SHAPE     IPv4 四段合法性 / 198.168.x.x 私网误写 / 占位符地址
  2. MODEL_FAMILY   模型版本白名单（GPT-6.3 等不在白名单）/ GBT 误写 / 多宝 DPC 误写
  3. MAGNITUDE      数字+单位量级异常候选（≥100 亿元 / ≥1,000,000 万元）
  4. ABBR_EXPAND    英文缩写首现无中文展开（AS / AFT / ASDE 等）
  5. ENUM_COUNT     数量词声明与紧随列表的实际条数不符（「三个步骤」只列 2 条）

用法：
    python scripts/format_sanity_check.py --md <file.md> [--report tmp/format_sanity.md]

退出码：0 = 无告警；1 = 有告警（只报不改）。
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# 规则常量
# ---------------------------------------------------------------------------

# 已知模型版本白名单（key = 版本号 + 可选后缀，去空格小写比较）
GPT_VERSION_WHITELIST = {
    "3.5", "4", "4o", "4.1", "4.5", "5", "5.0", "5.0pro", "5pro",
    "5.1", "5.2", "5.3", "5.4", "5.5", "o1", "o3",
}
MODEL_RE = re.compile(r"(?<![A-Za-z])(GPT|GBT)[\s\-]*(\d+(?:\.\d+)?)(?:\s*(Pro|pro|mini|Mini|Turbo|turbo|o))?")
DUOBAO_DPC_RE = re.compile(r"多宝\s*DPC", re.I)

ABBR_WHITELIST = {
    "AI", "ROI", "GMV", "SQL", "SOP", "API", "UI", "UX", "PDF", "PPT", "HTML",
    "CSS", "JS", "URL", "IP", "PC", "APP", "B2B", "B2C", "KPI", "OKR", "SKU",
    "SPU", "CPC", "CTR", "CVR", "UV", "PV", "ASIN", "FDE", "GPT", "CEO", "CTO",
    "COO", "CRM", "ERP", "OA", "HR", "IT", "FAQ", "OCR", "ASR", "LLM", "AIGC",
    "DPC", "AFT", "ASDE",  # 误写缩写由 MODEL/上下文规则报，这里避免重复刷屏
}
ABBR_RE = re.compile(r"(?<![A-Za-z])[A-Z]{2,6}(?![A-Za-z])")
EXPANSION_RE = re.compile(r"[（(][^）)]*[\u4e00-\u9fff][^）)]*[）)]")

DECL_RE = re.compile(
    r"(?<![\d一二两三四五六七八九十])"
    r"([一二两三四五六七八九十\d]{1,3})\s*"
    r"(个|项|条|种|步|类|阶段|场景|维度|部分|要素|原则|条件|方法|步骤|要点|方面)"
)
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]\s+|\d+[.、)]\s*|[（(]\d+[）)]\s*)")

MAGNITUDE_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(亿元|万元)")
IP_CAND_RE = re.compile(
    r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.([0-9A-Za-zxX*]{1,4})(?:\.([0-9A-Za-zxX*]{1,4}))?(?![\d.])"
)

CN_NUM = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def mask_code_fences(text: str) -> str:
    out: list[str] = []
    in_fence = False
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        is_fence = stripped.startswith("```") or stripped.startswith("~~~")
        if is_fence:
            in_fence = not in_fence
            out.append("".join("\n" if c == "\n" else " " for c in line))
        elif in_fence:
            out.append("".join("\n" if c == "\n" else " " for c in line))
        else:
            out.append(line)
    return "".join(out)


def _line_no(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


def _line_snippet(text: str, idx: int, width: int = 90) -> str:
    ls = text.rfind("\n", 0, idx) + 1
    le = text.find("\n", idx)
    if le < 0:
        le = len(text)
    return text[ls:le].strip()[:width]


def _cn_to_int(s: str) -> int | None:
    s = s.strip()
    if s.isdigit():
        return int(s)
    if s in CN_NUM:
        return CN_NUM[s]
    if len(s) == 2 and s[0] == "十" and s[1] in CN_NUM:
        return 10 + CN_NUM[s[1]]
    if len(s) == 2 and s[1] == "十" and s[0] in CN_NUM:
        return CN_NUM[s[0]] * 10
    if len(s) == 3 and s[1] == "十" and s[0] in CN_NUM and s[2] in CN_NUM:
        return CN_NUM[s[0]] * 10 + CN_NUM[s[2]]
    return None


# ---------------------------------------------------------------------------
# 五条规则
# ---------------------------------------------------------------------------

def check_ipv4(text: str) -> list[dict]:
    hits: list[dict] = []
    for m in IP_CAND_RE.finditer(text):
        a, b, c, d = m.group(1), m.group(2), m.group(3), m.group(4)
        raw = m.group(0)
        parts = [a, b, c] + ([d] if d is not None else [])
        all_digits = all(p.isdigit() for p in parts)
        if all_digits and d is not None:
            bad = [p for p in parts if not (0 <= int(p) <= 255)]
            if bad:
                hits.append({"rule": "IPV4_SHAPE", "severity": "high",
                             "line": _line_no(text, m.start()),
                             "message": f"IPv4 段值越界：{raw}",
                             "snippet": _line_snippet(text, m.start())})
            elif a == "198" and b == "168":
                hits.append({"rule": "IPV4_SHAPE", "severity": "high",
                             "line": _line_no(text, m.start()),
                             "message": f"私网地址误写：{raw} 应为 192.168.x.x",
                             "snippet": _line_snippet(text, m.start())})
            continue
        if all_digits and d is None:
            continue  # 三段纯数字（版本号等）不判
        if a == "198" and b == "168":
            hits.append({"rule": "IPV4_SHAPE", "severity": "high",
                         "line": _line_no(text, m.start()),
                         "message": f"私网地址误写：{raw} 应为 192.168.x.x",
                         "snippet": _line_snippet(text, m.start())})
        else:
            hits.append({"rule": "IPV4_SHAPE", "severity": "low",
                         "line": _line_no(text, m.start()),
                         "message": f"含占位符/非数字段的地址候选：{raw}",
                         "snippet": _line_snippet(text, m.start())})
    return hits


def check_model_family(text: str) -> list[dict]:
    hits: list[dict] = []
    for m in MODEL_RE.finditer(text):
        prefix, ver, suffix = m.group(1), m.group(2), (m.group(3) or "")
        raw = m.group(0)
        key = (ver + suffix).replace(" ", "").lower()
        if prefix == "GBT":
            hits.append({"rule": "MODEL_FAMILY", "severity": "high",
                         "line": _line_no(text, m.start()),
                         "message": f"模型族误写：{raw}（GBT 应为 GPT）",
                         "snippet": _line_snippet(text, m.start())})
        elif key not in GPT_VERSION_WHITELIST:
            hits.append({"rule": "MODEL_FAMILY", "severity": "medium",
                         "line": _line_no(text, m.start()),
                         "message": f"模型版本号不在白名单：{raw}",
                         "snippet": _line_snippet(text, m.start())})
    for m in DUOBAO_DPC_RE.finditer(text):
        hits.append({"rule": "MODEL_FAMILY", "severity": "high",
                     "line": _line_no(text, m.start()),
                     "message": f"模型名误写：{m.group(0)}（疑似「豆包」）",
                     "snippet": _line_snippet(text, m.start())})
    return hits


def check_magnitude(text: str) -> list[dict]:
    hits: list[dict] = []
    for m in MAGNITUDE_RE.finditer(text):
        num_s, unit = m.group(1).replace(",", ""), m.group(2)
        try:
            num = float(num_s)
        except ValueError:
            continue
        abnormal = (unit == "亿元" and num >= 100) or (unit == "万元" and num >= 1_000_000)
        if abnormal:
            hits.append({"rule": "MAGNITUDE", "severity": "medium",
                         "line": _line_no(text, m.start()),
                         "message": f"量级异常候选：{m.group(0)}（请核对单位/量级）",
                         "snippet": _line_snippet(text, m.start())})
    return hits


def check_abbr(text: str) -> list[dict]:
    hits: list[dict] = []
    seen: set[str] = set()
    for m in ABBR_RE.finditer(text):
        tok = m.group(0)
        if tok in ABBR_WHITELIST or tok in seen:
            continue
        seen.add(tok)
        win = text[max(0, m.start() - 30): min(len(text), m.end() + 40)]
        if EXPANSION_RE.search(win):
            continue
        # 紧邻中文后带括号解释已覆盖；否则视为首现无展开
        hits.append({"rule": "ABBR_EXPAND", "severity": "low",
                     "line": _line_no(text, m.start()),
                     "message": f"英文缩写首现无中文展开：{tok}",
                     "snippet": _line_snippet(text, m.start())})
    return hits


def check_enum_count(text: str) -> list[dict]:
    hits: list[dict] = []
    lines = text.splitlines()
    line_starts: list[int] = []
    pos = 0
    for ln in lines:
        line_starts.append(pos)
        pos += len(ln) + 1
    for m in DECL_RE.finditer(text):
        declared = _cn_to_int(m.group(1))
        if declared is None or declared < 2 or declared > 20:
            continue
        ln_idx = _line_no(text, m.start()) - 1
        if ln_idx >= len(lines):
            continue
        rest = lines[ln_idx][m.end() - line_starts[ln_idx]:]
        # 只在「声明后同句有冒号/如下/包括」时继续，降低误报
        if not re.search(r"[:：]|如下|包括|分别是", rest):
            continue
        j = ln_idx + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        items = 0
        while j < len(lines):
            s = lines[j]
            if not s.strip():
                # 允许列表项之间空行？通常不留空；遇空行结束
                break
            if LIST_ITEM_RE.match(s):
                items += 1
                j += 1
                continue
            break
        if items >= 1 and items != declared:
            hits.append({
                "rule": "ENUM_COUNT", "severity": "medium",
                "line": ln_idx + 1,
                "message": f"数量词不符：声明「{m.group(0)}」={declared}，实际列举 {items} 项",
                "snippet": _line_snippet(text, m.start()),
            })
    return hits


def check_format(text: str) -> list[dict]:
    masked = mask_code_fences(text)
    findings: list[dict] = []
    findings += check_ipv4(masked)
    findings += check_model_family(masked)
    findings += check_magnitude(masked)
    findings += check_abbr(masked)
    findings += check_enum_count(masked)
    findings.sort(key=lambda x: (x["line"], x["rule"]))
    return findings


def render_report(findings: list[dict], md_name: str, date_str: str) -> str:
    lines = [
        "# 格式自洽检查报告",
        "",
        f"- 生成时间：{date_str}",
        f"- 输入：`{md_name}`",
        f"- 告警数：**{len(findings)}**",
        "- 性质：**只报不改**（规则型检查，离线可跑，不调用 LLM；请人工裁决）",
        "",
    ]
    if not findings:
        lines.append("- 未发现格式自洽告警")
    else:
        lines += ["| # | 规则 | 级别 | 行号 | 说明 | 原句 |", "|---|---|---|---|---|---|"]
        for i, f in enumerate(findings, 1):
            snip = (f.get("snippet") or "").replace("|", "\\|")
            lines.append(
                f"| {i} | {f['rule']} | {f['severity']} | {f['line']} | {f['message']} | {snip} |"
            )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="P1-4 格式自洽检查（只报不改）")
    ap.add_argument("--md", required=True, type=Path)
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args(argv)
    if not args.md.exists():
        print(f"ERROR: 输入不存在: {args.md}", file=sys.stderr)
        return 2
    text = args.md.read_text(encoding="utf-8", errors="replace")
    findings = check_format(text)
    report = render_report(findings, args.md.name, time.strftime("%Y-%m-%d %H:%M:%S"))
    print(report)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8", newline="\n")
        print(f"[format-sanity] 报告 → {args.report}")
    print(f"[format-sanity] 告警 {len(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
