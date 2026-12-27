#!/usr/bin/env python3
"""fig_note_policy.py — 图注 / 结论段「去过程化」单一策略（v5.7）。

同一份规则同时供给：
  * render_figures.validate_spec（生成侧校验，坏文案直接拒收）；
  * check_visual_diversity V19（成品门禁）；
  * figspec_long / figspec_recap（spec 生成器的提示词与规范化）。

用户要求（2026-12-27）：图注与结论段是给读者看的笔记内容，不得出现任何
「笔记处理过程 / 溯源口吻」的话术。例如：
  - 「口径：数据时间范围为10月1日至10月31日；增长比例及降幅为正文披露的约数或确切值。」
  - 「口径：本图无数值换算，文字均取自原文逐字片段。」
  - 「把原文原句拆成可视化结构，便于与上下文对照理解。」
允许的图注只有读者确实需要的阅读信息（单位 / 时间窗），平实书写，例如：
  「单位：元」「时间：2025 年 8 月至 2026 年 1 月」；没有可写的就留空（"" ⇒ 隐藏图注）。
"""
from __future__ import annotations

import re

# 字面禁用串（命中任一即判过程话术）
BAD_NOTE_PATTERNS = (
    "口径",
    "正文",
    "原文",
    "文中",
    "本图",
    "本表",
    "披露",
    "所列",
    "逐字",
    "取自",
    "示例",
    "约数",
    "确切值",
    "假设值",
    "样本值",
    "对照正文",
    "上下文对照",
    "处理过程",
    "笔记处理",
)

# 正则型禁用（覆盖带插入语的同义话术）
BAD_NOTE_REGEXES = (
    re.compile(r"便于[^。；;]{0,24}理解"),
)

# 以这些前缀开头同样视为说明性/过程性图注
BAD_PREFIXES = ("口径", "注：", "注:", "说明：", "说明:")

FIG_NOTE_PROMPT_RULES = """图注（caption）与洞察（insight）写法（硬规则，违反会被拒收）：
- caption 只在读者确实需要时写，只允许「单位：…」「时间：…」这类阅读必需信息
  （例：单位：元；时间：2025 年 8 月至 2026 年 1 月）；
- caption / insight 中严禁出现「口径」二字，也严禁出现：正文、原文、文中、本图、本表、
  披露、所列、逐字、取自、示例、约数、确切值、假设值、样本值、对照正文、上下文对照、处理过程、笔记处理；
- 不要写「便于……理解」「把原文原句拆成……」这类处理过程自述；
- 没有可写的信息就把 caption 输出为空字符串 ""（不显示图注），禁止用「本图无数值」之类的话凑数；
- insight 只写 1–2 句业务/知识结论，≤120 字。"""


def note_problems(text: str) -> list[str]:
    """返回命中的过程话术标记列表（空列表 = 合格）。"""
    t = str(text or "").strip()
    if not t:
        return []
    probs: list[str] = []
    for pat in BAD_NOTE_PATTERNS:
        if pat in t and pat not in probs:
            probs.append(pat)
    for rx in BAD_NOTE_REGEXES:
        m = rx.search(t)
        if m:
            hit = m.group(0)[:20]
            if hit and hit not in probs:
                probs.append(hit)
    for pre in BAD_PREFIXES:
        if t.startswith(pre):
            tag = pre + "…开头"
            if tag not in probs:
                probs.append(tag)
    return probs


def is_meta_note(text: str) -> bool:
    """True = 含笔记处理过程 / 溯源口吻（不合格）。"""
    return bool(note_problems(text))


def sanitize_caption(raw: str) -> str:
    """生成器规范化：命中过程话术的 caption 一律置空（不自动加任何前缀）。"""
    t = str(raw or "").strip()
    return "" if note_problems(t) else t


def sanitize_insight(raw: str, fallback: str = "") -> str:
    """生成器规范化：坏 insight 丢弃，回落到合格的 fallback（通常是 relation）。"""
    t = str(raw or "").strip()
    if t and not note_problems(t):
        return t
    fb = str(fallback or "").strip()
    return fb if fb and not note_problems(fb) else ""
