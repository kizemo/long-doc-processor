#!/usr/bin/env python3
"""check_quality_gates.py — 全文版表达质量门禁（G20a / G20b / G21 / G22 / G23）。

| 门禁 | 名称 | 判据 |
|---|---|---|
| G20a | 疑似误听词 | 已知错词表命中 = 0；`asr_todo_listen.md` 里标「必须修」的词在正文/标题命中 = 0 |
| G20b | 未裁决词 | `asr_todo_listen.md` / `lexical_report.md` 中「必须修」「待确认」词在正文/标题命中 = 0 |
| G21 | 单节段落数 | 叶子小节（H2/H3/H4）连续散文段 > 8 段，或正文 > 1,200 字且无子标题 |
| G22 | 口语残留 | 口语填充词表（`refine_stage.ORAL` + 扩展）命中 = 0；行首时间戳 = 0 |
| G23 | 词法保真 | `lexical_report.md` 中证据等级 high 且未处置（非 已改/已豁免/正常）的候选 = 0；keep 豁免显示计数 |

设计口径：
- 机器只判「确定性的坏信号」，不评判表达好坏（那是 S5 人工通读的事）；
- 代码块（``` / ~~~）内一律豁免；
- G20a 读取 skill 内置 `references/asr_corrections.yaml` + 项目级 `asr_corrections.yaml`
  （发现顺序：环境变量 LDP_ASR_CORRECTIONS → md 同目录 → md 的 ../tmp → CWD）；
  规则标 `keep: true` 视为项目豁免（不进已知错词表，带理由留档）；
- G20b/G23 默认自动发现 md 同目录的 `asr_todo_listen.md` / `lexical_report.md`（不存在则跳过）；
- `verify_all.py` 把各函数包装成 RuleResult 挂进 RULES。

CLI:
    python scripts/check_quality_gates.py <md> [--json out.json] [--todo todo.md]
                                          [--lexical-report lexical_report.md]
退出码：0 = 全部门禁 PASS；1 = 有 FAIL；2 = 输入错误
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SKILL_ROOT = Path(__file__).resolve().parent.parent
BUILTIN_CORRECTIONS = SKILL_ROOT / "references" / "asr_corrections.yaml"

sys.path.insert(0, str(Path(__file__).parent))


@dataclass
class GateResult:
    name: str
    passed: bool
    message: str = ""
    details: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 公共：规则加载 / 表格解析
# ---------------------------------------------------------------------------

def _load_yaml_rules(path: Path) -> list[dict]:
    if not path or not Path(path).exists():
        return []
    try:
        import yaml
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    out: list[dict] = []
    for r in data.get("rules", []) if isinstance(data, dict) else []:
        if not isinstance(r, dict) or not r.get("from"):
            continue
        out.append({
            "from": str(r.get("from", "")),
            "to": str(r.get("to", "") or ""),
            "context": str(r.get("context", "") or ""),
            "keep": bool(r.get("keep")),
            "reason": str(r.get("reason", "") or ""),
        })
    return out


def discover_correction_paths(md_path: Path | None = None) -> list[Path]:
    """按优先级列出项目级 asr_corrections.yaml（不含内置）。"""
    cands: list[Path] = []
    env = os.environ.get("LDP_ASR_CORRECTIONS")
    if env:
        cands.append(Path(env))
    if md_path is not None:
        md_path = Path(md_path)
        cands.append(md_path.parent / "asr_corrections.yaml")
        cands.append(md_path.parent.parent / "tmp" / "asr_corrections.yaml")
    cands.append(Path.cwd() / "asr_corrections.yaml")
    out: list[Path] = []
    seen: set[str] = set()
    for p in cands:
        key = str(p.resolve()).lower() if p.exists() else str(p).lower()
        if key in seen or not p.exists():
            continue
        if BUILTIN_CORRECTIONS.exists() and p.resolve() == BUILTIN_CORRECTIONS.resolve():
            continue
        seen.add(key)
        out.append(p)
    return out


def load_gate_rules(md_path: Path | None = None,
                    extra_paths: list[str | Path] | None = None) -> list[dict]:
    """内置规则 + 项目级规则（同 from 时项目级覆盖内置）。"""
    merged: dict[str, dict] = {}
    paths = [BUILTIN_CORRECTIONS] + [Path(p) for p in (extra_paths or [])] + discover_correction_paths(md_path)
    for p in paths:
        for r in _load_yaml_rules(Path(p)):
            # 自映射规则（from == to）是音近占位/白名单，不是「疑似误听」：
            # 否则像 主图→主图、点击率→点击率 会把正常正文报成 G20 残留。
            # keep:true 是项目显式豁免（带 reason），同样不进已知错词表。
            if not r.get("from") or r["from"] == r.get("to") or r.get("keep"):
                continue
            merged[r["from"]] = r
    return list(merged.values())


def extract_must_fix_terms(todo_path: Path) -> list[str]:
    """从 `asr_todo_listen.md` 的表格里抽取「必须修」行的原文词。"""
    if not todo_path or not Path(todo_path).exists():
        return []
    text = Path(todo_path).read_text(encoding="utf-8")
    header: list[str] | None = None
    terms: list[str] = []
    word_idx = -1
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            if any("原文词" in c or c in ("原词", "误听词") for c in cells):
                header = cells
                for i, c in enumerate(cells):
                    if "原文词" in c or c in ("原词", "误听词"):
                        word_idx = i
                        break
            continue
        if all(set(c) <= set("-: ") or c == "" for c in cells):
            continue
        if not any("必须修" in c for c in cells):
            continue
        w = ""
        if 0 <= word_idx < len(cells):
            w = cells[word_idx]
        if not w:
            for c in cells:
                if 1 < len(c) < 10 and not c.startswith("必须修"):
                    w = c
                    break
        if w:
            terms.append(w)
    return terms


# ---------------------------------------------------------------------------
# G20a 疑似误听词
# ---------------------------------------------------------------------------

def _iter_unfenced_lines(content: str):
    in_fence = False
    for i, line in enumerate(content.splitlines(), 1):
        st = line.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        yield i, line


def check_g20(md_path: Path, corrections_paths: list[str | Path] | None = None,
              todo_path: str | Path | None = None,
              must_fix_terms: list[str] | None = None) -> GateResult:
    """G20：已知错词目录 + 「必须修」待回听词在正文命中 = 0。"""
    md_path = Path(md_path)
    content = md_path.read_text(encoding="utf-8")
    rules = load_gate_rules(md_path, extra_paths=corrections_paths)
    hits: list[str] = []
    for lineno, line in _iter_unfenced_lines(content):
        for r in rules:
            frm = r["from"]
            if not frm or frm not in line:
                continue
            ctx = r.get("context", "")
            if ctx:
                ok = False
                for m in re.finditer(re.escape(frm), line):
                    win = line[max(0, m.start() - 50): m.end() + 50]
                    if ctx in win:
                        ok = True
                        break
                if not ok:
                    continue
            hits.append(f"L{lineno} 疑似误听 {frm!r}→{r['to']!r}: {line.strip()[:70]}")
    # 「必须修」清单
    if must_fix_terms is None:
        todo = Path(todo_path) if todo_path else md_path.parent / "asr_todo_listen.md"
        must_fix_terms = extract_must_fix_terms(todo) if Path(todo).exists() else []
    for term in must_fix_terms:
        if not term:
            continue
        for lineno, line in _iter_unfenced_lines(content):
            if term in line:
                hits.append(f"L{lineno} 必须修条目未修 {term!r}: {line.strip()[:70]}")
    hits = list(dict.fromkeys(hits))
    return GateResult(
        name="G20_ASR_SUSPECT",
        passed=len(hits) == 0,
        message=f"{len(hits)} 处疑似误听/必须修残留" if hits else "PASS",
        details=hits[:20],
    )


# ---------------------------------------------------------------------------
# G20b 未裁决词（todo「待确认」+ lexical_report 待处置） / G23 词法保真高置信
# ---------------------------------------------------------------------------

def _parse_md_table(text: str) -> tuple[list[str], list[list[str]]]:
    """解析第一个 markdown 表格，返回 (header, rows)。"""
    header: list[str] = []
    rows: list[list[str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not header:
            header = cells
            continue
        if all(set(c) <= set("-: ") or c == "" for c in cells):
            continue
        rows.append(cells)
    return header, rows


def _col(header: list[str], *names: str) -> int:
    for i, h in enumerate(header):
        if any(n in h for n in names):
            return i
    return -1


def extract_pending_terms(todo_path: str | Path | None) -> list[str]:
    """从 `asr_todo_listen.md` 抽取状态为「必须修」或「待确认」的原文词。"""
    p = Path(todo_path) if todo_path else None
    if not p or not p.exists():
        return []
    header, rows = _parse_md_table(p.read_text(encoding="utf-8"))
    if not header:
        return []
    word_idx = _col(header, "原文词", "原词", "误听词")
    if word_idx < 0:
        for i, h in enumerate(header):
            if h in ("原词", "误听词"):
                word_idx = i
                break
    status_idx = _col(header, "状态")
    terms: list[str] = []
    for cells in rows:
        status = (cells[status_idx] if 0 <= status_idx < len(cells)
                  else " ".join(cells))
        if not any(k in status for k in ("必须修", "待确认")):
            continue
        w = cells[word_idx] if 0 <= word_idx < len(cells) else ""
        if not w or w in ("-", "无"):
            continue
        terms.append(w)
    return list(dict.fromkeys(terms))


def parse_lexical_report(report_path: str | Path | None) -> list[dict]:
    """解析 `lexical_report.md` 表格行。"""
    p = Path(report_path) if report_path else None
    if not p or not p.exists():
        return []
    header, rows = _parse_md_table(p.read_text(encoding="utf-8"))
    if not header:
        return []
    i_cand = _col(header, "候选")
    i_type = _col(header, "类型")
    i_cnt = _col(header, "出现数")
    i_to = _col(header, "建议正词", "正词")
    i_ev = _col(header, "证据等级", "置信")
    i_act = _col(header, "处置", "状态")
    out: list[dict] = []
    for cells in rows:
        def get(i: int) -> str:
            return cells[i] if 0 <= i < len(cells) else ""
        cand = get(i_cand)
        if not cand or cand in ("-", "无"):
            continue
        out.append({
            "candidate": cand,
            "type": get(i_type),
            "count": get(i_cnt),
            "to": get(i_to),
            "confidence": get(i_ev).strip().lower(),
            "action": get(i_act),
        })
    return out


def extract_lexical_pending_terms(report_path: str | Path | None) -> list[str]:
    """从 `lexical_report.md` 抽取处置为「必须修」或「待确认」的候选词。"""
    terms: list[str] = []
    for r in parse_lexical_report(report_path):
        if any(k in r["action"] for k in ("必须修", "待确认")):
            terms.append(r["candidate"])
    return list(dict.fromkeys(terms))


def _default_lexical_report(md_path: Path, lexical_report: str | Path | None) -> Path:
    if lexical_report is not None:
        return Path(lexical_report)
    return Path(md_path).parent / "lexical_report.md"


def check_g20b(md_path: Path, todo_path: str | Path | None = None,
               lexical_report: str | Path | None = None) -> GateResult:
    """G20b：todo / lexical_report 中「必须修」「待确认」词在正文或标题命中 = 0。"""
    md_path = Path(md_path)
    content = md_path.read_text(encoding="utf-8")
    todo = Path(todo_path) if todo_path else md_path.parent / "asr_todo_listen.md"
    report = _default_lexical_report(md_path, lexical_report)
    terms = extract_pending_terms(todo) + extract_lexical_pending_terms(report)
    terms = list(dict.fromkeys(t for t in terms if t))
    hits: list[str] = []
    for term in terms:
        for lineno, line in _iter_unfenced_lines(content):
            if term in line:
                hits.append(f"L{lineno} 未裁决/待处置词 {term!r}: {line.strip()[:70]}")
    hits = list(dict.fromkeys(hits))
    return GateResult(
        name="G20B_PENDING_TERMS",
        passed=len(hits) == 0,
        message=f"{len(hits)} 处未裁决/待处置词残留" if hits else "PASS",
        details=hits[:20],
    )


def check_g23(md_path: Path, lexical_report: str | Path | None = None) -> GateResult:
    """G23：lexical_report 中证据等级 high 且未处置（非 已改/已豁免/正常）的候选 = 0。"""
    md_path = Path(md_path)
    report = _default_lexical_report(md_path, lexical_report)
    if not report.exists():
        return GateResult(name="G23_LEXICAL_HIGH_CONF", passed=True,
                          message="PASS（无 lexical_report.md）")
    rows = parse_lexical_report(report)
    exempt = [r for r in rows if "豁免" in r["action"]]
    bad = [
        r for r in rows
        if r["confidence"] == "high"
        and not any(k in r["action"] for k in ("已改", "已豁免", "正常"))
    ]
    details = [
        f"高置信未处置 {r['candidate']!r}（建议 {r['to'] or '-'}，处置 {r['action'] or '-'}）"
        for r in bad
    ]
    if bad:
        msg = f"{len(bad)} 条高置信未处置候选（豁免 {len(exempt)}）"
    else:
        msg = f"PASS（豁免 {len(exempt)}）" if exempt else "PASS"
    return GateResult(name="G23_LEXICAL_HIGH_CONF", passed=len(bad) == 0,
                      message=msg, details=details[:20])


# ---------------------------------------------------------------------------
# G24 单位保真（v5.9）：unit_report.md 中 high 且未处置的单位冲突 = 0
# ---------------------------------------------------------------------------

def _default_unit_report(md_path: Path, unit_report: str | Path | None) -> Path:
    if unit_report is not None:
        return Path(unit_report)
    return Path(md_path).parent / "unit_report.md"


def parse_unit_report(report_path: str | Path | None) -> list[dict]:
    """解析 `unit_report.md` 表格行（跳过汇总/占位行）。"""
    p = Path(report_path) if report_path else None
    if not p or not p.exists():
        return []
    header, rows = _parse_md_table(p.read_text(encoding="utf-8"))
    if not header:
        return []
    i_num = _col(header, "数值")
    i_unit = _col(header, "成品单位", "单位")
    i_cnt = _col(header, "次数")
    i_src = _col(header, "源单位")
    i_ev = _col(header, "等级", "置信")
    i_act = _col(header, "处置", "状态")
    out: list[dict] = []
    for cells in rows:
        def get(i: int) -> str:
            return cells[i] if 0 <= i < len(cells) else ""
        num = get(i_num)
        if not num or num in ("-", "无"):
            continue
        out.append({
            "num": num,
            "unit": get(i_unit),
            "count": get(i_cnt),
            "source_units": get(i_src),
            "level": get(i_ev).strip().lower(),
            "action": get(i_act),
        })
    return out


def check_g24(md_path: Path, unit_report: str | Path | None = None) -> GateResult:
    """G24 单位保真：`unit_report.md` 中 high 且未处置（非 已改/已豁免/已确认/正常）条目 = 0。"""
    md_path = Path(md_path)
    report = _default_unit_report(md_path, unit_report)
    if not report.exists():
        return GateResult(name="G24_UNIT_FIDELITY", passed=True,
                          message="PASS（无 unit_report.md）")
    rows = parse_unit_report(report)
    exempt = [r for r in rows if "已豁免" in r["action"]]
    bad = [
        r for r in rows
        if r["level"] == "high"
        and not any(k in r["action"] for k in ("已改", "已豁免", "已确认", "正常"))
    ]
    details = [
        f"单位冲突未处置 {r['num']} {r['unit']}（源单位 {r['source_units'] or '-'}，"
        f"出现 {r['count'] or '-'} 次，处置 {r['action'] or '-'}）"
        for r in bad
    ]
    if bad:
        msg = f"{len(bad)} 条 high 单位冲突未处置（豁免 {len(exempt)}）"
    else:
        msg = f"PASS（豁免 {len(exempt)}）" if exempt else "PASS"
    return GateResult(name="G24_UNIT_FIDELITY", passed=len(bad) == 0,
                      message=msg, details=details[:20])


# ---------------------------------------------------------------------------
# G21 单节段落数 / 字数
# ---------------------------------------------------------------------------

G21_MAX_PROSE_PARAS = 8
G21_MAX_SECTION_CHARS = 1200

_HEADING_RE = re.compile(r"^(#{2,4})\s+(.*?)\s*$")


def _is_prose_block(lines: list[str]) -> bool:
    first = lines[0].strip()
    if not first:
        return False
    if first.startswith(("#", "|", ">", "```", "~~~", "<figure", "<div",
                         "<table", "<img", "![", "<!--")):
        return False
    if re.match(r"^\[\[[A-Za-z_]+_\d+\]\]$", first):
        return False  # 表格/图元占位符（如 [[TABLE_0]]）不是散文段
    if re.match(r"^([-*+]|\d+[.、)])\s+", first):
        return False
    return True


def _split_blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = []
    cur: list[str] = []
    for ln in lines:
        if not ln.strip():
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(ln)
    if cur:
        blocks.append(cur)
    return blocks


def _collect_sections(content: str) -> list[dict]:
    """切出 H2/H3/H4 节点；body 到下一个任意级别标题为止。"""
    lines = content.splitlines()
    heads: list[tuple[int, int, str]] = []  # (line_idx, level, title)
    in_fence = False
    for i, line in enumerate(lines):
        st = line.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = _HEADING_RE.match(line)
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
    nodes: list[dict] = []
    for k, (idx, level, title) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        body = lines[idx + 1:end]
        next_level = heads[k + 1][1] if k + 1 < len(heads) else 0
        nodes.append({
            "lineno": idx + 1,
            "level": level,
            "title": title,
            "body": body,
            "is_leaf": next_level <= level,
        })
    return nodes


def check_g21(md_path: Path, max_prose: int = G21_MAX_PROSE_PARAS,
              max_chars: int = G21_MAX_SECTION_CHARS) -> GateResult:
    """G21：叶子小节散文段 > 8 或字数 > 1200 且无子标题 → FAIL。"""
    content = Path(md_path).read_text(encoding="utf-8")
    details: list[str] = []
    for node in _collect_sections(content):
        if not node["is_leaf"]:
            continue
        body = node["body"]
        blocks = _split_blocks(body)
        prose = sum(1 for b in blocks if _is_prose_block(b))
        chars = len(re.sub(r"\s+", "", "\n".join(body)))
        bad_p = prose > max_prose
        bad_c = chars > max_chars
        if bad_p or bad_c:
            reasons = []
            if bad_p:
                reasons.append(f"散文段 {prose}>{max_prose}")
            if bad_c:
                reasons.append(f"正文 {chars}>{max_chars} 字")
            details.append(
                f"L{node['lineno']} H{node['level']} {node['title'][:40]!r}: "
                + "、".join(reasons)
            )
    return GateResult(
        name="G21_SECTION_PARAGRAPHS",
        passed=len(details) == 0,
        message=(f"{len(details)} 个叶子小节过长/段过多" if details else
                 f"PASS (≤{max_prose} 段且 ≤{max_chars} 字)"),
        details=details[:20],
    )


# ---------------------------------------------------------------------------
# G22 口语残留 + 行首时间戳
# ---------------------------------------------------------------------------

try:  # 与 refine_stage.ORAL 保持同一份基准词表
    from refine_stage import ORAL as _REFINE_ORAL  # type: ignore
except Exception:  # pragma: no cover - 独立运行兜底
    _REFINE_ORAL = ["其实", "基本上", "就是说", "然后呢", "对吧", "你知道吗",
                    "我跟你讲", "你看啊", "那么", "反正", "的话", "这个这个",
                    "我们来看一下", "大家觉得"]

ORAL_EXTENDED = [
    "能理解吗", "我们来看", "刚才说过", "对不对", "是吧", "你会发现",
    "我举个例子", "说白了", "讲白了", "你们知道", "是不是这样", "怎么办呢",
]
ORAL_RESIDUE = list(dict.fromkeys(list(_REFINE_ORAL) + ORAL_EXTENDED))

TIMESTAMP_LINE_RE = re.compile(
    r"^\s*\*{0,2}\[?\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d{1,3})?\]?\*{0,2}\s"
)


def check_g22(md_path: Path, oral_terms: list[str] | None = None,
              check_timestamps: bool = True) -> GateResult:
    """G22：口语填充词残留 = 0；行首时间戳 = 0。"""
    content = Path(md_path).read_text(encoding="utf-8")
    terms = oral_terms if oral_terms is not None else ORAL_RESIDUE
    oral_hits: list[str] = []
    ts_hits: list[str] = []
    for lineno, line in _iter_unfenced_lines(content):
        st = line.strip()
        if check_timestamps and TIMESTAMP_LINE_RE.match(line):
            ts_hits.append(f"L{lineno} 行首时间戳: {st[:60]}")
        for w in terms:
            if w and w in line:
                oral_hits.append(f"L{lineno} 口语残留 {w!r}: {st[:60]}")
    details = oral_hits[:15] + ts_hits[:10]
    passed = not oral_hits and not ts_hits
    msg = "PASS" if passed else f"{len(oral_hits)} 处口语残留 / {len(ts_hits)} 处行首时间戳"
    return GateResult(name="G22_ORAL_RESIDUE", passed=passed, message=msg, details=details)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def run_all(md_path: Path) -> list[GateResult]:
    return [
        check_g20(md_path),
        check_g20b(md_path),
        check_g21(md_path),
        check_g22(md_path),
        check_g23(md_path),
        check_g24(md_path),
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="G20a/G20b/G21/G22/G23/G24 表达质量门禁")
    ap.add_argument("md", type=Path)
    ap.add_argument("--json", dest="json_out", type=Path, default=None)
    ap.add_argument("--todo", type=Path, default=None)
    ap.add_argument("--lexical-report", type=Path, default=None)
    ap.add_argument("--unit-report", type=Path, default=None)
    ap.add_argument("--corrections", action="append", default=[])
    args = ap.parse_args(argv)
    if not args.md.exists():
        print(f"ERROR: 文件不存在: {args.md}", file=sys.stderr)
        return 2
    results = [
        check_g20(args.md, corrections_paths=args.corrections, todo_path=args.todo),
        check_g20b(args.md, todo_path=args.todo, lexical_report=args.lexical_report),
        check_g21(args.md),
        check_g22(args.md),
        check_g23(args.md, lexical_report=args.lexical_report),
        check_g24(args.md, unit_report=args.unit_report),
    ]
    for r in results:
        mark = "OK " if r.passed else "FAIL"
        print(f"[{mark}] {r.name}: {r.message}")
        for d in r.details[:10]:
            print(f"    - {d}")
    if args.json_out:
        args.json_out.write_text(json.dumps(
            [{"name": r.name, "passed": r.passed, "message": r.message,
              "details": r.details} for r in results],
            ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
