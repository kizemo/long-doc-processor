#!/usr/bin/env python3
"""check_summary_schema.py — 总结 schema 结构门禁（S1–S6）。

用途：对 recap HTML 做「九段总结结构」验收，独立于 `check_recap.py`（R1–R12），
不改变既有规则语义。由 `--summary-schema` 开关门控：未传时一律 SKIPPED 并退出 0，
保证旧流水线零回归。

Usage:
    python check_summary_schema.py <recap.html> --source <cleaned.md>
                                    --input-md <recap.md> [--report <report.md>]
                                    --summary-schema

规则（详见 docs/evidence/summary-schema-template-and-gate-draft-2026-12-26.md §4）：

S1 最低硬门槛 —— 流程类图元（≥3 步）/ 指标卡（账本铭牌 ≥3 铭牌）/
                判定分支（分支卡 ≥2 卡）/ 洞察（blockquote.ins 或 fig-insight）
                四类至少命中 1 类。
S2 完整九段   —— 分类 / 标题 / 总述 / 流程图 / 分节要点 / 指标卡 /
                判定分支 / 洞察 / 收束；缺项可用 `<!-- schema-waiver: 段名 | 理由 -->`
                声明（≤2 条、理由非空），否则 FAIL。
S3 顺序与归属 —— 流程图在指标卡与分支前；分支在洞察/收束前；结构图元归属 module
                且不得全部挤在同一 module；收束位于最后两个顶层块内。
S4 族不重复   —— 结构类别至少 2 个不同 family（类别 ≥2 时）；同族多图 shape 两两不同；
                单一族占比 ≤60%。
S5 逐字溯源联动 —— 调用 check_recap.py 与 check_visual_diversity.py，任一 FAIL 即 FAIL；
                分支卡判定条件须各自落在 data-visual-source 内逐字出现。
S6 报告与退出码 —— 固定三段报告 + notes；全 PASS/WAIVED ⇒ 0，任一 FAIL ⇒ 1，
                未传 --summary-schema ⇒ 0（报告首行 `summary schema: SKIPPED`）。
"""
from __future__ import annotations

import argparse
import html
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
MAX_TYPE_RATIO = 0.6
MAX_LEDE_CHARS = 120
MIN_MODULES = 3
MAX_WAIVERS = 2

FLOW_FAMILIES = ("流程", "步骤卡", "闭环流程")
LEDGER_FAMILY = "账本铭牌"
BRANCH_FAMILY = "分支卡"

WAIVER_RE = re.compile(r"<!--\s*schema-waiver\s*:\s*(.*?)\s*-->", re.S | re.I)
FIG_RE = re.compile(r"<figure\b([^>]*)>(.*?)</figure>", re.S | re.I)
ATTR_RE = re.compile(r'([\w-]+)\s*=\s*"([^"]*)"')
BODY_RE = re.compile(r"<body[^>]*>(.*?)</body>", re.S | re.I)
KICKER_RE = re.compile(r'<div class="kicker">(.*?)</div>', re.S | re.I)
H1_RE = re.compile(r'<h1[^>]*class="[^"]*hero-title[^"]*"[^>]*>(.*?)</h1>', re.S | re.I)
LEDE_RE = re.compile(r'<p class="lede">(.*?)</p>', re.S | re.I)
MODULE_RE = re.compile(r'<h3 class="module"[^>]*>', re.I)
PART_RE = re.compile(r'<h2 class="part"[^>]*>', re.I)
QUOTE_Q_RE = re.compile(r'<blockquote class="q">(.*?)</blockquote>', re.S | re.I)
INS_RE = re.compile(r'<blockquote class="ins">(.*?)</blockquote>', re.S | re.I)
DIM_RE = re.compile(r'<blockquote class="dim">(.*?)</blockquote>', re.S | re.I)
FIG_INSIGHT_RE = re.compile(r'<div class="fig-insight">(.*?)</div>', re.S | re.I)
BLOCKQUOTE_RE = re.compile(r"<blockquote\b([^>]*)>(.*?)</blockquote>", re.S | re.I)

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


# ---------------------------------------------------------------------------
# 文本 / HTML 小工具
# ---------------------------------------------------------------------------

def clean_text(fragment: str) -> str:
    """去标签 + 去 <svg>/<style> 内容 + HTML 反转义 + 折叠空白。"""
    s = re.sub(r"<svg\b.*?</svg>", " ", fragment or "", flags=re.S | re.I)
    s = re.sub(r"<style\b.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def text_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text or ""))


def squash(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def attr_class(opening: str) -> list[str]:
    m = re.search(r'\bclass="([^"]*)"', opening or "", re.I)
    return (m.group(1).split() if m else [])


def family_of(attrs: dict[str, str]) -> str:
    return (attrs.get("data-visual-type", "") or "").split("｜", 1)[0].strip()


def design_of(attrs: dict[str, str]) -> str:
    return (attrs.get("data-visual-design", "") or "").strip()


def parse_figures(text: str) -> list[dict]:
    """按 DOM 顺序解析 figure：位置 / 属性 / inner / 族名 / 归属 module 下标。"""
    figs: list[dict] = []
    for m in FIG_RE.finditer(text):
        attrs = {k.lower(): html.unescape(v) for k, v in ATTR_RE.findall(m.group(1))}
        figs.append({
            "pos": m.start(),
            "end": m.end(),
            "attrs": attrs,
            "inner": m.group(2),
            "family": family_of(attrs),
            "design": design_of(attrs),
        })
    return figs


def figure_measure(f: dict) -> int:
    """从渲染后的图元内部 HTML 提取「主条目数」（步骤 / 铭牌 / 卡片 / 节点）。"""
    fam = f["family"]
    inner = f["inner"]
    if fam == "流程":
        return len(re.findall(r"<rect\b", inner, re.I))
    if fam == "步骤卡":
        n = len(re.findall(r'class="[^"]*fig-steps-num-row', inner, re.I))
        if n:
            return n
        m = re.search(r'<ol class="fig-steps">(.*?)</ol>', inner, re.S | re.I)
        return len(re.findall(r"<li\b", m.group(1) if m else inner, re.I))
    if fam == "闭环流程":
        return len(re.findall(r'class="[^"]*fig-loop-node', inner, re.I))
    if fam == "账本铭牌":
        n = len(re.findall(r'class="[^"]*fig-plaque(?:"|\s)', inner, re.I))
        n += len(re.findall(r'class="[^"]*fig-plaque-clause', inner, re.I))
        n += len(re.findall(r'class="[^"]*fig-num(?:"|\s)', inner, re.I))
        return n
    if fam == "分支卡":
        return len(re.findall(r'class="[^"]*fig-br-card', inner, re.I))
    return 0


def is_flow_fig(f: dict) -> bool:
    return f["family"] in FLOW_FAMILIES and figure_measure(f) >= 3


def is_ledger_fig(f: dict) -> bool:
    return f["family"] == LEDGER_FAMILY and figure_measure(f) >= 3


def is_branch_fig(f: dict) -> bool:
    return f["family"] == BRANCH_FAMILY and figure_measure(f) >= 2


def parse_waivers(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for m in WAIVER_RE.finditer(text):
        body = m.group(1).strip()
        if "|" in body:
            seg, reason = body.split("|", 1)
        else:
            seg, reason = body, ""
        out.append((seg.strip(), reason.strip()))
    return out


def waiver_matches(waivers: list[tuple[str, str]], num: int, name: str) -> tuple[str, str] | None:
    for seg, reason in waivers:
        if seg == name or seg.startswith(f"{num} ") or seg.startswith(f"{num}.") or name in seg:
            return seg, reason
    return None


# ---------------------------------------------------------------------------
# 顶层块解析（用于收束 / 顺序）
# ---------------------------------------------------------------------------

def _find_tag_end(s: str, start: int) -> int:
    quote = ""
    for j in range(start, len(s)):
        ch = s[j]
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == ">":
            return j
    return -1


def iter_top_level(fragment: str) -> list[tuple[int, int, str, str, str]]:
    """把片段拆成顶层元素列表：(start, end, tag, opening, raw)。"""
    out: list[tuple[int, int, str, str, str]] = []
    i = 0
    n = len(fragment)
    while i < n:
        lt = fragment.find("<", i)
        if lt < 0:
            break
        if fragment.startswith("<!--", lt):
            end = fragment.find("-->", lt + 4)
            if end < 0:
                break
            i = end + 3
            continue
        if fragment.startswith("</", lt):
            gt = fragment.find(">", lt + 2)
            if gt < 0:
                break
            i = gt + 1
            continue
        gt = _find_tag_end(fragment, lt)
        if gt < 0:
            break
        opening = fragment[lt:gt + 1]
        m = re.match(r"<\s*([a-zA-Z][a-zA-Z0-9-]*)", opening)
        if not m:
            i = lt + 1
            continue
        tag = m.group(1).lower()
        if opening.rstrip().endswith("/>") or tag in VOID_TAGS:
            out.append((lt, gt + 1, tag, opening, fragment[lt:gt + 1]))
            i = gt + 1
            continue
        open_re = re.compile(r"<\s*%s\b[^>]*>" % re.escape(tag), re.I)
        close_re = re.compile(r"</\s*%s\s*>" % re.escape(tag), re.I)
        depth = 1
        pos = gt + 1
        end = -1
        while pos < n:
            om = open_re.search(fragment, pos)
            cm = close_re.search(fragment, pos)
            if cm is None:
                break
            if om and om.start() < cm.start():
                if not om.group(0).rstrip().endswith("/>"):
                    depth += 1
                pos = om.end()
                continue
            depth -= 1
            pos = cm.end()
            if depth == 0:
                end = pos
                break
        if end < 0:
            i = gt + 1
            continue
        out.append((lt, end, tag, opening, fragment[lt:end]))
        i = end
    return out


def content_blocks(text: str) -> list[dict]:
    """取 body 内顶层内容块（排除主题开关 / hero / 目录）。"""
    bm = BODY_RE.search(text)
    body = bm.group(1) if bm else text
    base = bm.start(1) if bm else 0
    blocks = []
    for s, e, tag, opening, raw in iter_top_level(body):
        classes = attr_class(opening)
        if tag in ("input", "label"):
            continue
        if tag == "div" and "hero" in classes:
            continue
        if tag == "details" and "toc-fold" in classes:
            continue
        if tag == "div" and "toc" in classes:
            continue
        blocks.append({
            "pos": base + s,
            "end": base + e,
            "tag": tag,
            "opening": opening,
            "classes": classes,
            "raw": raw,
        })
    return blocks


def module_sections(text: str) -> list[dict]:
    """按 h3.module 切段，返回 [{pos, title, chunk}]。"""
    heads = list(MODULE_RE.finditer(text))
    if not heads:
        return []
    stops = sorted(
        [m.start() for m in MODULE_RE.finditer(text)]
        + [m.start() for m in PART_RE.finditer(text)]
        + [len(text)]
    )
    mods = []
    for m in heads:
        end = next((s for s in stops if s > m.start()), len(text))
        head_end = text.find(">", m.start())
        head_close = text.find("</h3>", head_end) if head_end >= 0 else -1
        title = clean_text(text[head_end + 1:head_close]) if head_close >= 0 else ""
        mods.append({
            "pos": m.start(),
            "end": end,
            "title": title,
            "chunk": text[m.start():end],
            "body_after_heading": text[head_close + 5:end] if head_close >= 0 else text[m.end():end],
        })
    return mods


# ---------------------------------------------------------------------------
# 单图检查
# ---------------------------------------------------------------------------

def branch_card_conditions(fig: dict) -> list[str]:
    """分支卡每张卡的判定条件文本（title 优先，缺 title 用 desc）。"""
    inner = fig["inner"]
    titles = [clean_text(x) for x in re.findall(r'<div class="fig-br-h">(.*?)</div>', inner, re.S | re.I)]
    descs = [clean_text(x) for x in re.findall(r'<div class="fig-br-d">(.*?)</div>', inner, re.S | re.I)]
    out = []
    for i in range(max(len(titles), len(descs))):
        t = titles[i] if i < len(titles) else ""
        d = descs[i] if i < len(descs) else ""
        out.append(t or d)
    return [c for c in out if c]


def branch_conditions_mapped(fig: dict) -> tuple[bool, list[str]]:
    source = fig["attrs"].get("data-visual-source", "")
    src_norm = squash(source)
    conds = branch_card_conditions(fig)
    bad = [c for c in conds if squash(c) not in src_norm]
    if len(conds) < 2:
        return False, ["分支卡判定条件不足 2 条"]
    if bad:
        return False, ["判定条件未在 data-visual-source 中逐字出现：" + "; ".join(bad[:3])]
    return True, []


# ---------------------------------------------------------------------------
# 外部既有门禁联动
# ---------------------------------------------------------------------------

def run_gate(script: str, args: list[str]) -> tuple[int, list[str]]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(SCRIPTS.parent),
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    fails = [ln.strip() for ln in out.splitlines() if "[FAIL]" in ln]
    if proc.returncode != 0 and not fails:
        fails = [out.strip()[:300] or f"{script} exited {proc.returncode}"]
    return proc.returncode, fails


# ---------------------------------------------------------------------------
# 主评估
# ---------------------------------------------------------------------------

def evaluate(text: str, html_path: Path, source: str, source_path: Path,
             input_md: str, input_md_path: Path) -> tuple[list[str], list[str], bool]:
    """返回 (report_lines, failures, ok)。"""
    figs = parse_figures(text)
    flow_figs = [f for f in figs if is_flow_fig(f)]
    ledger_figs = [f for f in figs if is_ledger_fig(f)]
    branch_figs = [f for f in figs if is_branch_fig(f)]

    ins_texts = [clean_text(x) for x in INS_RE.findall(text)]
    fig_insights = [clean_text(x) for x in FIG_INSIGHT_RE.findall(text)]
    ins_nonempty = any(ins_texts) or any(fig_insights)

    failures: list[str] = []
    notes: list[str] = []

    # ---------------- S1 ----------------
    s1_hits: list[str] = []
    if flow_figs:
        s1_hits.append(f"流程图({len(flow_figs)})")
    if ledger_figs:
        s1_hits.append(f"指标卡({len(ledger_figs)})")
    if branch_figs:
        s1_hits.append(f"判定分支({len(branch_figs)})")
    if ins_nonempty:
        s1_hits.append("洞察")
    s1_ok = bool(s1_hits)
    s1_lines = ["## S1 最低硬门槛", ""]
    if s1_ok:
        s1_lines.append("- [PASS] 命中结构类别：" + "、".join(s1_hits))
    else:
        msg = "S1: 九段结构无任何结构图元/洞察（流程/指标卡/判定分支/洞察 4 类全缺）"
        failures.append(msg)
        s1_lines.append(f"- [FAIL] {msg}")

    # ---------------- S2 ----------------
    # waiver 注释既可写在 recap HTML 原文里，也可写在流水线输入骨架 md 里
    # （markdown_to_html 可能把注释转义成段落，故两处都读并按 (段名, 理由) 去重）
    waivers: list[tuple[str, str]] = []
    for _w in parse_waivers(text) + parse_waivers(input_md):
        if _w not in waivers:
            waivers.append(_w)
    waiver_issue = False
    if len(waivers) > MAX_WAIVERS:
        msg = f"S2: waiver 超过上限 {len(waivers)} > {MAX_WAIVERS}"
        failures.append(msg)
        waiver_issue = True
    empty_waivers = [seg for seg, reason in waivers if not reason]
    if empty_waivers:
        msg = "S2: waiver 理由为空（" + ", ".join(empty_waivers[:3]) + "）"
        failures.append(msg)
        waiver_issue = True

    def seg_result(num: int, name: str, state: str, detail: str = "",
                   note: str = "") -> tuple[str, str]:
        """state: PASS / MISSING / INVALID。缺项可被 waiver 豁免。"""
        if state == "PASS":
            res = "PASS"
            reason = detail
        elif state == "MISSING":
            w = waiver_matches(waivers, num, name)
            if w is not None and w[1]:
                res = "WAIVED"
                reason = f"waiver：{w[1]}"
            else:
                res = "FAIL"
                reason = detail or "缺项且无有效 waiver"
                failures.append(f"S2 第{num}段「{name}」: {reason}")
        else:
            res = "FAIL"
            reason = detail or "不符合约束"
            failures.append(f"S2 第{num}段「{name}」: {reason}")
        if note:
            notes.append(f"S2 第{num}段「{name}」: {note}")
        return res, reason

    segs: list[tuple[int, str, str, str]] = []

    # 1 分类
    h1m = H1_RE.search(text)
    km = KICKER_RE.search(text)
    if km:
        ktext = clean_text(km.group(1))
        if not ktext:
            segs.append((1, "分类", *seg_result(1, "分类", "INVALID", "kicker 为空")))
        elif text_len(ktext) > 12:
            segs.append((1, "分类", *seg_result(1, "分类", "INVALID",
                                                   f"kicker 超长（{text_len(ktext)} > 12）")))
        else:
            segs.append((1, "分类", *seg_result(1, "分类", "PASS", f"kicker「{ktext}」")))
    else:
        bms = list(BLOCKQUOTE_RE.finditer(text))
        plain = None
        for bm in bms:
            if h1m and bm.start() > h1m.start():
                break
            cls = attr_class(bm.group(1))
            if cls:
                continue
            txt = clean_text(bm.group(2))
            if txt:
                plain = txt
                break
        if plain and text_len(plain) <= 12:
            segs.append((1, "分类", *seg_result(1, "分类", "PASS", f"首块引用「{plain}」")))
        elif plain:
            segs.append((1, "分类", *seg_result(1, "分类", "INVALID",
                                                   f"分类超长（{text_len(plain)} > 12）")))
        else:
            segs.append((1, "分类", *seg_result(1, "分类", "MISSING", "缺少 kicker / 首块引用")))

    # 2 标题
    h1s = H1_RE.findall(text)
    if len(h1s) == 1 and clean_text(h1s[0]):
        segs.append((2, "标题", *seg_result(2, "标题", "PASS", "唯一 h1.hero-title 非空")))
    elif not h1s:
        segs.append((2, "标题", *seg_result(2, "标题", "MISSING", "缺少 h1.hero-title")))
    elif len(h1s) > 1:
        segs.append((2, "标题", *seg_result(2, "标题", "INVALID",
                                               f"h1.hero-title 数量={len(h1s)}（需=1）")))
    else:
        segs.append((2, "标题", *seg_result(2, "标题", "INVALID", "h1.hero-title 为空")))

    # 3 总述
    lede_m = LEDE_RE.search(text)
    lede_pos = lede_m.start() if lede_m else -1
    h1pos = h1m.start() if h1m else -1
    if not lede_m:
        segs.append((3, "总述", *seg_result(3, "总述", "MISSING", "缺少 p.lede")))
    elif h1pos >= 0 and lede_pos < h1pos:
        segs.append((3, "总述", *seg_result(3, "总述", "INVALID", "p.lede 不在 H1 之后")))
    else:
        lede_text = clean_text(lede_m.group(1))
        if not lede_text:
            segs.append((3, "总述", *seg_result(3, "总述", "INVALID", "p.lede 为空")))
        else:
            n = text_len(lede_text)
            note = f"总述 {n} 字 > {MAX_LEDE_CHARS}（NOTE，不 FAIL）" if n > MAX_LEDE_CHARS else ""
            segs.append((3, "总述", *seg_result(3, "总述", "PASS", f"lede {n} 字", note=note)))

    # 4 流程图
    if flow_figs:
        detail = f"流程类图元 {len(flow_figs)} 个（步骤数≥3）"
        segs.append((4, "流程图", *seg_result(4, "流程图", "PASS", detail)))
    else:
        segs.append((4, "流程图", *seg_result(4, "流程图", "MISSING",
                                               "缺少流程类图元（流程/步骤卡/闭环流程且步骤数≥3）")))

    # 5 分节要点
    mods = module_sections(text)
    if len(mods) < MIN_MODULES:
        segs.append((5, "分节要点", *seg_result(
            5, "分节要点", "MISSING", f"h3.module 数量={len(mods)}（需≥{MIN_MODULES}）")))
    else:
        problems = []
        for i, mod in enumerate(mods, 1):
            body = mod["body_after_heading"]
            if not clean_text(body):
                problems.append(f"module#{i} 正文为空")
                continue
            qm = QUOTE_Q_RE.search(body)
            if not qm or not clean_text(qm.group(1)):
                problems.append(f"module#{i} 缺 blockquote.q")
            rest = re.sub(r"<figure\b.*?</figure>", " ", body, flags=re.S | re.I)
            rest = re.sub(r"<blockquote\b.*?</blockquote>", " ", rest, flags=re.S | re.I)
            if not clean_text(rest):
                problems.append(f"module#{i} 缺要点（列表/段落）")
        if problems:
            segs.append((5, "分节要点", *seg_result(5, "分节要点", "INVALID", "; ".join(problems[:4]))))
        else:
            segs.append((5, "分节要点", *seg_result(5, "分节要点", "PASS",
                                                   f"{len(mods)} 个 module 均有要点与引述")))

    # 6 指标卡
    if ledger_figs:
        segs.append((6, "指标卡", *seg_result(6, "指标卡", "PASS",
                                             f"账本铭牌图元 {len(ledger_figs)} 个（铭牌≥3）")))
    else:
        segs.append((6, "指标卡", *seg_result(6, "指标卡", "MISSING",
                                             "缺少账本铭牌图元（铭牌≥3）")))

    # 7 判定分支
    if branch_figs:
        segs.append((7, "判定分支", *seg_result(7, "判定分支", "PASS",
                                               f"分支卡图元 {len(branch_figs)} 个（卡片≥2）")))
    else:
        segs.append((7, "判定分支", *seg_result(7, "判定分支", "MISSING",
                                               "缺少分支卡图元（卡片≥2）")))

    # 8 洞察
    if ins_nonempty:
        n_ins = sum(1 for t in ins_texts if t)
        segs.append((8, "洞察", *seg_result(8, "洞察", "PASS",
                                           f"blockquote.ins={n_ins}，fig-insight={len(fig_insights)}")))
    else:
        segs.append((8, "洞察", *seg_result(8, "洞察", "MISSING", "缺少非空 blockquote.ins / fig-insight")))
    # R7 冗余自查：每 module ≤1 blockquote.ins
    for i, mod in enumerate(mods, 1):
        if len(INS_RE.findall(mod["chunk"])) > 1:
            msg = f"S2 第8段「洞察」: module#{i} blockquote.ins > 1（R7）"
            failures.append(msg)
            notes.append(msg)

    # 9 收束
    blocks = content_blocks(text)
    closing_pos = None
    closing_kind = ""
    for b in blocks[-2:] if len(blocks) >= 2 else blocks:
        if b["tag"] == "blockquote" and ({"ins", "dim"} & set(b["classes"])):
            if clean_text(b["raw"]):
                closing_pos = b["pos"]
                closing_kind = "blockquote." + ("ins" if "ins" in b["classes"] else "dim")
        elif b["tag"] == "p" and clean_text(b["raw"]):
            closing_pos = b["pos"]
            closing_kind = "p"
    if closing_pos is not None:
        segs.append((9, "收束", *seg_result(9, "收束", "PASS", f"最后两个顶层块含 {closing_kind}")))
    else:
        segs.append((9, "收束", *seg_result(9, "收束", "MISSING",
                                           "最后两个顶层块无 blockquote.ins / blockquote.dim / 非空段落")))

    s2_lines = ["## S2 九段判定", ""]
    for num, name, res, reason in sorted(segs):
        s2_lines.append(f"- [{res}] {num} {name}" + (f"：{reason}" if reason else ""))

    # ---------------- S3 ----------------
    s3_issues: list[str] = []
    struct = (
        [("流程图", f) for f in flow_figs]
        + [("指标卡", f) for f in ledger_figs]
        + [("判定分支", f) for f in branch_figs]
    )
    # 3.1 流程图在指标卡 / 判定分支之前
    later = ledger_figs + branch_figs
    if flow_figs and later:
        if max(f["pos"] for f in flow_figs) >= min(f["pos"] for f in later):
            s3_issues.append("流程图图元未出现在指标卡/判定分支之前")
    # 3.2 判定分支在洞察 / 收束之前
    ins_block_positions = [b["pos"] for b in blocks
                           if b["tag"] == "blockquote" and "ins" in b["classes"]]
    if branch_figs:
        if closing_pos is not None and max(f["pos"] for f in branch_figs) >= closing_pos:
            s3_issues.append("判定分支图元未出现在收束块之前")
        if ins_block_positions and max(f["pos"] for f in branch_figs) >= max(ins_block_positions):
            s3_issues.append("判定分支图元未出现在洞察块之前")
    # 3.3 归属 module
    mod_positions = [(i, m["pos"]) for i, m in enumerate(mods)]
    owners: dict[int, list[str]] = {}
    unowned = []
    for kind, f in struct:
        owner = None
        for i, mp in mod_positions:
            if mp < f["pos"]:
                owner = i
        if owner is None:
            unowned.append(kind)
        else:
            owners.setdefault(owner, []).append(kind)
    if unowned:
        s3_issues.append("结构图元未归属任何 module：" + "、".join(unowned))
    if len(struct) >= 2 and len(owners) == 1:
        s3_issues.append(f"结构图元共 {len(struct)} 个全部挂在同一个 module 上")
    # 3.4 收束位于最后两个顶层块
    if closing_pos is None:
        s3_issues.append("收束块缺失或不在最后两个顶层块内")
    else:
        tail_starts = {b["pos"] for b in blocks[-2:]}
        if closing_pos not in tail_starts:
            s3_issues.append("收束块不在最后两个顶层块内")
    s3_ok = not s3_issues
    failures.extend(f"S3: {x}" for x in s3_issues)

    # ---------------- S4 ----------------
    s4_issues: list[str] = []
    present_cats = [c for c, lst in (("流程图", flow_figs), ("指标卡", ledger_figs),
                                     ("判定分支", branch_figs)) if lst]
    struct_families = set()
    if flow_figs:
        struct_families.update(f["family"] for f in flow_figs)
    if ledger_figs:
        struct_families.add(LEDGER_FAMILY)
    if branch_figs:
        struct_families.add(BRANCH_FAMILY)
    if len(present_cats) >= 2 and len(struct_families) < 2:
        s4_issues.append("结构类别族名不足 2 个：" + ", ".join(sorted(struct_families)))
    # 同族多图 shape 两两不同（design = 形态说明）
    by_family: dict[str, list[str]] = {}
    for f in figs:
        by_family.setdefault(f["family"], []).append(f["design"])
    for fam, designs in by_family.items():
        if len(designs) > 1 and len(set(designs)) != len(designs):
            s4_issues.append(f"同族「{fam}」出现相同 shape（{len(designs)} 张）：{designs}")
    # 单一族占比 ≤60%
    fam_counts = Counter(f["family"] for f in figs if f["family"])
    total_figs = sum(fam_counts.values())
    if total_figs:
        over = [(k, v) for k, v in fam_counts.items() if v / total_figs > MAX_TYPE_RATIO]
        if over:
            detail = ", ".join(f"{k}={v}/{total_figs}" for k, v in over)
            s4_issues.append(f"单一图元族占比超过 {int(MAX_TYPE_RATIO * 100)}%：{detail}")
    s4_ok = not s4_issues
    failures.extend(f"S4: {x}" for x in s4_issues)

    # ---------------- S5 ----------------
    s5_issues: list[str] = []
    s5_details: list[str] = []
    # 5.1 既有门禁联动
    recap_args = [str(html_path)]
    if source_path:
        recap_args += ["--source", str(source_path)]
    if input_md_path:
        recap_args += ["--input-md", str(input_md_path)]
    rc1, fails1 = run_gate("check_recap.py", recap_args)
    if rc1 != 0:
        detail = "; ".join(fails1[:4]) or f"exit {rc1}"
        s5_issues.append(f"check_recap.py FAIL（R1–R12 联动）：{detail}")
    else:
        s5_details.append("check_recap.py PASS")
    vis_args = [str(html_path), "--recap"]
    if source_path:
        vis_args += ["--source", str(source_path)]
    rc2, fails2 = run_gate("check_visual_diversity.py", vis_args)
    if rc2 != 0:
        detail = "; ".join(fails2[:4]) or f"exit {rc2}"
        s5_issues.append(f"check_visual_diversity.py FAIL（V1–V18 联动）：{detail}")
    else:
        s5_details.append("check_visual_diversity.py PASS")
    if not source_path:
        s5_details.append("逐字溯源基准缺失（无 --source），R3/V2/V7–V11 由既有门禁跳过")
    # 5.3 分支卡判定条件 → data-visual-source 逐字映射
    for f in branch_figs:
        ok, reasons = branch_conditions_mapped(f)
        if not ok:
            s5_issues.extend(f"分支卡({f['attrs'].get('data-visual-id', '?')}): {r}" for r in reasons)
    # 5.2 标签/数字逐字（当既有门禁未运行时兜底；运行了也不重复报）
    if rc1 != 0 or rc2 != 0:
        pass
    s5_ok = not s5_issues
    failures.extend(f"S5: {x}" for x in s5_issues)

    # ---------------- 报告 ----------------
    s35_lines = [
        "## S3–S5 顺序/多样性/联动", "",
        f"- [{'OK' if s3_ok else 'FAIL'}] S3 顺序与归属"
        + (": " + "；".join(s3_issues) if s3_issues else ": OK"),
        f"- [{'OK' if s4_ok else 'FAIL'}] S4 图元族不重复"
        + (": " + "；".join(s4_issues) if s4_issues else ": OK"),
        f"- [{'OK' if s5_ok else 'FAIL'}] S5 逐字溯源联动"
        + (": " + "；".join(s5_issues) if s5_issues else ": OK"),
    ]
    for d in s5_details:
        s35_lines.append(f"- S5 明细：{d}")

    note_lines = ["## notes", ""]
    if waivers:
        note_lines.append("- waivers: " + "；".join(
            f"{seg} → {reason or '(空理由)'}" for seg, reason in waivers))
    else:
        note_lines.append("- waivers: 无")
    if waiver_issue:
        note_lines.append("- waiver 存在违规项（见 FAIL）")
    for n in notes:
        note_lines.append(f"- {n}")
    if not notes:
        note_lines.append("- 无")

    report = [
        "summary schema: ENABLED",
        "# check_summary_schema 报告",
        "",
        f"- 输入：`{html_path}`",
        f"- 溯源基准：`{source_path}`" if source_path else "- 溯源基准：（未提供）",
        f"- 流水线输入骨架：`{input_md_path}`" if input_md_path else "- 流水线输入骨架：（未提供）",
        "",
        *s1_lines,
        "",
        *s2_lines,
        "",
        *s35_lines,
        "",
        *note_lines,
        "",
        "## 结论",
        "",
    ]
    if failures:
        report += [f"- FAIL {x}" for x in failures]
    else:
        report.append("- PASS 全部通过（允许 WAIVED 项，见 S2）")
    return report, failures, not failures


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("input")
    ap.add_argument("--source", default="")
    ap.add_argument("--input-md", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--summary-schema", action="store_true")
    args = ap.parse_args(argv[1:])

    src = Path(args.input)
    if not src.exists():
        print(f"[FAIL] file not found: {src}")
        return 2
    text = src.read_text(encoding="utf-8", errors="replace")

    if not args.summary_schema:
        skipped = ["summary schema: SKIPPED"]
        if args.report:
            Path(args.report).write_text("\n".join(skipped) + "\n", encoding="utf-8", newline="\n")
        print(skipped[0])
        print("[OK] summary schema skipped (pass --summary-schema to enable)")
        return 0

    source_path = Path(args.source) if args.source else None
    if source_path is not None and not source_path.exists():
        print(f"[FAIL] source not found: {source_path}")
        return 2
    input_md_path = Path(args.input_md) if args.input_md else None
    if input_md_path is not None and not input_md_path.exists():
        print(f"[FAIL] input-md not found: {input_md_path}")
        return 2
    source = source_path.read_text(encoding="utf-8", errors="replace") if source_path else ""
    input_md = input_md_path.read_text(encoding="utf-8", errors="replace") if input_md_path else ""

    report, failures, ok = evaluate(text, src, source, source_path, input_md, input_md_path)
    if args.report:
        Path(args.report).write_text("\n".join(report) + "\n", encoding="utf-8", newline="\n")
    for line in report:
        print(line)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
