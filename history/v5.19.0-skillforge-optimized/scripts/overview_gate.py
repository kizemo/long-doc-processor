#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""overview_gate.py — V21「聚合图元逐项有据」判定 + 概览图元角色约束（v5.11）。

背景
----
全文版笔记头部的「总览」图元是**聚合图元**：一张图里同时给核心论点、关键数字、
要点卡与主线路径。V2 的溯源口径是「`data-visual-source` 必须是源文的逐字子串」，
对聚合图元不适配（它只有**一个** source，却有十几条内容）。

于是把「逐条有据」单独做成一条规则 **V21**：图元把每一条内容（thesis /
metrics / items / path）的「可见文字 + 逐字依据」序列化进 `data-visual-basis`
属性，门禁逐条核对：

  1. 每一条都必须有 basis；
  2. basis 必须是源文的**逐字**单行子串（`basis in origin`）；
  3. 该条可见文字里的**每个数字**必须出现在自己的 basis 内（拦截数字漂移）；
  4. caption / insight 不得含笔记处理过程话术（复用 fig_note_policy，不新增词表）；
  5. 缺 `data-visual-basis` / 条目数为 0 / 条目数超上限 ⇒ 判红。

另有**概览图元的角色约束**（V18 窄豁免的反向约束）：
  * 全文 `role="overview"` 的图元**有且仅有 1 个**；
  * 且必须出现在**第一个 `<h2>` 章节之前**（即正文第一段之前）。

口径集中在本模块（调用点不硬编码）：
  * 阈值从 `figspec_overview.LIMITS` **import**（生成侧单一来源，改口径只改一处）；
  * 过程话术词表复用 `fig_note_policy.BAD_NOTE_PATTERNS`（不新增词表）。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from fig_note_policy import note_problems  # noqa: E402
from figspec_overview import LIMITS as GEN_LIMITS  # noqa: E402

# 聚合图元的角色标记
OVERVIEW_ROLE = "overview"

# 全文概览图元的数量上限（有且仅有 1 个）
MAX_OVERVIEW_FIGURES = 1

# 门禁阈值 = 生成侧阈值（单一来源）+ 门禁专有项
LIMITS = dict(GEN_LIMITS)
LIMITS.update(
    {
        "figures_max": MAX_OVERVIEW_FIGURES,
        # bbox 判定容差（与 fig_layout_geom.boxes_overlap 的默认值一致）
        "bbox_tolerance": 2.0,
    }
)

_DIGIT_RE = re.compile(r"\d+(?:\.\d+)?%?")
_FIRST_H2_RE = re.compile(r"<h2\b", re.I)


def is_overview(attrs: dict) -> bool:
    """图元是否带 ``role="overview"``（聚合图元角色标记）。"""
    return str((attrs or {}).get("data-visual-role", "")).strip() == OVERVIEW_ROLE


def digit_tokens(text: str) -> list[str]:
    """文本里的数字 token（含百分号；用于数字漂移比对）。"""
    return _DIGIT_RE.findall(str(text or ""))


def basis_entries(payload: dict) -> list[tuple[str, str, str]]:
    """把 basis 载荷拆成 (组名, 可见文字, basis) 三元组列表。"""
    out: list[tuple[str, str, str]] = []
    th = payload.get("thesis") or {}
    out.append(("thesis", str(th.get("text") or ""), str(th.get("basis") or "")))
    for i, m in enumerate(payload.get("metrics") or []):
        if not isinstance(m, dict):
            continue
        visible = f'{m.get("value") or ""} {m.get("label") or ""}'
        out.append((f"metrics[{i}]", visible, str(m.get("basis") or "")))
    for i, it in enumerate(payload.get("items") or []):
        if not isinstance(it, dict):
            continue
        visible = f'{it.get("title") or ""} {it.get("text") or ""}'
        out.append((f"items[{i}]", visible, str(it.get("basis") or "")))
    for i, p in enumerate(payload.get("path") or []):
        if not isinstance(p, dict):
            continue
        out.append((f"path[{i}]", str(p.get("label") or ""), str(p.get("basis") or "")))
    return out


def audit_overview_figure(attrs: dict, note_text: str = "", insight_text: str = "",
                          origin: str | None = None) -> list[str]:
    """V21：逐条核对一个聚合图元。返回原因列表（空 = 通过）。

    ``origin=None``（门禁没给 ``--source``）时**跳过逐字比对**，只判结构与话术。
    """
    reasons: list[str] = []
    raw = str((attrs or {}).get("data-visual-basis", "") or "")
    if not raw.strip():
        return ["缺少 data-visual-basis 属性（聚合图元必须逐条有据）"]
    try:
        payload = json.loads(raw)
    except Exception:  # noqa: BLE001
        return ["data-visual-basis 不是合法 JSON"]
    if not isinstance(payload, dict):
        return ["data-visual-basis 不是 JSON 对象"]

    # 条目数（0 条 / 超上限 ⇒ 判红）
    bounds = {
        "metrics": (LIMITS["metrics_min"], LIMITS["metrics_max"]),
        "items": (LIMITS["items_min"], LIMITS["items_max"]),
        "path": (LIMITS["path_min"], LIMITS["path_max"]),
    }
    for group, (lo, hi) in bounds.items():
        n = len(payload.get(group) or [])
        if n == 0:
            reasons.append(f"{group} 条目数为 0")
        elif not (lo <= n <= hi):
            reasons.append(f"{group} 条目数 {n} 超出 {lo}–{hi}")

    thesis = payload.get("thesis") or {}
    if not str(thesis.get("text") or "").strip():
        reasons.append("thesis.text 为空")

    # 逐条：basis 存在 / 逐字命中 / 数字不漂移
    for tag, visible, basis in basis_entries(payload):
        if not basis.strip():
            reasons.append(f"{tag} 缺少 basis")
            continue
        if "\n" in basis:
            reasons.append(f"{tag}.basis 含换行（必须单行连续子串）")
            continue
        if origin is not None and basis not in origin:
            reasons.append(f"{tag}.basis 不是原文逐字子串")
        for tok in digit_tokens(visible):
            if tok not in basis:
                reasons.append(
                    f"{tag} 的数字 {tok} 未出现在自己的 basis 内（数字漂移）"
                )
                break

    # caption / insight 过程话术（复用 V19 的词表，不新增）
    for tag, txt in (("caption", note_text), ("insight", insight_text)):
        probs = note_problems(txt)
        if probs:
            reasons.append(f"{tag} 含笔记处理过程话术：{'、'.join(probs[:3])}")

    return reasons


def audit_overview_placement(fig_infos: list[dict], text: str) -> list[str]:
    """概览图元的**唯一性**与**位置**约束（V18 窄豁免的反向约束）。

    ``fig_infos``：``[{"start": int, "attrs": {...}}, ...]``（start = 图元在文本中的起点）。
    """
    issues: list[str] = []
    overviews = [f for f in (fig_infos or []) if is_overview(f.get("attrs") or {})]
    if len(overviews) > MAX_OVERVIEW_FIGURES:
        issues.append(
            f'V18: 全文 role="overview" 的图元有且仅有 {MAX_OVERVIEW_FIGURES} 个'
            f"（当前 {len(overviews)} 个）"
        )
    if len(overviews) == 1:
        m = _FIRST_H2_RE.search(text or "")
        if m and int(overviews[0].get("start", 0)) > m.start():
            issues.append("V18: 概览图元必须出现在第一个 <h2> 章节之前")
    return issues


def overview_summary(figs: list[dict]) -> str:
    """报告行：本次判定了几个聚合图元。"""
    n = sum(1 for f in (figs or []) if is_overview((f or {}).get("attrs") or {}))
    return f"V21 overview per-item evidence: {n} overview figure(s) checked"
