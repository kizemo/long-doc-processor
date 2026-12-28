#!/usr/bin/env python3
"""回归：purify ASR 模式 `_split_paragraphs_even` 的分组必须均匀。

缺陷（2026-12-28 老草项目实测）：旧实现把 `acc` 每分组清零，却拿累计阈值
`total * target_idx / k` 比较，导致前若干组逐组膨胀（2459 段 ASR 切 24 块时
最大 16744 字符，触发 max_chars=8000 硬断言），尾部大半组分到几十字符。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import purify_v4_4_hierarchical as P  # noqa: E402


def _asr_md(n_paras: int, para_len: int = 24) -> str:
    lines = ["# demo - ASR Raw", ""]
    for i in range(n_paras):
        ts = f"00:{i // 60:02d}:{i % 60:02d}.00"
        lines.append(f"## [{ts}] " + ("测" * para_len))
        lines.append("")
    return "\n".join(lines)


def test_split_paragraphs_even_is_uniform():
    text = "\n\n".join(["甲" * 30] * 200)
    groups = P._split_paragraphs_even(text, 12)
    assert len(groups) == 12
    avg = sum(len(g) for g in groups) / len(groups)
    assert max(len(g) for g in groups) <= avg * 1.5, [len(g) for g in groups]
    assert min(len(g) for g in groups) >= avg * 0.5, [len(g) for g in groups]


def test_split_asr_chunks_respects_max_chars():
    md = _asr_md(2459)  # 与老草同量级：2000+ 段 ASR
    chunks = P.split_asr_chunks(md, 24)
    assert len(chunks) == 24
    lens = [len(c.raw_text) for c in chunks]
    assert max(lens) <= P.DEFAULT_MAX_CHARS, lens
    assert min(lens) >= 1000, lens
