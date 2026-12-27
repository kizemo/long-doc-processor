"""tests/test_purify_asr_asr_mode.py — P0-2：ASR 时间戳分段标题不再当章节骨架。

事故（2026-12-26 三胖_全店布局实测）：raw 转录 5,865 段全是 `## [HH:MM:SS.cc] 句子`，
purify 把每块第一个分段句子当 expected H2，成稿出现 24 个 ASR 碎片章标题。
修复：检测到 ≥80% H2 为时间戳分段标题 ⇒ ASR 模式：去掉 `## ` 标记、按字符均分 chunk、
LLM 生成 8–18 字实质标题并用 is_valid_generated_title 确定性校验。
"""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import purify_v4_4_hierarchical as pvh  # noqa: E402
from purify_v4_4_hierarchical import (  # noqa: E402
    Chunk,
    is_asr_timestamp_heading,
    is_valid_generated_title,
    looks_like_asr_segment_headings,
    purify_chunk,
    split_asr_chunks,
)

RAW = """# 三胖_全店布局 - ASR Raw

> 模型: faster-whisper

---

## [00:00:01.30] 如果没有利润 我们已经死了

## [00:00:04.30] 所以我们下次也会读到我的话题

## [00:00:06.30] 这是第三段内容。

## [00:00:10.30] OK

## [00:00:14.30] 这是第五段内容。
"""


def test_detect_asr_timestamp_headings():
    assert is_asr_timestamp_heading("[00:00:01.30] 如果没有利润") is True
    assert is_asr_timestamp_heading("1. 产品裂变底层逻辑") is False
    assert looks_like_asr_segment_headings(RAW) is True
    assert looks_like_asr_segment_headings("## 1. A\n\n## 2. B\n") is False


def test_split_asr_chunks_demotes_headings_and_has_no_expected_title():
    chunks = split_asr_chunks(RAW, n_chunks=2)
    assert len(chunks) == 2
    assert all(c.needs_title for c in chunks)
    assert all(c.expected_h2_title == "" for c in chunks)
    joined = "\n".join(c.raw_text for c in chunks)
    assert "\n## [" not in joined and not joined.startswith("## [")
    # 时间戳行保留给净化 prompt 删除（不再当标题）
    assert "[00:00:01.30] 如果没有利润" in joined


def test_generated_title_validation_discriminates():
    assert is_valid_generated_title("价格带覆盖与成交测算") is True
    assert is_valid_generated_title("7. 价格带覆盖与成交测算") is True  # 带编号前缀可接受
    assert is_valid_generated_title("[00:00:01.30] 利润生死线") is False
    assert is_valid_generated_title("大家考虑一下") is False
    assert is_valid_generated_title("抢人") is False
    assert is_valid_generated_title("需求的什么") is False
    assert is_valid_generated_title("这是吗") is False
    assert is_valid_generated_title("总结与行动建议") is False


def test_purify_chunk_asr_mode_retries_invalid_title_then_accepts():
    chunk = Chunk(chunk_index=1, expected_h2_title="",
                  raw_text="[00:00:01.30] 如果没有利润", needs_title=True)
    with patch.object(pvh, "call_vision", side_effect=[
        "## 大家考虑一下\n\n净化后的正文。",
        "## 利润生死线与经营质量\n\n净化后的正文。",
    ]) as m:
        out = purify_chunk(chunk, "model", total_chunks=2)
    assert out.startswith("## 利润生死线与经营质量")
    assert m.call_count == 2
    assert chunk.generated_title == "利润生死线与经营质量"


def test_purify_chunk_asr_mode_fallback_when_all_invalid():
    chunk = Chunk(chunk_index=2, expected_h2_title="",
                  raw_text="[00:00:04.30] 我们来看这个案例", needs_title=True)
    with patch.object(pvh, "call_vision", return_value="## 抢人\n\n正文。") as m:
        out = purify_chunk(chunk, "model", total_chunks=2)
    assert m.call_count == 3
    assert out.startswith("## 第2部分")
    assert "[00:00:04.30]" not in out


def test_purify_document_asr_mode_end_to_end(tmp_path):
    inp = tmp_path / "raw.md"
    inp.write_text(RAW, encoding="utf-8")
    out = tmp_path / "cleaned.md"
    with patch.object(pvh, "call_vision", return_value="## 利润生死线分析\n\n净化后的内容。") as m:
        rc = pvh.purify_document(inp, out, n_chunks=2)
    assert rc == 0
    assert m.call_count == 2
    txt = out.read_text(encoding="utf-8")
    assert txt.count("\n## ") == 2
    assert "## 利润生死线分析" in txt
    assert "## 如果没有利润" not in txt
    assert "## 大家考虑一下" not in txt
    assert "[00:00:01.30]" not in txt


def test_normal_mode_unchanged():
    """普通文档（非 ASR 时间戳标题）仍走原逻辑：expected 标题来自原文。"""
    md = "# T\n\n## 1. 产品裂变底层逻辑\n\n正文。\n\n## 2. 隐性需求挖掘\n\n正文。\n"
    chunks = pvh.split_into_chunks(md, skeleton_h2=[], n_chunks=8)
    assert len(chunks) == 2
    assert all(not c.needs_title for c in chunks)
    assert chunks[0].expected_h2_title == "1. 产品裂变底层逻辑"
