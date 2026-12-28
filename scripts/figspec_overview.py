#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""figspec_overview.py — 全文版笔记头部「总览」图元 spec 生成器（v5.11 契约）

用法（经 _llm_step.py 运行，凭据由它注入）：
    python _llm_step.py figspec_overview.py <src_md> <spec_out.json> [--report r.md]

产出：顶层 {"figures": [...], "warnings": [...]} 的图元契约 JSON。全文版笔记头部
插一张「总览」图元（不占图号、不进图表索引），四层结构：

    L1 结论条  thesis  {text, basis}
    L2 数字带  metrics [{value, label, basis}]
    L3 要点卡  items   [{title, text, basis}]
    L4 主线路径 path   [{label, basis}]

硬约束（全部在脚本内**自校验**，不合格的条目带反馈重试，仍不行则逐条丢弃 ——
宁缺毋滥，绝不用「自己总结的一句话」凑数）：
  * 每条 basis 必须**逐字命中**源文（单行连续子串，`basis in origin`）；
  * value / text 里的**每个数字**必须出现在同一条 basis 内（拦截数字漂移）；
  * caption / insight 复用 fig_note_policy（禁「口径 / 原文 / 逐字 / 本图…」等
    笔记处理过程话术），relation / insight / 文案复用 recap_style_policy（禁套话）；
  * 数量与长度超上限 ⇒ 截断到上限并**记录到 warnings**（不得静默）。

四段式（与 scripts/figspec_long.py 同构）：
    §1 提示词   build_prompt()      —— 原文切片 + 契约说明
    §2 规范化   normalize_figure()  —— 字段清洗 / 去过程话术 / 去套话 / 长度截断
    §3 校验     validate_figure()   —— basis 逐字命中 / 数字漂移 / 数量与长度上限
    §4 重试     generate_overview() —— 带反馈重试 + basis 回填接地 + 逐条丢弃

本模块**不依赖 render_figures**（渲染器改动属于后续批次），只依赖两个既有
单一策略模块 fig_note_policy / recap_style_policy（不新增词表）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

# --- 单一策略模块（先绑定，避免宿主注入层改写 sys.path 顺序） ---
from fig_note_policy import (  # noqa: E402
    FIG_NOTE_PROMPT_RULES,
    note_problems,
    sanitize_caption,
)
from recap_style_policy import cliche_hits, sanitize_cliche  # noqa: E402

try:  # 宿主运行时的注入层（仅 _llm_step.py 启动时存在；单测/直接导入时不强依赖）
    import _llm_step  # noqa: F401  导入即打补丁（call_vision 拼接 / max_tokens / 截断检测）
except Exception:  # pragma: no cover
    _llm_step = None
try:
    import _llm_vision  # noqa: E402
except Exception:  # pragma: no cover
    _llm_vision = None

MODEL = os.environ.get("LDP_LLM_MODEL", "MiniMax-M3")
SEP = "｜"
FIG_TYPE = "总览"
FIG_SHAPE = FIG_TYPE + SEP + "四层要点卡版式"
DEFAULT_FIG_TITLE = "全文要点总览"
FIG_ID = "ov-01"

# ---------------------------------------------------------------------------
# 阈值（单一来源：后续批次的 overview_gate.py 应从这里 import，不要另立一份）
# ---------------------------------------------------------------------------

LIMITS = {
    "thesis_text_max": 60,
    "item_title_max": 10,
    "item_text_max": 24,
    "metric_label_max": 8,
    "metric_value_max": 16,
    "path_label_max": 12,
    "relation_min": 12,
    "relation_max": 60,
    "insight_max": 120,
    "caption_max": 40,
    "basis_max": 120,
    "metrics_min": 3,
    "metrics_max": 5,
    "items_min": 5,
    "items_max": 8,
    "path_min": 3,
    "path_max": 5,
}

DEFAULT_COUNTS = {"items": 6, "metrics": 4, "path": 4}

HEAD_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
BULLET_RE = re.compile(r"^-\s*\*\*(.+?)\*\*\s*[:：]?\s*(.*)$")
DIGIT_RE = re.compile(r"\d+(?:\.\d+)?%?")
METRIC_TOKEN_RE = re.compile(r"(\d+(?:\.\d+)?)(%|元|万人|亿)?")


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def one_line(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def strip_markup(text: str) -> str:
    """去掉列表符 / 加粗 / 行内标记，只留可上卡的文字。"""
    s = str(text or "")
    s = re.sub(r"^\s*[-+•]\s*", "", s)
    s = re.sub(r"^\s*\d+[.)、]\s*", "", s)
    s = s.replace("**", "").replace("`", "")
    return one_line(s).strip("：:，,。、 ;；")


def split_sentences(line: str) -> list[str]:
    parts = re.split(r"(?<=[。！？；!?;])", str(line or ""))
    return [p for p in parts if p.strip()]


def digit_tokens(text: str) -> list[str]:
    return DIGIT_RE.findall(str(text or ""))


def basis_hit(basis: str, origin: str) -> bool:
    """basis 是否是源文的逐字单行子串。"""
    if not basis or "\n" in basis:
        return False
    return basis in origin


def digits_ok(text: str, basis: str) -> bool:
    """text 里的每个数字是否都出现在 basis 内。"""
    b = str(basis or "")
    return all(tok in b for tok in digit_tokens(text))


def truncate_clean(text: str, limit: int, tag: str, warnings: list) -> str:
    """超上限 ⇒ 截断到上限并**记录**（不得静默）；优先在标点处断开。"""
    s = str(text or "")
    if len(s) <= limit:
        return s
    cut = s[:limit]
    for i in range(len(cut) - 1, 0, -1):
        if cut[i] in "：:，,、；; /":
            cut = cut[:i]
            break
    warnings.append("%s 超过 %d 字，已截断为 %d 字" % (tag, limit, len(cut)))
    return cut


def parse_json_obj(raw: str):
    """从 LLM 输出里稳健地取一个 JSON 对象（剥围栏 / 去尾逗号 / raw_decode）。"""
    if not raw:
        return None
    s = str(raw).strip()
    s = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", s)
    s = re.sub(r"\s*```\s*$", "", s)
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j <= i:
        return None
    cand = s[i:j + 1]
    for attempt in (cand, re.sub(r",\s*([}\]])", r"\1", cand)):
        try:
            obj = json.loads(attempt)
            if isinstance(obj, dict):
                return obj
        except Exception:  # noqa: BLE001
            pass
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", s):
        try:
            obj, _ = dec.raw_decode(s[m.start():])
            if isinstance(obj, dict):
                return obj
        except Exception:  # noqa: BLE001
            continue
    return None


# ---------------------------------------------------------------------------
# §1 提示词：原文切片 + 契约说明
# ---------------------------------------------------------------------------

PROMPT = """你在为一份整理好的中文长文设计一张「全文要点总览」信息图（图元契约）。

下面给的是**原文的真实片段**（按章节主线 + 原文自带的要点回顾 + 行动清单排列）：
---
{context}
---

只输出一个 JSON 对象（不要 ``` 围栏、不要任何解释），结构：
{{"title": "{fig_title}",
  "relation": "一句话说明全文主线（12-60字）",
  "caption": "只允许「单位：…」「时间：…」这类阅读必需信息，没有就输出空字符串 \\"\\"",
  "insight": "1-2 句业务结论（≤120字）",
  "thesis": {{"text": "全文核心论点（≤60字）", "basis": "依据句（原文逐字）"}},
  "metrics": [{{"value": "442.7 万", "label": "人群资产（≤8字）", "basis": "原文逐字"}}],
  "items": [{{"title": "≤10字", "text": "≤24字", "basis": "原文逐字"}}],
  "path": [{{"label": "≤12字", "basis": "原文逐字"}}]}}

硬规则（违反会被拒收并要求重出）：
1. 每条 basis 必须是上面片段里**连续逐字**的一段（单行、≤80字），一字不改，
   不加省略号、不跨行、不拼接。
2. value / text / label 里出现的**每个数字**，必须在这个条目自己的 basis 里
   逐字出现（value 写 "442.7 万"，basis 里就必须有 "442.7 万"）。
3. 数字、比例、金额、单位一律照抄原文，不换算、不取整、不造新数字。
4. 数量：items {n_items} 条、metrics {n_metrics} 条、path {n_path} 个节点。
5. 长度上限：thesis.text ≤60字；items[].title ≤10字；items[].text ≤24字；
   metrics[].label ≤8字；metrics[].value ≤16字；path[].label ≤12字；
   relation 12-60字；insight ≤120字。
6. caption 只允许「单位：…」「时间：…」这类阅读必需信息；没有就输出 ""。
7. 不要写套话，禁用：这组要点、共同构成、便于理解、有助于、梳理了原文、综上、
   总体来看、由此可见、抓住…的要点、关键一步、落到执行、核心在于理解。
8. 图元标题固定为「{fig_title}」，不要改成别的（尤其不要用「速览」）。
9. 只输出 JSON 对象本身。

{note_rules}"""

NOTE_RULES = FIG_NOTE_PROMPT_RULES


def chapter_outline(md: str) -> list[dict]:
    """每个 H2 章节：标题 + 导语首句。"""
    out: list[dict] = []
    cur: dict | None = None
    for ln in md.splitlines():
        m = HEAD_RE.match(ln)
        if m:
            if len(m.group(1)) == 2:
                if cur:
                    out.append(cur)
                cur = {"title": m.group(2).strip(), "lead": ""}
            continue
        if cur is not None and not cur["lead"]:
            s = ln.strip()
            if s and not s.startswith(("#", "|", "-", "*", ">", "!")):
                cur["lead"] = s
    if cur:
        out.append(cur)
    return out


def extract_review(md: str) -> tuple[list[str], list[str]]:
    """抽取原文自带的「全文要点回顾」要点行与「可执行行动清单」表格行。"""
    bullets: list[str] = []
    rows: list[str] = []
    mode = None
    for ln in md.splitlines():
        s = ln.strip()
        if s.startswith("#"):
            if "要点回顾" in s:
                mode = "bullets"
            elif "行动清单" in s:
                mode = "rows"
            else:
                mode = None
            continue
        if mode == "bullets" and s.startswith("-"):
            bullets.append(s)
        elif mode == "rows" and s.startswith("|"):
            rows.append(s)
    return bullets, rows


def doc_title(md: str) -> str:
    for ln in md.splitlines():
        m = HEAD_RE.match(ln)
        if m and len(m.group(1)) == 1:
            return m.group(2).strip()
    return ""


def build_context(md: str, extra: str = "", max_chars: int = 14000) -> str:
    """把原文切片成给 LLM 的上下文（只读必要切片：章节骨架 + 自带回顾 + 行动清单）。"""
    parts: list[str] = []
    title = doc_title(md)
    if title:
        parts.append("【文档标题】\n%s" % title)

    chapters = chapter_outline(md)
    if chapters:
        lines = []
        for i, c in enumerate(chapters, 1):
            lead = ""
            for seg in split_sentences(c["lead"]):
                if len(seg.strip()) >= 10:
                    lead = seg.strip()
                    break
            if not lead:
                lead = (c["lead"] or "").strip()[:70]
            lines.append("%d. %s —— %s" % (i, c["title"], lead[:70]))
        parts.append("【章节主线（标题 + 导语首句）】\n" + "\n".join(lines))

    bullets, rows = extract_review(md)
    if bullets:
        parts.append("【全文自带要点回顾（原文逐字）】\n" + "\n".join(bullets[:24]))
    if rows:
        parts.append("【可执行行动清单（原文逐字表格行）】\n" + "\n".join(rows[:24]))

    if extra:
        parts.append("【补充上下文】\n" + extra.strip())

    ctx = "\n\n".join(parts)
    if len(ctx) > max_chars:
        ctx = ctx[:max_chars]
    return ctx


def build_prompt(context: str, counts: dict) -> str:
    return PROMPT.format(
        context=context,
        n_items=counts.get("items", DEFAULT_COUNTS["items"]),
        n_metrics=counts.get("metrics", DEFAULT_COUNTS["metrics"]),
        n_path=counts.get("path", DEFAULT_COUNTS["path"]),
        fig_title=DEFAULT_FIG_TITLE,
        note_rules=NOTE_RULES,
    )


# ---------------------------------------------------------------------------
# §2 规范化：字段清洗 / 去过程话术 / 去套话 / 长度截断（截断必记录）
# ---------------------------------------------------------------------------

def normalize_figure(raw: dict, counts: dict, warnings: list) -> dict:
    """LLM JSON → 契约条目（不校验 basis，只做形状与长度规范化）。"""
    raw = raw if isinstance(raw, dict) else {}

    title = strip_markup(raw.get("title") or "")
    if not title or len(title) > 24 or cliche_hits(title):
        title = DEFAULT_FIG_TITLE

    # relation：命中套话 ⇒ 清洗；清洗后过短/为空 ⇒ 丢弃（由校验层触发重出）
    relation_raw = one_line(raw.get("relation") or "")
    if relation_raw and cliche_hits(relation_raw):
        warnings.append("relation 命中套话（%s），已清洗" % "、".join(cliche_hits(relation_raw)[:3]))
    relation = sanitize_cliche(relation_raw, fallback="")
    if len(relation) > LIMITS["relation_max"]:
        relation = truncate_clean(relation, LIMITS["relation_max"], "relation", warnings)
    if len(relation) < LIMITS["relation_min"]:
        relation = ""

    caption_raw = one_line(raw.get("caption") or "")
    if caption_raw and note_problems(caption_raw):
        warnings.append("caption 含笔记处理过程话术（%s），已置空"
                        % "、".join(note_problems(caption_raw)[:3]))
    caption = sanitize_caption(caption_raw)
    if len(caption) > LIMITS["caption_max"]:
        caption = truncate_clean(caption, LIMITS["caption_max"], "caption", warnings)

    # insight：命中过程话术 / 套话 ⇒ **丢弃**（不静默替换，由校验层触发重出）
    insight_raw = one_line(raw.get("insight") or "")
    if insight_raw and note_problems(insight_raw):
        warnings.append("insight 含笔记处理过程话术（%s），已丢弃并要求重出"
                        % "、".join(note_problems(insight_raw)[:3]))
        insight = ""
    elif insight_raw and cliche_hits(insight_raw):
        warnings.append("insight 命中套话（%s），已清洗"
                        % "、".join(cliche_hits(insight_raw)[:3]))
        insight = sanitize_cliche(insight_raw, fallback="")
        if not insight:
            warnings.append("insight 清洗后为空，已丢弃并要求重出")
    elif insight_raw:
        insight = insight_raw
    else:
        insight = relation  # LLM 压根没给 insight 时，用 relation 兜底
    if len(insight) > LIMITS["insight_max"]:
        insight = truncate_clean(insight, LIMITS["insight_max"], "insight", warnings)

    th = raw.get("thesis") if isinstance(raw.get("thesis"), dict) else {}
    thesis_text = one_line(th.get("text") or raw.get("thesis_text") or "")
    thesis_text = truncate_clean(thesis_text, LIMITS["thesis_text_max"], "thesis.text", warnings)
    thesis_basis = one_line(th.get("basis") or "")

    metrics = []
    for m in (raw.get("metrics") or [])[: LIMITS["metrics_max"] + 4]:
        if not isinstance(m, dict):
            continue
        value = truncate_clean(one_line(m.get("value") or ""),
                               LIMITS["metric_value_max"], "metrics.value", warnings)
        label = truncate_clean(strip_markup(m.get("label") or ""),
                               LIMITS["metric_label_max"], "metrics.label", warnings)
        basis = one_line(m.get("basis") or "")
        if not value or not label:
            continue
        metrics.append({"value": value, "label": label, "basis": basis})
    if len(metrics) > LIMITS["metrics_max"]:
        warnings.append("metrics 数量 %d 超上限，截到 %d 条" % (len(metrics), LIMITS["metrics_max"]))
        metrics = metrics[: LIMITS["metrics_max"]]

    items = []
    for it in (raw.get("items") or [])[: LIMITS["items_max"] + 6]:
        if not isinstance(it, dict):
            continue
        it_title = truncate_clean(strip_markup(it.get("title") or ""),
                                  LIMITS["item_title_max"], "items.title", warnings)
        it_text = truncate_clean(one_line(it.get("text") or ""),
                                 LIMITS["item_text_max"], "items.text", warnings)
        basis = one_line(it.get("basis") or "")
        if not it_title or not it_text:
            continue
        items.append({"title": it_title, "text": it_text, "basis": basis})
    if len(items) > LIMITS["items_max"]:
        warnings.append("items 数量 %d 超上限，截到 %d 条" % (len(items), LIMITS["items_max"]))
        items = items[: LIMITS["items_max"]]

    path = []
    for p in (raw.get("path") or [])[: LIMITS["path_max"] + 4]:
        if isinstance(p, dict):
            label = truncate_clean(strip_markup(p.get("label") or ""),
                                  LIMITS["path_label_max"], "path.label", warnings)
            basis = one_line(p.get("basis") or "")
        elif isinstance(p, str):
            label = truncate_clean(strip_markup(p), LIMITS["path_label_max"], "path.label", warnings)
            basis = ""
        else:
            continue
        if not label:
            continue
        path.append({"label": label, "basis": basis})
    if len(path) > LIMITS["path_max"]:
        warnings.append("path 数量 %d 超上限，截到 %d 个" % (len(path), LIMITS["path_max"]))
        path = path[: LIMITS["path_max"]]

    return {
        "id": FIG_ID,
        "role": "overview",
        "placement": "head",
        "type": FIG_TYPE,
        "shape": FIG_SHAPE,
        "title": title,
        "relation": relation,
        "caption": caption,
        "insight": insight,
        "source": thesis_basis,
        "thesis": {"text": thesis_text, "basis": thesis_basis},
        "metrics": metrics,
        "items": items,
        "path": path,
    }


# ---------------------------------------------------------------------------
# §3 校验：basis 逐字命中 / 数字漂移 / 数量与长度上限 / 话术与套话
# ---------------------------------------------------------------------------

def _check_basis(basis: str, origin: str, tag: str, errs: list) -> None:
    if not basis:
        errs.append("%s.basis 为空" % tag)
    elif "\n" in basis:
        errs.append("%s.basis 含换行（必须单行连续子串）" % tag)
    elif basis not in origin:
        errs.append("%s.basis 不是原文逐字子串" % tag)
    elif len(basis) > LIMITS["basis_max"]:
        errs.append("%s.basis 过长（%d > %d）" % (tag, len(basis), LIMITS["basis_max"]))


def _check_digits(text: str, basis: str, tag: str, errs: list) -> None:
    for tok in digit_tokens(text):
        if tok not in (basis or ""):
            errs.append("%s 的数字 %s 未出现在自己的 basis 内（数字漂移）" % (tag, tok))
            return


def validate_figure(fig: dict, origin: str) -> list[str]:
    """逐条自校验：返回错误列表（空 = 合格）。"""
    errs: list[str] = []
    th = fig.get("thesis") or {}
    if not th.get("text"):
        errs.append("thesis.text 为空")
    _check_basis(th.get("basis") or "", origin, "thesis", errs)
    _check_digits(th.get("text") or "", th.get("basis") or "", "thesis.text", errs)

    metrics = fig.get("metrics") or []
    if not (LIMITS["metrics_min"] <= len(metrics) <= LIMITS["metrics_max"]):
        errs.append("metrics 数量 %d 不在 %d–%d" % (len(metrics), LIMITS["metrics_min"], LIMITS["metrics_max"]))
    for i, m in enumerate(metrics):
        _check_basis(m.get("basis") or "", origin, "metrics[%d]" % i, errs)
        _check_digits(m.get("value") or "", m.get("basis") or "", "metrics[%d].value" % i, errs)
        if len(m.get("label") or "") > LIMITS["metric_label_max"]:
            errs.append("metrics[%d].label 超过 %d 字" % (i, LIMITS["metric_label_max"]))

    items = fig.get("items") or []
    if not (LIMITS["items_min"] <= len(items) <= LIMITS["items_max"]):
        errs.append("items 数量 %d 不在 %d–%d" % (len(items), LIMITS["items_min"], LIMITS["items_max"]))
    for i, it in enumerate(items):
        _check_basis(it.get("basis") or "", origin, "items[%d]" % i, errs)
        _check_digits(it.get("text") or "", it.get("basis") or "", "items[%d].text" % i, errs)
        if len(it.get("title") or "") > LIMITS["item_title_max"]:
            errs.append("items[%d].title 超过 %d 字" % (i, LIMITS["item_title_max"]))
        if len(it.get("text") or "") > LIMITS["item_text_max"]:
            errs.append("items[%d].text 超过 %d 字" % (i, LIMITS["item_text_max"]))

    path = fig.get("path") or []
    if not (LIMITS["path_min"] <= len(path) <= LIMITS["path_max"]):
        errs.append("path 数量 %d 不在 %d–%d" % (len(path), LIMITS["path_min"], LIMITS["path_max"]))
    for i, p in enumerate(path):
        _check_basis(p.get("basis") or "", origin, "path[%d]" % i, errs)
        _check_digits(p.get("label") or "", p.get("basis") or "", "path[%d].label" % i, errs)
        if len(p.get("label") or "") > LIMITS["path_label_max"]:
            errs.append("path[%d].label 超过 %d 字" % (i, LIMITS["path_label_max"]))

    rel = fig.get("relation") or ""
    if not (LIMITS["relation_min"] <= len(rel) <= LIMITS["relation_max"]):
        errs.append("relation 长度 %d 不在 %d–%d" % (len(rel), LIMITS["relation_min"], LIMITS["relation_max"]))
    if cliche_hits(rel):
        errs.append("relation 命中套话：%s" % "、".join(cliche_hits(rel)[:3]))
    ins = fig.get("insight") or ""
    if not ins:
        errs.append("insight 为空")
    if len(ins) > LIMITS["insight_max"]:
        errs.append("insight 超过 %d 字" % LIMITS["insight_max"])
    if note_problems(ins):
        errs.append("insight 含笔记处理过程话术：%s" % "、".join(note_problems(ins)[:3]))
    if cliche_hits(ins):
        errs.append("insight 命中套话：%s" % "、".join(cliche_hits(ins)[:3]))
    if note_problems(fig.get("caption") or ""):
        errs.append("caption 含笔记处理过程话术：%s" % "、".join(note_problems(fig.get("caption") or "")[:3]))
    return errs


def verify_basis(fig: dict, origin: str) -> dict:
    """独立复核：每条 basis 是否逐字命中源文（收口判据）。"""
    entries: list[tuple[str, str]] = [("thesis", (fig.get("thesis") or {}).get("basis") or "")]
    for i, m in enumerate(fig.get("metrics") or []):
        entries.append(("metrics[%d]" % i, m.get("basis") or ""))
    for i, it in enumerate(fig.get("items") or []):
        entries.append(("items[%d]" % i, it.get("basis") or ""))
    for i, p in enumerate(fig.get("path") or []):
        entries.append(("path[%d]" % i, p.get("basis") or ""))
    rows = [(tag, b, basis_hit(b, origin)) for tag, b in entries]
    hit = sum(1 for r in rows if r[2])
    return {"total": len(rows), "hit": hit, "rows": rows, "all_hit": hit == len(rows) and bool(rows)}


# ---------------------------------------------------------------------------
# §4 重试：反馈重试 + basis 回填接地 + 逐条丢弃（宁缺毋滥）
# ---------------------------------------------------------------------------

def ground_basis(text: str, origin: str, max_len: int = None) -> str:
    """回填接地：在原文中找一段**逐字包含** text 的句子作为 basis。"""
    if not text:
        return ""
    max_len = max_len or LIMITS["basis_max"]
    if "\n" not in text and text in origin:
        return text
    for line in origin.splitlines():
        if text not in line:
            continue
        for seg in split_sentences(line):
            s = seg.strip()
            if text in s and len(s) <= max_len:
                return s
        s = line.strip()
        if len(s) <= max_len:
            return s
    return ""


def repair_figure(fig: dict, origin: str, warnings: list) -> dict:
    """把不合格的 basis 回填接地；接地不上的条目**逐条丢弃**。"""
    th = fig.get("thesis") or {}
    if not basis_hit(th.get("basis") or "", origin):
        g = ground_basis(th.get("text") or "", origin)
        if g and digits_ok(th.get("text") or "", g):
            th["basis"] = g
            fig["source"] = g
            warnings.append("thesis.basis 无法逐字接地，已回填接地")
        else:
            warnings.append("thesis.basis 无法接地，thesis 判空")

    for group, key in (("metrics", "value"), ("items", "text"), ("path", "label")):
        kept = []
        for ent in fig.get(group) or []:
            if basis_hit(ent.get("basis") or "", origin):
                kept.append(ent)
                continue
            probe = ent.get(key) or ""
            g = ground_basis(probe, origin)
            if g and digits_ok(probe, g):
                ent["basis"] = g
                kept.append(ent)
                warnings.append("%s 的一条 basis 已回填接地" % group)
            else:
                warnings.append("%s 的一条因 basis 无法逐字接地被丢弃" % group)
        fig[group] = kept
    return fig


def _short_label(text: str, limit: int) -> str:
    """章节名 → 短标签（优先在「：」处断开）。"""
    s = strip_markup(text)
    if "：" in s:
        head = s.split("：", 1)[0].strip()
        if head and len(head) <= limit:
            return head
    return s


# 指标值里的计量单位（长单位优先，「万人」不能被拆成「万」+「人」）
VALUE_UNIT_RE = re.compile(r"(万人|亿元|万元|个人|次|元|万|亿|天|日|年|月|%|倍|台|件|人)")


def derive_caption(metrics: list) -> str:
    """图注兜底：**只**从指标值本身派生单位，不编造时间窗。

    例：metrics 值 {"442.7万人", "3～10次"} ⇒ 「单位：万人、次」。
    """
    units: list[str] = []
    for m in metrics or []:
        for u in VALUE_UNIT_RE.findall(str(m.get("value") or "")):
            if u not in units:
                units.append(u)
    if not units:
        return ""
    return "单位：" + "、".join(units[:4])


def apply_caption_fallback(fig: dict, origin: str, warnings: list) -> dict:
    """图注为空 ⇒ 按指标单位派生（**记录**在 warnings，不静默）。"""
    if fig.get("caption"):
        return fig
    derived = derive_caption(fig.get("metrics") or [])
    if not derived:
        return fig
    if note_problems(derived):
        return fig
    fig["caption"] = derived
    warnings.append("图注为空，已按指标单位派生：%s" % derived)
    return fig


def fallback_items(md: str, n: int) -> list[dict]:
    """确定性兜底要点：取原文自带的「全文要点回顾」条目。"""
    bullets, _rows = extract_review(md)
    out: list[dict] = []
    for b in bullets:
        m = BULLET_RE.match(b)
        if not m:
            continue
        chapter, desc = m.group(1).strip(), m.group(2).strip()
        basis = desc or chapter
        if not basis or basis not in md:
            continue
        title = _short_label(chapter, LIMITS["item_title_max"]) or chapter
        title = truncate_clean(title, LIMITS["item_title_max"], "items.title", [])
        text = truncate_clean(desc or chapter, LIMITS["item_text_max"], "items.text", [])
        out.append({"title": title, "text": text, "basis": basis})
        if len(out) >= n:
            break
    return out


def fallback_metrics(md: str, n: int) -> list[dict]:
    """确定性兜底数字：取「可执行行动清单」的量化指标列。"""
    _bullets, rows = extract_review(md)
    out: list[dict] = []
    for row in rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        stage, kpi = cells[0], cells[-1]
        if not kpi or kpi in ("量化指标", "---", "---"):
            continue
        if "---" in kpi:
            continue
        tok = METRIC_TOKEN_RE.search(kpi)
        if not tok:
            continue
        value = (tok.group(1) + (tok.group(2) or "")).strip()
        label = _short_label(stage, LIMITS["metric_label_max"])
        if not label:
            continue
        label = truncate_clean(label, LIMITS["metric_label_max"], "metrics.label", [])
        basis = kpi
        if basis not in md:
            continue
        if value in basis and len(out) < n:
            out.append({"value": value, "label": label, "basis": basis})
        if len(out) >= n:
            break
    return out


def fallback_path(md: str, n: int) -> list[dict]:
    """确定性兜底主线：章节标题（逐字）。"""
    out: list[dict] = []
    for c in chapter_outline(md):
        title = c["title"]
        if title not in md:
            continue
        label = _short_label(title, LIMITS["path_label_max"])
        label = truncate_clean(label, LIMITS["path_label_max"], "path.label", [])
        out.append({"label": label, "basis": title})
        if len(out) >= n:
            break
    return out


def fallback_figure(md: str, counts: dict, warnings: list) -> dict:
    """确定性兜底整图（LLM 全败时用）：全部 basis 取自原文逐字片段。"""
    chapters = chapter_outline(md)
    thesis_text = ""
    thesis_basis = ""
    if chapters:
        lead = chapters[0]["lead"]
        for seg in split_sentences(lead):
            if len(seg.strip()) >= 12:
                thesis_basis = seg.strip()
                break
        if not thesis_basis:
            thesis_basis = (lead or "").strip()[:60]
        if thesis_basis and thesis_basis in md:
            thesis_text = truncate_clean(thesis_basis, LIMITS["thesis_text_max"], "thesis.text", warnings)

    relation = ""
    labels = [_short_label(c["title"], 10) for c in chapters[:4]]
    labels = [x for x in labels if x]
    if labels:
        cand = "、".join(labels)
        if LIMITS["relation_min"] <= len(cand) <= LIMITS["relation_max"] and not cliche_hits(cand):
            relation = cand

    insight = ""
    bullets, _rows = extract_review(md)
    for b in bullets:
        m = BULLET_RE.match(b)
        if m:
            desc = m.group(2).strip()
            if desc and desc in md and not note_problems(desc) and not cliche_hits(desc):
                insight = desc[: LIMITS["insight_max"]]
                break

    fig = {
        "id": FIG_ID,
        "role": "overview",
        "placement": "head",
        "type": FIG_TYPE,
        "shape": FIG_SHAPE,
        "title": DEFAULT_FIG_TITLE,
        "relation": relation,
        "caption": "",
        "insight": insight or relation,
        "source": thesis_basis,
        "thesis": {"text": thesis_text, "basis": thesis_basis},
        "metrics": fallback_metrics(md, counts.get("metrics", DEFAULT_COUNTS["metrics"])),
        "items": fallback_items(md, counts.get("items", DEFAULT_COUNTS["items"])),
        "path": fallback_path(md, counts.get("path", DEFAULT_COUNTS["path"])),
    }
    fig = apply_caption_fallback(fig, md, warnings)
    warnings.append("使用确定性兜底图元（LLM 未产出合格结果）")
    return fig


def topup_figure(fig: dict, md: str, counts: dict, warnings: list) -> dict:
    """数量不足时用确定性素材补齐（basis 仍取自原文逐字）。"""
    need_items = counts.get("items", DEFAULT_COUNTS["items"])
    if len(fig.get("items") or []) < LIMITS["items_min"]:
        have = {it.get("basis") for it in fig.get("items") or []}
        for it in fallback_items(md, need_items * 2):
            if len(fig["items"]) >= max(LIMITS["items_min"], need_items):
                break
            if it["basis"] in have:
                continue
            fig["items"].append(it)
            have.add(it["basis"])
            warnings.append("items 数量不足，用原文要点回顾补齐")
    if len(fig.get("metrics") or []) < LIMITS["metrics_min"]:
        have = {m.get("basis") for m in fig.get("metrics") or []}
        for m in fallback_metrics(md, counts.get("metrics", DEFAULT_COUNTS["metrics"]) * 2):
            if len(fig["metrics"]) >= LIMITS["metrics_min"]:
                break
            if m["basis"] in have:
                continue
            fig["metrics"].append(m)
            have.add(m["basis"])
            warnings.append("metrics 数量不足，用行动清单量化指标补齐")
    if len(fig.get("path") or []) < LIMITS["path_min"]:
        have = {p.get("basis") for p in fig.get("path") or []}
        for p in fallback_path(md, counts.get("path", DEFAULT_COUNTS["path"]) * 2):
            if len(fig["path"]) >= LIMITS["path_min"]:
                break
            if p["basis"] in have:
                continue
            fig["path"].append(p)
            have.add(p["basis"])
            warnings.append("path 数量不足，用章节主线补齐")
    return fig


def llm(prompt: str, retries: int = 3, timeout: int = 300) -> str:
    """调宿主注入的 LLM（凭据由 _llm_step.py 注入）；失败退避重试。"""
    fn = getattr(_llm_vision, "call_vision", None) if _llm_vision is not None else None
    if fn is None:
        raise RuntimeError(
            "LLM 后端不可用：_llm_vision.call_vision 缺失"
            "（请经 _llm_step.py 启动，或设置 ANTHROPIC_API_KEY / ANTHROPIC_BASE_URL）")
    last = None
    for i in range(retries):
        try:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(fn, prompt, [], MODEL)
                return fut.result(timeout=timeout)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError("LLM 失败: %s" % str(last)[:200])


def generate_overview(md: str, counts: dict | None = None, llm_call=None,
                      max_attempts: int = 3, extra_context: str = "") -> tuple[dict, list]:
    """主流程：提示词 → 规范化 → 校验 → 重试（+ basis 回填接地）。

    返回 (figure, warnings)。无论走哪条路，返回的图元 **basis 必须 100% 逐字命中**。
    """
    counts = dict(DEFAULT_COUNTS, **(counts or {}))
    warnings: list[str] = []
    context = build_context(md, extra_context)
    call = llm_call or llm

    errs: list[str] = []
    for attempt in range(max_attempts):
        w_mark = len(warnings)
        prompt = build_prompt(context, counts)
        if errs:
            prompt += ("\n\n上一版 JSON 被自校验判红，原因：\n- " + "\n- ".join(errs[:10]) +
                       "\n请逐条修正后重新只输出一个 JSON 对象（字段名与结构保持不变）。")
        try:
            raw_text = call(prompt)
        except Exception as e:  # noqa: BLE001
            warnings.append("第 %d 次 LLM 调用失败：%s" % (attempt + 1, str(e)[:120]))
            errs = ["LLM 调用失败"]
            continue
        raw = parse_json_obj(raw_text)
        if not isinstance(raw, dict):
            errs = ["输出不是合法 JSON 对象"]
            continue
        fig = normalize_figure(raw, counts, warnings)
        fig = apply_caption_fallback(fig, md, warnings)
        errs = validate_figure(fig, md)
        if not errs:
            return fig, warnings
        fig = repair_figure(fig, md, warnings)
        fig = topup_figure(fig, md, counts, warnings)
        errs = validate_figure(fig, md)
        if not errs:
            return fig, warnings
        # 清洗 / 丢弃原因也要回灌给 LLM（否则它不知道自己哪条被判红）
        fb = [w for w in warnings[w_mark:] if ("丢弃" in w or "清洗" in w or "接地" in w)]
        if fb:
            errs = errs + fb
        warnings.append("第 %d 版仍不合格：%s" % (attempt + 1, "；".join(errs[:6])))

    fb = fallback_figure(md, counts, warnings)
    fb = topup_figure(fb, md, counts, warnings)
    return fb, warnings


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def write_report(path: Path, fig: dict, md: str, warnings: list) -> None:
    vb = verify_basis(fig, md)
    lines = ["# 概览 spec 生成报告", ""]
    lines.append("- 图元 id：%s / role=%s / placement=%s" % (fig.get("id"), fig.get("role"), fig.get("placement")))
    lines.append("- 类型：%s（%s）" % (fig.get("type"), fig.get("shape")))
    lines.append("- 标题：%s" % fig.get("title"))
    lines.append("- relation：%s" % fig.get("relation"))
    lines.append("- caption：%s" % (fig.get("caption") or "（空）"))
    lines.append("- insight：%s" % fig.get("insight"))
    lines.append("")
    lines.append("## basis 逐字命中复核（源文 %d 字符）" % len(md))
    lines.append("")
    lines.append("| 条目 | basis | 逐字命中 |")
    lines.append("|---|---|---|")
    for tag, b, ok in vb["rows"]:
        lines.append("| %s | %s | %s |" % (tag, (b or "")[:60].replace("|", "／"), "✅" if ok else "❌"))
    lines.append("")
    lines.append("- 合计 %d 条，命中 %d 条，**全部命中：%s**" % (vb["total"], vb["hit"], "是" if vb["all_hit"] else "否"))
    lines.append("")
    lines.append("## 计数")
    lines.append("")
    lines.append("- thesis：%d 字" % len((fig.get("thesis") or {}).get("text") or ""))
    lines.append("- metrics：%d 条 / items：%d 条 / path：%d 个" % (
        len(fig.get("metrics") or []), len(fig.get("items") or []), len(fig.get("path") or [])))
    lines.append("")
    if warnings:
        lines.append("## warnings（截断 / 丢弃 / 接地记录，不得静默）")
        lines.append("")
        for w in warnings:
            lines.append("- %s" % w)
        lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="生成全文版头部「总览」图元 spec")
    ap.add_argument("src", help="净化正文 md（clean_v57.md）")
    ap.add_argument("out", help="spec 输出 json（落 tmp/，不进 output/）")
    ap.add_argument("--report", default="", help="报告输出 md（可选）")
    ap.add_argument("--context", default="", help="补充上下文文件（可选）")
    ap.add_argument("--items", type=int, default=DEFAULT_COUNTS["items"])
    ap.add_argument("--metrics", type=int, default=DEFAULT_COUNTS["metrics"])
    ap.add_argument("--path", type=int, default=DEFAULT_COUNTS["path"])
    ap.add_argument("--no-llm", action="store_true", help="只用确定性兜底（调试用）")
    args = ap.parse_args(argv)

    src = Path(args.src)
    out = Path(args.out)
    md = src.read_text(encoding="utf-8")

    extra = ""
    if args.context:
        extra = Path(args.context).read_text(encoding="utf-8")

    counts = {"items": args.items, "metrics": args.metrics, "path": args.path}
    if args.no_llm:
        warnings: list[str] = []
        fig = fallback_figure(md, counts, warnings)
        fig = topup_figure(fig, md, counts, warnings)
    else:
        fig, warnings = generate_overview(md, counts, extra_context=extra)

    vb = verify_basis(fig, md)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"figures": [fig], "warnings": warnings},
                               ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8", newline="\n")
    if args.report:
        write_report(Path(args.report), fig, md, warnings)
    print("[overview] %s → %s" % (src.name, out.name))
    print("[overview] metrics=%d items=%d path=%d | basis %d/%d 逐字命中 | warnings=%d" % (
        len(fig.get("metrics") or []), len(fig.get("items") or []), len(fig.get("path") or []),
        vb["hit"], vb["total"], len(warnings)))
    for tag, b, ok in vb["rows"]:
        if not ok:
            print("[overview] MISS %s: %s" % (tag, (b or "")[:60]), file=sys.stderr)
    return 0 if vb["all_hit"] else 1


if __name__ == "__main__":
    sys.exit(main())
