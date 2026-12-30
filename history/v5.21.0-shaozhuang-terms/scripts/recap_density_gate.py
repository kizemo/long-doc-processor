#!/usr/bin/env python3
"""recap_density_gate.py — recap「强调密度（R14）」与「重复度（R15）」判定（v5.10）。

为什么独立成模块：
    这两条门禁只吃 recap HTML，不需要长文溯源；与 check_recap 的 R1–R13 解耦，
    便于单测与在其它工具里复用。

判定口径（全部盘上可复核）：
  * **强调块** = <blockquote class="q">（原文引述）
                + <blockquote class="ins">（洞察）
                + <div class="fig-insight">（图下结论）；
  * **叙述段** = <p>（导语 + module 正文；位于强调块内部的 <p> 先被剥掉）；
  * **R14 密度** = 强调字符 / (强调字符 + 叙述字符)，全篇一个数；
  * **R15 重复** = 同 module 内「强调块两两」「强调块 vs 叙述段」，
                  以及跨 module「强调块两两」的**字符级近重复**
                  （SequenceMatcher ≥ 0.75 或 bigram Jaccard ≥ 0.60）。

标定依据（2026-12-28，三胖 v57 改前 / 改后两份 recap HTML 实测）：
  * R14：改前 = 60.4%（逐 module 58.9%–70.7%）；改后 = 48.0%（48.4%–61.1%）
    ⇒ 阈值 55% 能同时满足「改后 PASS、改前 FAIL」，两侧余量均 ≥5 个百分点。
  * R15：改前最高 seq = 0.98 / jac = 0.90（module6 引述 vs 图下结论近乎逐字重复）；
    改后最高 seq = 0.33 / jac = 0.09 ⇒ 阈值 0.75 / 0.60 两端都留足余量。

口径变更必须改本文件顶部的阈值常量，并重新标定，不得在调用点硬编码。
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from html import unescape

# ---------------------------------------------------------------------------
# 阈值（标定值，见模块 docstring）
# ---------------------------------------------------------------------------
MAX_EMPHASIS_RATIO = 0.55
DUP_SEQ_THRESHOLD = 0.75
DUP_JACCARD_THRESHOLD = 0.60

# 最小样本量：强调+叙述的总字数低于此值时，密度比没有统计意义 ⇒ R14 SKIPPED（不判红）。
# 标定：tests/test_recap_pipeline.py 的回归夹具全文仅 74 字（正文是表格，几乎没有叙述段）、
#       tests/test_check_summary_schema.py 的九段夹具共 250 字（引述密集的微型结构夹具），
#       两者都属小样本噪声；真实 recap 成品在数千字量级，远高于此下限。
MIN_TOTAL_CHARS_FOR_R14 = 400

# ---------------------------------------------------------------------------
# HTML 片段
# ---------------------------------------------------------------------------
QUOTE_RE = re.compile(r'<blockquote class="q">(.*?)</blockquote>', re.S | re.I)
INSIGHT_RE = re.compile(r'<blockquote class="ins">(.*?)</blockquote>', re.S | re.I)
FIG_INSIGHT_RE = re.compile(r'<div class="fig-insight">(.*?)</div>', re.S | re.I)
P_RE = re.compile(r"<p\b[^>]*>(.*?)</p>", re.S | re.I)
MODULE_RE = re.compile(r'<h3 class="module"[^>]*>', re.I)

# 三类强调块的 (名称, 正则) —— 顺序即报告里的展示顺序
EMPHASIS_KINDS = (
    ("引述", QUOTE_RE),
    ("洞察", INSIGHT_RE),
    ("图下结论", FIG_INSIGHT_RE),
)


def strip_tags(s: str) -> str:
    """去标签 + 反转义 + 去空白（中文正文按字符计长度）。"""
    s = re.sub(r"<[^>]+>", " ", s)
    s = unescape(s)
    return re.sub(r"\s+", "", s)


def bigrams(s: str) -> set[str]:
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else set()


def similarity(a: str, b: str) -> tuple[float, float]:
    """返回 (SequenceMatcher 比值, bigram Jaccard)。任一为空 ⇒ (0.0, 0.0)。"""
    if not a or not b:
        return 0.0, 0.0
    seq = SequenceMatcher(None, a, b).ratio()
    ba, bb = bigrams(a), bigrams(b)
    jac = (len(ba & bb) / len(ba | bb)) if ba and bb else 0.0
    return seq, jac


def _emphasis_blocks(html: str) -> list[tuple[str, str]]:
    """抽出全部强调块，返回 [(类型名, 纯文本)]。"""
    out: list[tuple[str, str]] = []
    for kind, rx in EMPHASIS_KINDS:
        for m in rx.findall(html):
            t = strip_tags(m)
            if t:
                out.append((kind, t))
    return out


def _narrative_texts(html: str) -> list[str]:
    """抽出叙述段文本（先剥掉强调块，避免把块内 <p> 算成叙述）。"""
    rest = html
    for _kind, rx in EMPHASIS_KINDS:
        rest = rx.sub("", rest)
    return [t for t in (strip_tags(m) for m in P_RE.findall(rest)) if t]


def split_modules(html: str) -> list[str]:
    """按 h3.module 切段（与 check_recap.split_modules 同口径）。"""
    idxs = [m.start() for m in MODULE_RE.finditer(html)]
    if not idxs:
        return []
    bounds = idxs + [len(html)]
    return [html[bounds[i]:bounds[i + 1]] for i in range(len(idxs))]


def measure_density(html: str) -> dict:
    """量出强调密度。返回 {emph_chars, narr_chars, total_chars, ratio, per_module}。"""
    emph = _emphasis_blocks(html)
    narr = _narrative_texts(html)
    emph_chars = sum(len(t) for _k, t in emph)
    narr_chars = sum(len(t) for t in narr)
    denom = emph_chars + narr_chars
    per_module = []
    for i, mod in enumerate(split_modules(html), 1):
        me = sum(len(t) for _k, t in _emphasis_blocks(mod))
        mn = sum(len(t) for t in _narrative_texts(mod))
        d = me + mn
        per_module.append({
            "index": i,
            "emph_chars": me,
            "narr_chars": mn,
            "ratio": (me / d) if d else 0.0,
        })
    return {
        "emph_blocks": len(emph),
        "emph_chars": emph_chars,
        "narr_chars": narr_chars,
        "total_chars": denom,
        "ratio": (emph_chars / denom) if denom else 0.0,
        "per_module": per_module,
    }


def r14_errors(html: str) -> tuple[list[str], list[str]]:
    """R14：强调密度 —— 强调块不得淹没叙述正文。

    返回 (issues, notes)：issues 非空 ⇒ 判红。
    """
    m = measure_density(html)
    notes = [
        "R14 emphasis density: emphasis={} chars / narrative={} chars = {:.1%} "
        "(limit {:.0%})".format(
            m["emph_chars"], m["narr_chars"], m["ratio"], MAX_EMPHASIS_RATIO
        )
    ]
    if m["total_chars"] == 0:
        notes.append("R14 emphasis density: SKIPPED (no readable body text)")
        return [], notes
    if m["total_chars"] < MIN_TOTAL_CHARS_FOR_R14:
        notes.append(
            "R14 emphasis density: SKIPPED (sample too small: {} chars < {} minimum)".format(
                m["total_chars"], MIN_TOTAL_CHARS_FOR_R14
            )
        )
        return [], notes
    if m["ratio"] > MAX_EMPHASIS_RATIO:
        per = ", ".join(
            "module{}={:.0%}".format(p["index"], p["ratio"]) for p in m["per_module"]
        )
        return (
            [
                "R14: emphasis density {:.1%} exceeds {:.0%} — recap body is dominated "
                "by quote/insight blocks instead of narrative text ({})".format(
                    m["ratio"], MAX_EMPHASIS_RATIO, per
                )
            ],
            notes,
        )
    return [], notes


def _dup_pairs(blocks: list[tuple[str, str]]) -> list[tuple[str, str, float, float]]:
    """两两近重复：返回 [(名1, 名2, seq, jac)]（超过任一阈值才算）。"""
    out = []
    for i in range(len(blocks)):
        for j in range(i + 1, len(blocks)):
            seq, jac = similarity(blocks[i][1], blocks[j][1])
            if seq >= DUP_SEQ_THRESHOLD or jac >= DUP_JACCARD_THRESHOLD:
                out.append((blocks[i][0], blocks[j][0], seq, jac))
    return out


def r15_errors(html: str) -> tuple[list[str], list[str]]:
    """R15：重复度 —— 强调块之间 / 强调块与叙述之间不得出现近重复。

    返回 (issues, notes)：issues 非空 ⇒ 判红。
    """
    issues: list[str] = []
    checked = 0

    # ① 同 module 内：强调块两两
    for i, mod in enumerate(split_modules(html), 1):
        blocks = _emphasis_blocks(mod)
        checked += len(blocks)
        for k1, k2, seq, jac in _dup_pairs(blocks):
            issues.append(
                "R15: module{} 强调块近重复（{} ~ {}，seq={:.2f} jac={:.2f}）".format(
                    i, k1, k2, seq, jac
                )
            )
        # ② 同 module 内：强调块 vs 叙述段
        narr = _narrative_texts(mod)
        for kind, etext in blocks:
            for j, ptext in enumerate(narr, 1):
                seq, jac = similarity(etext, ptext)
                if seq >= DUP_SEQ_THRESHOLD or jac >= DUP_JACCARD_THRESHOLD:
                    issues.append(
                        "R15: module{} {} 与正文第{}段近重复（seq={:.2f} jac={:.2f}）".format(
                            i, kind, j, seq, jac
                        )
                    )

    # ③ 跨 module：强调块两两
    all_blocks = _emphasis_blocks(html)
    for k1, k2, seq, jac in _dup_pairs(all_blocks):
        issues.append(
            "R15: 跨模块强调块近重复（{} ~ {}，seq={:.2f} jac={:.2f}）".format(
                k1, k2, seq, jac
            )
        )

    if not issues:
        notes = [
            "R15 repetition: OK ({} emphasis blocks checked, no near-duplicate)".format(
                checked or len(all_blocks)
            )
        ]
        return [], notes
    return issues, [
        "R15 repetition: {} near-duplicate pair(s) found".format(len(issues))
    ]
