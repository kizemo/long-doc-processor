#!/usr/bin/env python3
"""purify_v4_4_hierarchical.py — v4.4 核心净化(hierarchical pipeline)

按骨架 H2 切分 → LLM 净化 → retry 兜底 → 强制对齐骨架。

SKILL.md v4.4 changelog 关键约束:
  - 8 chunk 切分(每 chunk 1 H2 期望)
  - LLM 调 references/purification-prompt.md
  - 强制 1 H2/chunk(SKILL Gotcha:LLM 经常违反,实测 8 块首次 26 H2)
  - retry + 项目级 merge 兜底

用法:
  python scripts/purify_v4_4_hierarchical.py <input.md> -o <output.md> --n-chunks 8
  python scripts/purify_v4_4_hierarchical.py <input.md> -o <output.md> --skeleton <skeleton.md>
  python scripts/purify_v4_4_hierarchical.py <input.md> -o <output.md> --dry-run  # 只切不调 LLM
"""
from __future__ import annotations

import argparse
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# 让 CLI 直接 import 同包脚本
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
try:
    from scripts._llm_vision import call_vision, safe_llm_call
except ImportError:
    from _llm_vision import call_vision, safe_llm_call  # type: ignore
from utils import (  # noqa: E402
    read_file_safely, write_file_safely, log,
    make_verbose_status_callback, make_standard_parser, safe_main,
)


# 配置 ------------------------------------------------------------

DEFAULT_MODEL = "claude-sonnet-4-5"
DEFAULT_N_CHUNKS = 8
DEFAULT_MAX_CHARS = 8000  # SKILL Gotcha:超出会让 LLM 自由发挥(M-02 衍生)
PURIFICATION_PROMPT_PATH = "references/purification-prompt.md"


# Prompt 模板 --------------------------------------------------------

PURIFY_CHUNK_PROMPT_TEMPLATE = """你是中文电商培训讲义文稿的"净化"专家。

## 任务
对以下一份 ASR 转录段落做净化:
- **保留**:5 类核心资产(概念 / 案例 / 数据 / 逻辑 / 表格)+ 8 类实质内容
- **删除**:4 类噪声(纪律语 / 引导语 / 寒暄 / 口语填充词)+ 直播广告 7 类 + 直播间互动
- **重写**:不通顺句子,但**不删原文信息单元**(信息量守恒)

## 骨架约束(必须遵守)
本块在 cleaned.md 中对应的 H2 标题为:
{skeleton_h2}

请**保留此标题**作为本块输出的 ## 标题,标题文字完全一致。
本块**只输出 1 个 H2**,不要新增额外 H2,不要把内容塞到其它 H2。

## 章节数量约束
本 chunk 在 cleaned.md 完整结构中应为第 {chunk_index}/{total_chunks} 个 H2。
不要输出任何前置/后置 H2(否则骨架错位)。

## 完整净化规约
参见 references/purification-prompt.md(本项目内置),其全部规则本块均需执行。

## 输入块(原始 ASR 转录)
{chunk_text}

## 输出要求
- 完整 Markdown(不是 diff)
- H1 / frontmatter 不要输出(只输出 ## + 内容)
- 表格 / 列表 / 引用块保留
- 时间戳行 `[HH:MM:SS] xxx` 必须删除
- 行末口语填充词"对吧/是吧/嗯/啊"必须删除
- 不新增原块没有的句子、案例、数据

## 输出块(直接给完整 Markdown,不要解释)
"""


# 数据结构 --------------------------------------------------------

@dataclass
class Chunk:
    """一个 H2 chunk(包含标题 + 正文)"""
    chunk_index: int              # 1-based 序号
    expected_h2_title: str       # 期望输出的 H2 标题
    raw_text: str                # 原始 ASR 内容(去掉 H1/preamble)
    cleaned_text: str = ""       # LLM 输出(初始化后填)
    retry_count: int = 0         # LLM 调用次数(retry 计数)
    h2_actual_count: int = 0     # 实际输出的 H2 数(用于 verify)
    needs_title: bool = False    # True = ASR 分段模式：没有现成标题，由 LLM 生成实质标题
    generated_title: str = ""    # ASR 模式 LLM 生成且通过校验的标题（不含编号）


# 骨架提取 + chunk 切分 ----------------------------------------------

_H2_RE = re.compile(r'^##\s+(.+?)$', re.MULTILINE)
_H1_RE = re.compile(r'^#\s+(.+?)$', re.MULTILINE)


def extract_h2_titles(md_text: str) -> list[str]:
    """提取 markdown 中所有 H2 标题(去掉 '# ' 前缀)。"""
    titles: list[str] = []
    for m in _H2_RE.finditer(md_text):
        title = m.group(1).strip()
        titles.append(title)
    return titles


def extract_skeleton_h2(skeleton_path: Path) -> list[str]:
    """读 skeleton 文件,提取所有 H2 标题。"""
    if not skeleton_path.exists():
        return []
    content = read_file_safely(skeleton_path)
    return extract_h2_titles(content)


def split_into_chunks(md_text: str, skeleton_h2: list[str],
                      n_chunks: int = DEFAULT_N_CHUNKS) -> list[Chunk]:
    """按 H2 切分输入 md 为 chunks。

    策略:
      1. 优先按 H2 边界切:每 H2 = 1 chunk(如果 H2 数 ≤ n_chunks)
      2. 否则按 char count 切:每 chunk ≈ len/N,优先 H2 边界
      3. skeleton_h2 非空时,以 skeleton 为准(用于 anchor)

    Returns: Chunk 列表(每个 chunk 含期望 H2 标题)
    """
    # 抽 preamble(第一个 H2 之前的所有内容)
    first_h2_match = _H2_RE.search(md_text)
    if first_h2_match:
        preamble = md_text[:first_h2_match.start()]
    else:
        preamble = md_text  # 无 H2,全部当 preamble

    # 找所有 H2 标题 + 位置
    h2_positions: list[tuple[int, str]] = []
    for m in _H2_RE.finditer(md_text):
        title = m.group(1).strip()
        h2_positions.append((m.start(), title))

    if not h2_positions:
        # 无 H2:整个 preamble 作为 1 个 chunk
        return [Chunk(
            chunk_index=1,
            expected_h2_title="(no H2)",
            raw_text=preamble,
        )]

    # 切分:每个 H2 章节 = 1 chunk
    chunks: list[Chunk] = []
    n_h2 = len(h2_positions)
    target_count = min(n_chunks, n_h2)

    if target_count >= n_h2:
        # 每个 H2 = 1 chunk(直接 1:1 切)
        for i, (offset, title) in enumerate(h2_positions):
            next_offset = h2_positions[i + 1][0] if i + 1 < n_h2 else len(md_text)
            block_text = md_text[offset:next_offset]
            expected_title = (skeleton_h2[i] if i < len(skeleton_h2) else title)
            chunks.append(Chunk(
                chunk_index=i + 1,
                expected_h2_title=expected_title,
                raw_text=block_text,
            ))
        return chunks

    # H2 多于 target_count:合并相邻 H2 到同一 chunk(尽量均匀)
    h2_per_chunk = n_h2 // target_count
    remainder = n_h2 % target_count
    cur_h2_idx = 0
    for c in range(target_count):
        chunk_h2_count = h2_per_chunk + (1 if c < remainder else 0)
        if cur_h2_idx >= n_h2:
            break
        start_offset = h2_positions[cur_h2_idx][0]
        end_h2_idx = min(cur_h2_idx + chunk_h2_count, n_h2)
        end_offset = h2_positions[end_h2_idx][0] if end_h2_idx < n_h2 else len(md_text)
        block_text = md_text[start_offset:end_offset]
        # 期望标题 = skeleton[cur_h2_idx](若 skeleton 短则用实际首个)
        expected_title = (skeleton_h2[cur_h2_idx] if cur_h2_idx < len(skeleton_h2)
                          else h2_positions[cur_h2_idx][1])
        chunks.append(Chunk(
            chunk_index=c + 1,
            expected_h2_title=expected_title,
            raw_text=block_text,
        ))
        cur_h2_idx = end_h2_idx
    return chunks


# ASR 时间戳分段标题识别 + ASR 模式切分 ---------------------------------
#
# 实测（2026-12-26 三胖_全店布局）：raw 转录每段都是 `## [HH:MM:SS.cc] 句子`
# （5,865 个 H2）。若按普通骨架处理，chunk 的 expected_h2_title 会变成第一段
# ASR 碎片句（"大家考虑一下"/"抢人"）并一路传入成稿。检测到这种输入时进入
# **ASR 模式**：忽略分段标题（去掉 `## ` 标记），按字符预算均分 chunk，由
# LLM 为每块生成 8–18 字实质标题，并做确定性标题质量校验。

_TS_HEADING_PREFIX_RE = re.compile(
    r'^\s*[\[\(【]?\d{1,2}:\d{2}:\d{2}(?:[.,]\d+)?[\]\)】]?\s*')
_ASR_TITLE_BANNED_RE = re.compile(
    r'[?？]|大家|同学们|我们|你们|对吧|是吧|就是说|然后|那个|这个|嗯|啊'
    r'|什么|怎么|课程|讲师|课堂|学员|总结与行动建议')
_HEADING_NUM_PREFIX_RE = re.compile(
    r'^\s*\d+(?:\s*[.．]\s*\d+)*\s*[.．、:：]?\s+')


def is_asr_timestamp_heading(title: str) -> bool:
    """标题是否以 ASR 时间戳开头（如 `[00:00:01.30] 如果没有利润 我们已经死了`）。"""
    return bool(_TS_HEADING_PREFIX_RE.match(title or ''))


def looks_like_asr_segment_headings(md_text: str) -> bool:
    """H2 中 ≥80%（且至少 2 个）是时间戳分段标题 ⇒ 视为原始 ASR 转录。"""
    titles = extract_h2_titles(md_text)
    if len(titles) < 2:
        return False
    hits = sum(1 for t in titles if is_asr_timestamp_heading(t))
    return hits >= 2 and hits / len(titles) >= 0.8


def is_valid_generated_title(title: str) -> bool:
    """校验 LLM 为 ASR 片段生成的章节标题（确定性规则，防口语碎片/疑问句/时间戳）。"""
    t = (title or '').strip()
    if not t or is_asr_timestamp_heading(t):
        return False
    core = _HEADING_NUM_PREFIX_RE.sub('', t).strip()
    if is_asr_timestamp_heading(core):
        return False
    n_cjk = len(re.findall(r'[\u4e00-\u9fff]', core))
    if n_cjk < 4 or not (4 <= len(core) <= 24):
        return False
    if _ASR_TITLE_BANNED_RE.search(core):
        return False
    if core.endswith(('吗', '呢')):
        return False
    return True


def _demote_timestamp_headings(text: str) -> str:
    """把 `## [HH:MM:SS] ...` 标题降级为普通时间戳行（交给净化 prompt 删除）。"""
    return re.sub(
        r'^##[ \t]+(?=[\[\(【]?\d{1,2}:\d{2}:\d{2})', '', text, flags=re.MULTILINE)


def _split_paragraphs_even(text: str, k: int) -> list[str]:
    """把段落列表按字符数尽量均分成 k 组（保持原顺序）。"""
    paras = [p for p in re.split(r'\n\s*\n', text) if p.strip()]
    if not paras:
        return []
    k = max(1, min(k, len(paras)))
    total = sum(len(p) for p in paras)
    out: list[list[str]] = []
    cur: list[str] = []
    cum = 0          # 累计字符数（不随分组重置；阈值 = total * target_idx / k 是累计口径）
    target_idx = 1
    for i, p in enumerate(paras):
        cur.append(p)
        cum += len(p)
        remaining_chunks = k - len(out) - 1
        remaining_paras = len(paras) - i - 1
        if remaining_chunks > 0 and (
                cum >= total * target_idx / k or remaining_paras == remaining_chunks):
            out.append(cur)
            cur = []
            target_idx += 1
    if cur:
        out.append(cur)
    return ["\n\n".join(g) for g in out]


def split_asr_chunks(md_text: str, n_chunks: int = DEFAULT_N_CHUNKS) -> list[Chunk]:
    """ASR 模式切分：去掉时间戳 H2 标记，按字符预算均分成 ≤n_chunks 块。"""
    first_h2 = _H2_RE.search(md_text)
    body = md_text[first_h2.start():] if first_h2 else md_text
    body = _demote_timestamp_headings(body)
    groups = _split_paragraphs_even(body, n_chunks)
    return [
        Chunk(chunk_index=i + 1, expected_h2_title="", raw_text=g, needs_title=True)
        for i, g in enumerate(groups)
    ]


PURIFY_ASR_CHUNK_PROMPT_TEMPLATE = """你是中文电商培训讲义文稿的"净化"专家。

## 任务
对以下一份 ASR 转录段落做净化:
- **保留**:5 类核心资产(概念 / 案例 / 数据 / 逻辑 / 表格)+ 8 类实质内容
- **删除**:4 类噪声(纪律语 / 引导语 / 寒暄 / 口语填充词)+ 直播广告 7 类 + 直播间互动
- **重写**:不通顺句子,但**不删原文信息单元**(信息量守恒)

## 标题约束(必须遵守)
本块内容是 ASR 转写中的一个片段,**没有现成的章节标题**。
请为它生成 1 个实质章节标题(8–18 个汉字,陈述式短语,概括本块讲了什么):
- 禁止:时间戳 / 口语碎片(如"大家考虑一下""抢人")/ 疑问句 / 课堂框架词(课程、讲师、课堂、学员)/ "总结与行动建议"。
- 标题格式:`## 标题`(不带编号,编号由后续步骤统一处理)。
- 本块**只输出 1 个 H2**,不要输出其它章节。

## 章节数量约束
本块在整篇文档中应为第 {chunk_index}/{total_chunks} 个 H2。
不要输出任何前置/后置 H2(否则骨架错位)。

## 完整净化规约
参见 references/purification-prompt.md(本项目内置),其全部规则本块均需执行。

## 输入块(原始 ASR 转录,已去掉 ## 标记)
{chunk_text}

## 输出要求
- 完整 Markdown(不是 diff)
- H1 / frontmatter 不要输出(只输出 ## + 内容)
- 表格 / 列表 / 引用块保留
- 时间戳行 `[HH:MM:SS] xxx` 必须删除
- 行末口语填充词"对吧/是吧/嗯/啊"必须删除
- 不新增原块没有的句子、案例、数据

## 输出块(直接给完整 Markdown,不要解释)
"""


# LLM 净化 ---------------------------------------------------------

def purify_chunk(chunk: Chunk, model: str, total_chunks: int,
                 on_status=None) -> str:
    """调 LLM 对单个 chunk 做净化,带 retry 逻辑。

    Retry 触发:输出 H2 数 ≠ 1(LLM 经常违反"1 H2/chunk"规约)；
    ASR 模式（needs_title=True）下标题未通过 is_valid_generated_title 也触发 retry。
    重试 prompt 加强:加 "⚠️ 第 N 次调用:必须只输出 1 个 H2,标题文字 = {skeleton_h2}"
    """
    if chunk.needs_title:
        prompt = PURIFY_ASR_CHUNK_PROMPT_TEMPLATE.format(
            chunk_index=chunk.chunk_index,
            total_chunks=total_chunks,
            chunk_text=chunk.raw_text,
        )
    else:
        prompt = PURIFY_CHUNK_PROMPT_TEMPLATE.format(
            skeleton_h2=chunk.expected_h2_title,
            chunk_index=chunk.chunk_index,
            total_chunks=total_chunks,
            chunk_text=chunk.raw_text,
        )

    for attempt in range(1, 4):  # 最多 3 次(初 + 2 retry)
        chunk.retry_count = attempt
        response, status = safe_llm_call(
            prompt, model=model, on_status=on_status,
            max_retries=1,
            call_fn=lambda _p: call_vision(_p, [], model=model),
        )
        if status != "ok":
            log(f"[purify] chunk {chunk.chunk_index} 第 {attempt} 次 LLM status={status}")
            response = ""

        if not response or not response.strip():
            log(f"[purify] chunk {chunk.chunk_index} 第 {attempt} 次 LLM 返回空")
            continue

        cleaned = _strip_markdown_wrapper(response)
        # verify H2 count
        h2_count = len(re.findall(r'^##\s+', cleaned, re.MULTILINE))
        chunk.h2_actual_count = h2_count

        if h2_count == 1:
            if not chunk.needs_title:
                return cleaned
            title_m = re.search(r'^##\s+(.+?)\s*$', cleaned, re.MULTILINE)
            title = title_m.group(1).strip() if title_m else ""
            if is_valid_generated_title(title):
                chunk.generated_title = title
                return cleaned
            log(f"[purify] chunk {chunk.chunk_index} 第 {attempt} 次生成的标题不合规:{title!r}")
            prompt = _strengthen_prompt(prompt, attempt + 1, h2_count, bad_title=title)
            continue

        log(f"[purify] chunk {chunk.chunk_index} 第 {attempt} 次输出 H2={h2_count} ≠ 1,准备 retry")
        # 加强 prompt:加 ⚠️ 警告
        prompt = _strengthen_prompt(prompt, attempt + 1, h2_count)

    # 3 次都失败,降级兜底
    log(f"[purify] chunk {chunk.chunk_index} 3 次 LLM 均不合规,降级到骨架对齐")
    return _fallback_alignment(chunk)


def _strip_markdown_wrapper(text: str) -> str:
    """去 LLM 响应外层 ```markdown ... ``` 包装。"""
    m = re.search(r'^```(?:markdown)?\s*\n(.*?)\n```\s*$', text.strip(), re.DOTALL)
    return m.group(1) if m else text


def _strengthen_prompt(base_prompt: str, attempt: int, observed_h2: int,
                       bad_title: str | None = None) -> str:
    """retry 时在 prompt 末尾加警告。"""
    if bad_title is not None:
        warning = (f"\n\n⚠️ 第 {attempt} 次调用警告:上次生成的标题「{bad_title}」不合规。"
                   f"本次必须输出 1 个 8–18 字的陈述式实质标题(禁止时间戳/口语碎片/疑问句/"
                   f"课堂框架词/总结与行动建议),格式 `## 标题`,且只输出 1 个 H2。")
        return base_prompt + warning
    warning = (f"\n\n⚠️ 第 {attempt} 次调用警告:上次输出 {observed_h2} 个 H2,违反 1 H2/chunk 约束。"
               f"本次必须只输出 1 个 H2,标题文字完全等于上述期望。")
    return base_prompt + warning


def _fallback_alignment(chunk: Chunk) -> str:
    """LLM 兜底:直接用骨架 H2 替换 raw_text 中的第一个 H2 标题。"""
    expected = (chunk.expected_h2_title or "").strip()
    if not expected:
        # ASR 模式兜底：标题未知 ⇒ 确定性占位「第N部分」，正文去掉行首时间戳
        body_lines = []
        for line in chunk.raw_text.splitlines():
            m = _TS_HEADING_PREFIX_RE.match(line)
            body_lines.append(line[m.end():] if m else line)
        body = "\n".join(body_lines).strip()
        return f"## 第{chunk.chunk_index}部分\n\n{body}"
    # 在 raw_text 中找到第一个 ## 标题行
    lines = chunk.raw_text.splitlines(keepends=True)
    replaced = False
    new_lines: list[str] = []
    for line in lines:
        if not replaced and re.match(r'^##\s+', line):
            new_lines.append(f"## {expected}\n")
            replaced = True
        else:
            new_lines.append(line)
    # 兜底:如果原始没有 H2 标题,直接在开头加
    if not replaced:
        new_lines.insert(0, f"## {expected}\n")
    return ''.join(new_lines)


# 主流程 -----------------------------------------------------------

def purify_document(input_path: Path, output_path: Path,
                    skeleton_path: Path | None = None,
                    n_chunks: int = DEFAULT_N_CHUNKS,
                    model: str = DEFAULT_MODEL,
                    workers: int = 3,
                    dry_run: bool = False,
                    max_chars: int = DEFAULT_MAX_CHARS,
                    strict: bool = False,
                    verbose: bool = False) -> int:
    """主入口:读 input → 切 chunk → 并发调 LLM → 写 cleaned.md。

    v4.21 增强(A4):
      - max_chars:单 chunk 硬约束(默认 8000),超长直接 raise
      - strict:LLM 失败时写 ERROR 标记 + exit 2(默认 fail-soft 向后兼容)
    """
    if not input_path.exists():
        log(f"ERROR: 输入文件不存在:{input_path}")
        return 1

    assert max_chars > 0, f"max_chars 必须 > 0,当前 {max_chars}"

    content = read_file_safely(input_path)

    # 读 skeleton(若有)
    skeleton_h2: list[str] = []
    if skeleton_path and skeleton_path.exists():
        skeleton_h2 = extract_skeleton_h2(skeleton_path)
        log(f"[purify] 读 skeleton:{len(skeleton_h2)} 个 H2 from {skeleton_path.name}")
    else:
        log("[purify] skeleton 未指定,使用 input 中现有 H2 标题")

    # 切分
    if not skeleton_h2 and looks_like_asr_segment_headings(content):
        chunks = split_asr_chunks(content, n_chunks=n_chunks)
        log(f"[purify] 检测到 ASR 时间戳分段标题 ⇒ ASR 模式：忽略分段标题，"
            f"由 LLM 为每块生成实质标题；切分为 {len(chunks)} 个 chunk")
    else:
        chunks = split_into_chunks(content, skeleton_h2, n_chunks=n_chunks)
        log(f"[purify] 切分为 {len(chunks)} 个 chunk (n_chunks={n_chunks})")

    # A4 硬约束:任何单 chunk 不得超过 max_chars
    oversized = [c for c in chunks if len(c.raw_text) > max_chars]
    if oversized:
        msg = (f"[purify] FAIL: {len(oversized)} 个 chunk 超过 max_chars={max_chars};"
               f"最大 {max(len(c.raw_text) for c in oversized)} chars")
        log(msg)
        raise AssertionError(msg)

    if dry_run:
        log("[purify] dry-run,跳过 LLM")
        for c in chunks:
            exp = c.expected_h2_title[:40] if c.expected_h2_title else "(LLM 生成标题)"
            log(f"  [{c.chunk_index}] {len(c.raw_text)} chars, expected H2: {exp}")
        return 0

    # v4.21 C4:verbose 模式时,status 回调
    on_status = make_verbose_status_callback("purify") if verbose else None

    # 并发调 LLM
    cleaned_chunks: list[str] = [''] * len(chunks)
    failed_chunks: list[int] = []  # 记录 LLM 全部失败的 chunk 索引
    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_to_idx = {
            executor.submit(purify_chunk, c, model, len(chunks), on_status): i
            for i, c in enumerate(chunks)
        }
        for future in as_completed(future_to_idx):
            i = future_to_idx[future]
            try:
                result = future.result()
                chunk = chunks[i]
                if chunk.retry_count >= 3 and chunk.h2_actual_count != 1:
                    failed_chunks.append(i)
                cleaned_chunks[i] = result
            except Exception as e:
                log(f"[purify] chunk {i+1} 异常:{type(e).__name__}: {e};降级用骨架对齐")
                failed_chunks.append(i)
                cleaned_chunks[i] = _fallback_alignment(chunks[i])

    # A4 fail-loud:strict 模式 + 有失败 chunk → 写 ERROR 标记 + exit 2
    if failed_chunks:
        log(f"[purify] WARN: {len(failed_chunks)} 个 chunk LLM 全部失败:{[i+1 for i in failed_chunks]}")
        if strict:
            for i in failed_chunks:
                title = chunks[i].expected_h2_title or f"第{chunks[i].chunk_index}部分"
                cleaned_chunks[i] = (
                    f"## {title}\n\n"
                    f"> **ERROR**:LLM 净化失败(strict 模式)\n\n"
                    f"{chunks[i].raw_text}"
                )
        else:
            log("[purify] fail-soft 模式,降级用骨架对齐已写入")

    # 重组 cleaned.md(preamble + 所有 chunks)
    first_h2_match = _H2_RE.search(content)
    preamble = content[:first_h2_match.start()] if first_h2_match else ""
    output = preamble + '\n'.join(cleaned_chunks)
    if not output.endswith('\n'):
        output += '\n'

    # 写文件
    write_file_safely(output_path, output)
    log(f"[purify] DONE: {output_path}")

    if failed_chunks and strict:
        return 2
    return 0


# CLI -------------------------------------------------------------

def main() -> int:
    # v4.22 F4:用 make_standard_parser 统一 boilerplate(verbose/dry-run/workers)
    parser = make_standard_parser(
        'v4.4 hierarchical 净化(8 chunk + LLM + 骨架对齐 + retry + v4.21 MAX_CHARS + --strict)',
        add_dry_run=True,
        add_workers=True,
    )
    parser.add_argument('input', type=Path, help='输入 raw/transcript md 路径')
    parser.add_argument('-o', '--output', type=Path, required=True, help='输出 cleaned.md 路径')
    parser.add_argument('--skeleton', type=Path, help='skeleton.md 路径(可选,提供 H2 锚点)')
    parser.add_argument('--n-chunks', type=int, default=DEFAULT_N_CHUNKS,
                        help=f'目标 chunk 数(默认 {DEFAULT_N_CHUNKS})')
    parser.add_argument('--max-chars', type=int, default=DEFAULT_MAX_CHARS,
                        help=f'单 chunk 字符上限(默认 {DEFAULT_MAX_CHARS},超 raise)')
    parser.add_argument('--model', default=DEFAULT_MODEL, help='LLM 模型 ID')
    parser.add_argument('--strict', action='store_true',
                        help='fail-loud:LLM 失败时写 ERROR 标记到输出 + exit 2(默认 fail-soft)')
    args = parser.parse_args()

    return purify_document(
        args.input, args.output,
        skeleton_path=args.skeleton,
        n_chunks=args.n_chunks,
        model=args.model,
        workers=args.workers,
        dry_run=args.dry_run,
        max_chars=args.max_chars,
        strict=args.strict,
        verbose=args.verbose,
    )


if __name__ == '__main__':
    sys.exit(safe_main(main))
