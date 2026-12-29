#!/usr/bin/env python3
"""recap_style_policy.py — recap 摘要 / 洞察「去套话」单一策略（v5.10）。

背景（2026-12-28 · handoff §AT 第一步遗留「方案第二步」）：
    recap 的正文摘要与洞察由 LLM 生成，模型最容易在**语义正确但信息量为零**的
    模板句上打转，于是同一段话被说三遍（正文 / 图下结论 / 引述 / 洞察），
    正文被强调块淹没（改前 820/1465 字符 = 56%）。

    本模块给出**可机器判定**的「套话」口径，供三处共用：
      * figspec_recap.MOD_PROMPT：提示词直接写出禁用清单（生成侧预防）；
      * figspec_recap.parse_mod_summary / figspec_long.validate_item：
        生成侧自校验命中即拒收重试（而不是把套话写进成品）；
      * figspec_long 的确定性兜底：兜底文案本身不得是套话。

判定口径分两层：
  * 字面串 CLICHE_PATTERNS —— 直接命中；
  * 正则 CLICHE_REGEXES —— 命中带插入语的同义模板（例：「抓住…的要点，是…的关键一步」）。

命中即判「套话」；调用方据此重试、换模板或走**内容型**兜底（从原文抽具体句），
**不得**用另一句套话替换。
"""
from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# 字面禁用串
# ---------------------------------------------------------------------------
CLICHE_PATTERNS = (
    "这组要点",
    "共同构成",
    "便于理解",
    "有助于理解",
    "有助于读者",
    "放在一起能看清",
    "梳理了原文",
    "具体可对照",
    "对照下方引述",
    "本节围绕",
    "落到执行",
    "关键一步",
    "要点速览",
    "速览",
    "综上",
    "总体来看",
    "由此可见",
    "不难看出",
    "众所周知",
    "众所周知的是",
    "不言而喻",
    "核心在于理解",
    "需要注意的是",
    "值得注意的是",
    "由此可见，",
    "为下文",
    "接下来我们",
    "让我们一起",
    "深入浅出",
    "干货满满",
)

# ---------------------------------------------------------------------------
# 正则禁用（带插入语的同义模板）
# ---------------------------------------------------------------------------
CLICHE_REGEXES = (
    re.compile(r"抓住[^，。；]{0,24}的要点"),
    re.compile(r"是[^，。；]{0,16}的关键(一步|所在)?"),
    re.compile(r"这(组|些)(要点|内容|信息|数据)共同"),
    re.compile(r"(便于|有助于)(读者)?(对照|理解|掌握)"),
    re.compile(r"(梳理|概括)了(原文|正文|这一节|本节)"),
    re.compile(r"具体(可|请)?对照"),
    re.compile(r"(是|作为)([^，。；]{0,12})?落到(执行|实操)"),
    re.compile(r"把(原文|正文)[^，。；]{0,12}(拆|转)[^，。；]{0,12}成"),
    re.compile(r"从而(提升|提高|增强)(读者)?(理解|效率)"),
    re.compile(r"帮助读者(更好地)?(理解|掌握)"),
    re.compile(r"本质上(是|就是)"),
)


def cliche_hits(text: str) -> list[str]:
    """返回文本中命中的套话标记（空列表 = 不是套话）。"""
    if not text:
        return []
    hits: list[str] = []
    for p in CLICHE_PATTERNS:
        if p in text:
            hits.append(p)
    for rx in CLICHE_REGEXES:
        m = rx.search(text)
        if m:
            hits.append(m.group(0))
    return hits


def is_cliche(text: str) -> bool:
    """文本是否为套话。"""
    return bool(cliche_hits(text))


def sanitize_cliche(text: str, fallback: str = "") -> str:
    """去掉套话片段；整体命中套话时返回 fallback（fallback 也必须是内容型文案）。"""
    if not text:
        return fallback
    if not is_cliche(text):
        return text
    out = text
    for rx in CLICHE_REGEXES:
        out = rx.sub("", out)
    for p in CLICHE_PATTERNS:
        out = out.replace(p, "")
    out = re.sub(r"[，。；、]{2,}", "，", out).strip("，。；、 ")
    return out if len(out) >= 8 else fallback


def cliche_prompt_hint() -> str:
    """给 LLM 提示词用的一行「禁用清单」。"""
    return "、".join(
        ["这组要点", "共同构成", "便于理解", "梳理了原文", "具体可对照",
         "抓住…的要点", "是…的关键一步", "落到执行", "速览", "综上",
         "总体来看", "由此可见", "有助于读者", "把原文…拆成"]
    )

