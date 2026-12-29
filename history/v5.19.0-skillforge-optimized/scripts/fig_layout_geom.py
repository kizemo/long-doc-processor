#!/usr/bin/env python3
"""fig_layout_geom.py — 图元文本几何估算（v5.7）。

渲染器（render_figures.py）与版式门禁 V20（check_visual_diversity.py）共用：
  * 按字符估宽（CJK/全角 ≈ 1em，ASCII ≈ 0.55em，空格 ≈ 0.3em）；
  * 按像素宽度折行（不改字、不丢字）；
  * 文本 bbox 与相交判定。

这是估算而非真实字体度量；留 6% 余量用于排版，门禁判定用 2px 容差。
"""
from __future__ import annotations

import unicodedata

STOP_PUNCT = "，。；；：、！？,;:!? 　"
LINE_HEIGHT_RATIO = 1.18


def char_units(ch: str) -> float:
    """单个字符的宽度（以 em 为单位）。"""
    if ch in " \t":
        return 0.3
    if ch == "\u3000":
        return 1.0
    ea = unicodedata.east_asian_width(ch)
    if ea in ("W", "F") or ord(ch) > 0x2E80:
        return 1.0
    return 0.55


def estimate_text_width(text: str, font_size: float) -> float:
    """估算一段文本在给定字号下的像素宽度。"""
    return sum(char_units(c) for c in str(text or "")) * float(font_size)


def wrap_by_px(text: str, max_px: float, font_size: float,
               max_lines: int | None = None, ellipsis: bool = False) -> list[str]:
    """按像素宽度折行。

    - 默认不丢字（max_lines=None 时输出全部）。
    - 指定 max_lines 且 ellipsis=True 时，超出部分在末行加「…」截断（仅用于容错展示，
      契约层仍应由 validate_spec 拒绝超长文本）。
    """
    s = str(text or "").strip()
    if not s:
        return []
    max_px = max(1.0, float(max_px))
    fs = float(font_size)
    lines: list[str] = []
    cur = ""
    cur_w = 0.0
    for ch in s:
        cw = char_units(ch) * fs
        if cur and cur_w + cw > max_px:
            # 优先在最近的标点后断行（保证上一行不过短）
            cut = -1
            for i in range(len(cur) - 1, max(0, int(len(cur) * 0.45)) - 1, -1):
                if cur[i] in STOP_PUNCT:
                    cut = i
                    break
            if cut >= 0 and cut < len(cur) - 1:
                lines.append(cur[:cut + 1])
                cur = cur[cut + 1:] + ch
            else:
                lines.append(cur)
                cur = ch
            cur_w = estimate_text_width(cur, fs)
        else:
            cur += ch
            cur_w += cw
    if cur:
        lines.append(cur)
    if max_lines is not None and len(lines) > max_lines:
        kept = lines[:max_lines]
        if ellipsis:
            kept[-1] = kept[-1][:-1] + "…"
        lines = kept
    return lines


def text_bbox(text: str, x: float, y: float, font_size: float,
              anchor: str = "start") -> tuple[float, float, float, float]:
    """估算一个 <text> 的 bbox：(x0, y0, x1, y1)。y 是基线。"""
    w = estimate_text_width(text, font_size)
    a = (anchor or "start").strip().lower()
    if a == "middle":
        x0, x1 = x - w / 2.0, x + w / 2.0
    elif a == "end":
        x0, x1 = x - w, x
    else:
        x0, x1 = x, x + w
    y0 = y - 0.82 * font_size
    y1 = y + 0.24 * font_size
    return (x0, y0, x1, y1)


def boxes_overlap(a: tuple[float, float, float, float],
                  b: tuple[float, float, float, float],
                  tol: float = 2.0) -> bool:
    """两个 bbox 是否实质相交（重叠宽高都超过 tol 像素）。"""
    ox = min(a[2], b[2]) - max(a[0], b[0])
    oy = min(a[3], b[3]) - max(a[1], b[1])
    return ox > tol and oy > tol
