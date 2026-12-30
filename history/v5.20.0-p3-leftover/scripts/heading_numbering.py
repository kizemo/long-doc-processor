#!/usr/bin/env python3
"""heading_numbering.py — v4.32：标题编号的**公共工具**（剥离 / 解析 / 校验）。

背景（2026-12-17 低价引流实战暴露的两类真实缺陷）：

1. **回溯型过度剥离** —— 单条贪婪正则 ``\\d+(?:\\.\\d+)*\\s*[.．、:：]\\s*``
   在 "2.1 AI 页面操作点击" 上回溯成 "2" + "." ⇒ 残留 "1 AI 页面操作点击"。
   根因：``(?:\\.\\d+)*`` 是**可选**的，而后面的分隔符是**必需**的 ⇒ 引擎回溯可选组去满足必需分隔符。
2. **无空白贪婪剥离** —— ``^\\d+(?:\\s*[.．]\\s*\\d+)*\\s*[.．、,，:：·]?\\s*``
   在 "3.5G 时代" 上剥掉 "3.5" ⇒ 残留 "G 时代"。
   根因：多级号后面没有强制要求空白/结尾。

⇒ 本模块用**两条互斥规则**（先匹配先剥、互不吞并）替代单条贪婪正则：

======== ================================================ ======================
规则     形态                                              例子
======== ================================================ ======================
R1      多级号 + 空白或结尾                              ``2.1 AI`` → ``AI``
R2      整数 + 分隔符 + **非数字**                        ``2. AI`` → ``AI``
======== ================================================ ======================

R1 要求多级号后必须是空白或结尾 ⇒ "3.5G" 不会被剥；
R2 要求分隔符后必须是非数字（或结尾）⇒ "2.1" 不会被当成 "2." 剥掉。

对外 API：
    ``strip_heading_number(title)``            → 剥掉旧编号后的干净标题
    ``parse_heading_number(title)``            → ``(编号元组 | None, 干净标题)``
    ``iter_headings(text)``                    → ``(level, title, lineno)`` 迭代器
    ``check_numbering(text)``                  → 问题清单（空 = 通过）
"""
from __future__ import annotations

import re
from typing import Iterator

# R1：多级号（至少两段）+ 空白/结尾。刻意不吞分隔符后面的空白之外的任何字符。
_R1_RE = re.compile(r'^\d+(?:\.\d+)+(?=\s|$)')

# R2：整数 + 分隔符 + 非数字（或结尾）。
_R2_RE = re.compile(r'^\d+\s*[.．、:：](?=\D|$)')

# 章号 / 层级前缀（罗马数字、L1、Level 1、第一章）——与数字编号互斥，单独处理。
_CHAPTER_RE = re.compile(r'^第[一二三四五六七八九十百千零〇\d]+章\s*')
_CN_ORDINAL_RE = re.compile(r'^[一二三四五六七八九十百千]+[.、]\s*')
_LEVEL_RE = re.compile(r'^[Ll][eE]vel\s*\d+\s*')
_L_RE = re.compile(r'^L\d+\s*')

# 标题行：H1~H5（不匹配 H6+）
_HEADING_RE = re.compile(r'^(#{1,5})\s+(.*?)\s*$')

# 双编号残留：编号 + 空白 + 又一个**小序号** token（如 "2.1 1 页面点击"）。
# 第二个序号限 1~2 位，避免把 "2024 年" 这类年份误判成残留编号。
_DOUBLE_NUM_RE = re.compile(
    r'^\d+(?:\.\d+)*\s*[.．、:：]?\s+\d{1,2}(?:\.\d+)*(?=\s*[.．、:：]?\s+\D)'
)

# 纯数字编号元组解析（兜底形态：裸编号 + 空白/结尾）
# 首段限 1~3 位 ⇒ "2024 年度总结" 不被当成编号（年份由 check_numbering 单独豁免）。
_NUM_PREFIX_RE = re.compile(r'^(\d{1,3}(?:\.\d+)*)(?=\s|$)')


def parse_heading_number(title: str) -> tuple[tuple[int, ...] | None, str]:
    """解析标题开头的编号。

    返回 ``(编号元组 | None, 剥掉编号后的标题)``。
    "2.1 AI 页面操作点击" → ``((2, 1), "AI 页面操作点击")``
    "2. AI 页面操作点击"   → ``((2,), "AI 页面操作点击")``
    "AI 页面操作点击"      → ``(None, "AI 页面操作点击")``
    "3.5G 时代"            → ``(None, "3.5G 时代")``（非编号前缀，原样保留）
    """
    t = str(title).strip()
    if not t:
        return None, ''

    # R1：多级号（"2.1 " / "2.1.3 "）
    m = _R1_RE.match(t)
    if m:
        num = tuple(int(x) for x in m.group(0).split('.'))
        rest = t[m.end():].strip()
        return num, rest

    # R2：整数 + 分隔符（"2. " / "2、" / "2："）
    m = _R2_RE.match(t)
    if m:
        num = (int(re.match(r'^\d+', m.group(0)).group(0)),)
        rest = t[m.end():].strip()
        return num, rest

    # 其它形态：只做「元组解析」（供校验用）——数字后必须是空白/结尾，
    # 否则 "3.5G 时代" 这类含数字的普通标题会被误判成编号。
    m = _NUM_PREFIX_RE.match(t)
    if m:
        parts = m.group(1).split('.')
        num = tuple(int(x) for x in parts)
        rest = t[m.end():].strip()
        return num, rest
    return None, t


def strip_heading_number(title: str) -> str:
    """剥掉标题开头的旧编号（章号 / 多级号 / 单级号 / 中文序号 / 层级前缀）。"""
    t = str(title).strip()
    if not t:
        return ''

    # 反复剥，最多 4 轮（"1. 第一章 xxx" 这类叠加）
    for _ in range(4):
        before = t
        t = _CHAPTER_RE.sub('', t).strip()
        t = _LEVEL_RE.sub('', t).strip()
        t = _L_RE.sub('', t).strip()
        m = _CN_ORDINAL_RE.match(t)
        if m:
            t = t[m.end():].strip()
        num, rest = parse_heading_number(t)
        if num is not None:
            t = rest.strip()
        t = t.lstrip(' :：,，、·-—')
        if t == before:
            break
    return re.sub(r'\s+', ' ', t).strip()


def iter_headings(text: str) -> Iterator[tuple[int, str, int]]:
    """遍历文本里的 H1~H5 标题，产出 ``(level, title, lineno)``。"""
    in_fenced = False
    for lineno, line in enumerate(str(text).splitlines(), start=1):
        if line.lstrip().startswith('```'):
            in_fenced = not in_fenced
            continue
        if in_fenced:
            continue
        m = _HEADING_RE.match(line)
        if m:
            yield len(m.group(1)), m.group(2), lineno


def _expected_depth(level: int) -> int:
    """标题层级对应的编号段数：H2→1, H3→2, H4→3, H5→4。"""
    return max(1, level - 1)


def check_numbering(text: str) -> list[str]:
    """检查全文标题的编号形态，返回问题清单（空列表 = 通过）。

    检出三类问题：

    1. ``双编号残留`` —— "2.1 1 页面点击自动化的适用范围"（回溯型剥离缺陷的产物）；
    2. ``编号层级不符`` —— H3 写成 "2 标题" / H4 写成 "1.1 标题"；
    3. ``编号序列异常`` —— H2 不连续递增 / H3、H4 未在父级内从 1 重新起算。
    """
    issues: list[str] = []
    headings = [(lv, ti, ln) for lv, ti, ln in iter_headings(text) if lv >= 2]
    if not headings:
        return issues

    # 该层级是否在用编号（无编号体例的文档不应被判红）
    numbered_level: dict[int, bool] = {}
    for lv, ti, _ln in headings:
        n, _ = parse_heading_number(ti)
        numbered_level.setdefault(lv, False)
        if n is not None and len(n) == _expected_depth(lv):
            numbered_level[lv] = True

    h2_seq: list[int] = []
    h3_expect: tuple[int, int] | None = None
    h3_seq: list[int] = []
    h4_expect: tuple[int, int, int] | None = None
    h4_seq: list[int] = []

    for level, title, lineno in headings:
        # --- 1. 双编号残留 ---
        if _DOUBLE_NUM_RE.match(title):
            issues.append(f"L{lineno} 双编号残留: {title[:50]!r}")
            continue

        num, _rest = parse_heading_number(title)

        # 年份式标题（"2024 年度总结"）不算编号，也不参与序列
        if num is None and re.match(r'^\d{4}\s', title):
            continue

        if num is None:
            # 仅当该层级在用编号时，缺编号才判红（规约 06）
            if numbered_level.get(level):
                issues.append(f"L{lineno} H{level} 标题缺编号: {title[:50]!r}")
            continue

        # --- 2. 编号层级不符 ---
        if len(num) != _expected_depth(level):
            issues.append(
                f"L{lineno} 编号层级不符: H{level} 应为 {_expected_depth(level)} 段，"
                f"实为 {len(num)} 段 → {title[:50]!r}"
            )
            continue

        # --- 3. 编号乱序（只查"回退/重复"，不查跳号）---
        if level == 2:
            h2_seq.append(num[0])
            if len(h2_seq) > 1 and h2_seq[-1] <= h2_seq[-2]:
                issues.append(
                    f"L{lineno} H2 编号乱序: {h2_seq[-2]} → {h2_seq[-1]}"
                )
            h3_expect = None
            h3_seq = []
            h4_expect = None
            h4_seq = []
        elif level == 3:
            if h3_expect is None:
                h3_expect = (num[0], num[1])
                h3_seq = [num[1]]
            else:
                if num[0] != h3_expect[0]:
                    issues.append(
                        f"L{lineno} H3 归属错章: 期望 {h3_expect[0]}.x，实为 {num[0]}.{num[1]}"
                    )
                elif num[1] <= h3_seq[-1]:
                    issues.append(
                        f"L{lineno} H3 编号乱序: {num[0]}.{h3_seq[-1]} → {num[0]}.{num[1]}"
                    )
                h3_seq.append(num[1])
            h4_expect = None
            h4_seq = []
        else:  # level >= 4
            if h4_expect is None:
                h4_expect = (num[0], num[1], num[2])
                h4_seq = [num[2]]
            else:
                if num[:2] != h4_expect[:2]:
                    issues.append(
                        f"L{lineno} H{level} 归属错节: 期望 {h4_expect[0]}.{h4_expect[1]}.x，"
                        f"实为 {num[0]}.{num[1]}.{num[2]}"
                    )
                elif num[2] <= h4_seq[-1]:
                    issues.append(
                        f"L{lineno} H{level} 编号乱序: "
                        f"{num[0]}.{num[1]}.{h4_seq[-1]} → {num[0]}.{num[1]}.{num[2]}"
                    )
                h4_seq.append(num[2])

    return issues


if __name__ == '__main__':  # pragma: no cover - 自测入口
    cases = [
        ("2.1 AI 页面操作点击", "AI 页面操作点击"),
        ("2. AI 页面操作点击", "AI 页面操作点击"),
        ("2、AI 页面操作点击", "AI 页面操作点击"),
        ("3.5G 时代", "3.5G 时代"),
        ("第一章 概述", "概述"),
        ("第1章 概述", "概述"),
        ("1. 第一章 概述", "概述"),
        ("Level 2 概述", "概述"),
        ("一、概述", "概述"),
        ("L3 概述", "概述"),
    ]
    ok = True
    for raw, want in cases:
        got = strip_heading_number(raw)
        flag = 'OK ' if got == want else 'BAD'
        if got != want:
            ok = False
        print(f"{flag} {raw!r} -> {got!r} (want {want!r})")
    raise SystemExit(0 if ok else 1)
