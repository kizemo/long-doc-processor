#!/usr/bin/env python3
"""lexicon_lock.py — v5.8 层 1：词元台账（lexicon_lock.json）。

输入：
  - transcript_raw.md（ASR 转写原文）
  - ai_note/frame_text.txt（AI 笔记对照，可选）
  - 项目术语表 tmp/project_terms.txt（可选）
  - 内置 references/asr_corrections.yaml
  - refine_stage.DEFAULT_TERMS + 常用词白名单
输出：tmp/lexicon_lock.json
  {
    "protected_terms": {term: ["raw", "ai_note", "terms", "builtin"]},
    "wrong_terms": {错误写法: 正确词},
    "paraphrase_ok": [合法改写常用词]
  }

用法：
  python scripts/lexicon_lock.py --raw tmp/part2_transcript_raw.md \
      --note tmp/ai_note/frame_text.txt --terms tmp/project_terms.txt \
      --out tmp/lexicon_lock.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SKILL_ROOT = Path(__file__).resolve().parent.parent
BUILTIN_CORRECTIONS = SKILL_ROOT / "references" / "asr_corrections.yaml"
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
STOP_CHARS = set(
    "的了是在和与有也就都很不这那个一上中下里说会要能对把被给让到为或而但等我你他她它们吗呢吧啊着过之其与及以于将已所"
)
# 常用通用词（改写阶段允许出现，不算自造词）
COMMON_WORDS = """方法 方式 问题 结果 原因 过程 阶段 情况 条件 目标 指标 数据 用户 客户 产品 商品
服务 市场 行业 店铺 商家 平台 流量 转化 增长 利润 成本 价格 价值 需求 供给 策略 计划 执行 复盘
动作 内容 信息 系统 工具 规则 标准 模型 结构 逻辑 关系 影响 作用 效果 效率 能力 资源 机会 风险
时间 周期 节奏 比例 数量 质量 规模 速度 趋势 变化 差异 优势 劣势 重点 核心 关键 基础 背景 案例
经验 方法 技巧 步骤 流程 环节 场景 人群 客户 团队 组织 管理 运营 销售 推广 投放 渠道 内容 品牌
品类 款式 产品 爆品 单品 组合 搭配 陈列 库存 供应链 交付 体验 口碑 评价 信任 认知 决策 购买
复购 留存 活跃 流失 拉新 促活 变现 收益 投入 产出 预算 费用 折扣 优惠 活动 节日 大促 日常"""
try:
    from refine_stage import DEFAULT_TERMS  # type: ignore
except Exception:  # pragma: no cover
    DEFAULT_TERMS = []


def extract_terms_from_text(text: str, cap: int = 1200, min_count: int = 2) -> list[str]:
    """抽取重复出现的 2–5 字中文词（碎片过滤，同 asr_context_audit.extract_note_terms 口径）。"""
    if not text:
        return []
    counter: Counter[str] = Counter()
    for m in CJK_RUN_RE.finditer(text):
        run = m.group(0)
        for L in range(2, 6):
            for i in range(len(run) - L + 1):
                g = run[i:i + L]
                if any(ch in STOP_CHARS for ch in g):
                    continue
                counter[g] += 1
    fragments: set[str] = set()
    for h, ch in counter.items():
        if len(h) < 3:
            continue
        for sub in (h[:-1], h[1:]):
            if len(sub) >= 2 and counter.get(sub, 0) <= ch:
                fragments.add(sub)
    items = [(g, c) for g, c in counter.items() if c >= min_count and g not in fragments]
    items.sort(key=lambda x: (-x[1] * len(x[0]), -len(x[0]), x[0]))
    return [g for g, _ in items[:cap]]


def _load_builtin_corrections() -> dict[str, str]:
    if not BUILTIN_CORRECTIONS.exists():
        return {}
    try:
        import yaml
        data = yaml.safe_load(BUILTIN_CORRECTIONS.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}
    wrong: dict[str, str] = {}
    for r in data.get("rules", []) if isinstance(data, dict) else []:
        if not isinstance(r, dict):
            continue
        frm = str(r.get("from") or "")
        to = str(r.get("to") or "")
        if frm and to and frm != to and not r.get("keep"):
            wrong[frm] = to
    return wrong


def build_lock(raw_text: str = "", note_text: str = "", terms: list[str] | None = None,
               raw_cap: int = 1200) -> dict:
    protected: dict[str, list[str]] = {}

    def add(term: str, src: str) -> None:
        term = (term or "").strip()
        if len(term) < 2:
            return
        lst = protected.setdefault(term, [])
        if src not in lst:
            lst.append(src)

    for t in extract_terms_from_text(raw_text, cap=raw_cap):
        add(t, "raw")
    for t in extract_terms_from_text(note_text, cap=raw_cap):
        add(t, "ai_note")
    for t in (terms or []):
        add(t, "terms")
    for t in DEFAULT_TERMS:
        add(t, "builtin_terms")
    wrong = _load_builtin_corrections()
    for frm, to in wrong.items():
        add(to, "builtin")
    paraphrase_ok = list(dict.fromkeys(
        [w for w in COMMON_WORDS.split() if w]
        + [str(t) for t in DEFAULT_TERMS if t]
        + [to for to in wrong.values() if to]
    ))
    for w in paraphrase_ok:
        add(w, "whitelist")
    return {
        "protected_terms": protected,
        "wrong_terms": wrong,
        "paraphrase_ok": paraphrase_ok,
    }


def load_terms_file(path: str | Path | None) -> list[str]:
    p = Path(path) if path else None
    if not p or not p.exists():
        return []
    out: list[str] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            out.append(s)
    return out


def load_lock(path: str | Path | None) -> dict:
    if not path:
        return {"protected_terms": {}, "wrong_terms": {}, "paraphrase_ok": []}
    p = Path(path)
    if not p.exists():
        return {"protected_terms": {}, "wrong_terms": {}, "paraphrase_ok": []}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {
                "protected_terms": data.get("protected_terms") or {},
                "wrong_terms": data.get("wrong_terms") or {},
                "paraphrase_ok": data.get("paraphrase_ok") or [],
            }
    except Exception:
        pass
    return {"protected_terms": {}, "wrong_terms": {}, "paraphrase_ok": []}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="v5.8 层 1：词元台账 lexicon_lock.json")
    ap.add_argument("--raw", type=Path, default=None)
    ap.add_argument("--note", type=Path, default=None)
    ap.add_argument("--terms", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    raw_text = args.raw.read_text(encoding="utf-8") if args.raw and args.raw.exists() else ""
    note_text = args.note.read_text(encoding="utf-8") if args.note and args.note.exists() else ""
    terms = load_terms_file(args.terms)
    lock = build_lock(raw_text, note_text, terms)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[lexicon-lock] protected={len(lock['protected_terms'])} "
          f"wrong={len(lock['wrong_terms'])} paraphrase={len(lock['paraphrase_ok'])} "
          f"-> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
