#!/usr/bin/env python3
"""refine_stage.py — LLM 精炼阶段：把「口语化 / 罗嗦 / 长段落」的正文改写成可读长文。

两个模式
--------
`--mode chunk`（默认）
    按 H2 / H3 切块做**全量**改写：去口语填充词、提炼核心点、长段落拆成短段或列表、
    结论先行（段首 `**加粗主旨**`）、并列步骤用有序列表。
    H4 标题与表格是**受保护片段**：H4 必须逐字保留；表格整块抽出成 `[[TABLE_n]]` 占位符
    送出、回来原样贴回（保证表格逐字不变）。

`--mode long`
    只针对**仍然过长**的散文段落做定点压缩（第一轮全量改写之后通常只剩个位数）。
    段落、列表项、表格行分开计长度——表格行不参与（表格天然长）。

守恒校验（两种模式共有）
------------------------
1. 数值 token 集合：输入里每个数字都必须在输出出现；
2. 关键术语：业务词表命中项必须仍在；
3. 受保护标题集合与顺序必须逐字一致（chunk 模式校验 H4）；
4. 表格占位符必须全部还在（chunk 模式）；
5. 零课堂框架词 / 零口语填充词；
6. （long 模式）输出每一段不超过 `--limit` 字，且不得比原文长。

任一不过 → **带问题重试一次** → 仍不过 → **回退原文**（绝不静默丢信息）。

用法
----
    python refine_stage.py --mode chunk --src in.md --dst out.md --workers 6
    python refine_stage.py --mode long  --src in.md --dst out.md --limit 120

后端：走技能自带的 `_llm_vision.call_vision(prompt, [], model=...)`；
需要接别的后端时，先把 `_llm_vision.call_vision` 换掉再调用本脚本（见 SKILL.md「运行时差异」）。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _llm_vision import call_vision  # noqa: E402

NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
H_RE = re.compile(r"^#{1,6}\s")
TABLE_RE = re.compile(r"^\|")
LIST_RE = re.compile(r"^\s*(-|\d+\.)\s+")

DEFAULT_TERMS = [
    "全能调价", "人群资产", "溢价", "净成交", "达摩盘", "副链", "渗透率",
    "客单价", "复购", "A1", "A2", "A3", "拆链接", "年货节", "生意参谋",
    "引流比", "投产", "点击率", "GSV", "GMV", "ROI", "退款率", "百亿补贴",
    "秒杀", "主图", "爆款", "货盘", "看板", "预算", "叶子类目", "搜索词",
]
# 课堂框架词（硬禁）与口语填充词
BANNED = ["课程", "讲师", "讲课", "课堂", "授课", "同学们", "学员", "分享者", "答疑"]
ORAL = ["其实", "基本上", "就是说", "然后呢", "对吧", "你知道吗", "我跟你讲",
        "你看啊", "那么", "反正", "的话", "这个这个", "我们来看一下", "大家觉得",
        # 与 check_quality_gates.ORAL_EXTENDED 对齐（G22 门禁判红口径）
        "能理解吗", "我们来看", "刚才说过", "对不对", "是吧", "你会发现",
        "我举个例子", "说白了", "讲白了", "你们知道", "是不是这样", "怎么办呢"]
# 禁用词含子串判定（如「也就是说」含「就是说」、「那么明显」含「那么」），给模型明确的改写指引
ORAL_HINT = ("\n   （注意：子串同样违规——「也就是说/就是说」改为「即」；「那么」删除或改为「则/因此」；"
             "「…的话」改为「…时/若」；「说白了/讲白了」改为「即」；「你会发现」改为「可见」；"
             "「能理解吗」「刚才说过」删除或改为「前文已述」；「其实」「反正」「对吧」「是吧」删除）")

CHUNK_PROMPT = """你是一名中文长文编辑。下面是一份长文的正文（由语音转写整理而成），请在不丢失任何信息的前提下，做「精炼 + 去口语 + 结构化」改写。

【硬性要求（违反即视为不合格）】
1. 不得增加、删除任何事实、数值、术语、案例、结论、步骤。原文里的每一个数字、百分比、金额、时间、类目名、工具名、指标名都必须原样保留（不得换算单位，不得改写成另一个数）。
2. 不得添加原文没有的观点、案例、建议或评价。
3. 只输出改写后的正文。原文中的 `#### ` 四级标题必须**原样保留**：不得改写、不得删除、不得调整顺序，也不得把正文挪到别的标题下。除这些四级标题外，不要输出任何其它标题行（`#` / `##` / `###` 等），不要用代码块围栏，不要输出说明文字，不要输出 `<!-- -->` 注释。
4. 全文中文标点用全角（，。：；！？（）），不得出现半角逗号、句号、括号、问号（数字、小数、百分号、半角英文缩写除外）。
5. 不得出现「课程」「讲师」「讲课」「课堂」「授课」「同学们」「学员」「分享者」「答疑」等字样。
6. 不得出现口语填充词：{oral}。
7. 原文中的 `[[TABLE_n]]` 是表格占位符，必须原样保留在合适位置，不要解释它。

【改写要求】
1. **去口语**：删除语气词、口头禅、铺垫、重复表述、闲话；把「我觉得/你知道/大家」式叙述改成直接陈述。
2. **提炼核心点**：一个长段落如果承载了多个要点，拆成 1-3 个短段落；要点的核心结论用 `- ` 无序列表列出，每条是一个可独立成立的短句（20-40 字为宜）。列表前后不要加多余的引导语。
3. **结构化**：先给结论或判断，再给依据与做法；因果关系显式写成「因为……所以……」；并列步骤用有序列表 `1. 2. 3.`；必要时在段首用「**加粗短语**」标出该段主旨（每段最多一处）。
4. **精炼**：删除冗余修饰与重复表述，句子尽量短，但不得因此丢失信息点。
5. **保留人称**：原文的「我／我们」等第一人称可以保留（作者自述与团队视角属于内容本身）。
6. **段落长度**：普通段落 1-3 句；超过 {limit} 字的段落必须拆开或转为列表。
7. 输出体例：Markdown 正文，段落之间空一行，列表用 `- ` 或 `1. `，不要新建表格。
8. **成句与通顺**：每个句子必须主谓（或主谓宾）完整、语义通顺。发现缺主语、残句、名词化堆叠
   （错误例：「标准是在过去一年同时运营这 200 个品牌」「结果是在一个月内完成了目标的五倍」）、
   两句硬粘连时，必须改写为完整通顺的句子（数值、术语、事实仍须原样守恒）；
   原文是问答句改为陈述句时必须补出主体（我们 / 团队 / 该品牌）；不得为压缩而删去主语造成残句。

【原文】
{content}
"""

LONG_PROMPT = """你是一名中文长文编辑。下面是长文里一个仍然过长的段落（由语音转写整理而成），请在不丢失任何信息的前提下压缩它。

【硬性要求（违反即视为不合格）】
1. 不得增加、删除任何事实、数值、术语、案例、结论、步骤。原文里的每一个数字、百分比、金额、时间、类目名、工具名、指标名都必须原样保留（不得换算单位，不得改写成另一个数）。
2. 不得添加原文没有的观点、案例、建议或评价。
3. 只输出替换用的正文，不要输出任何标题行（`#` / `##` / `###` / `####`），不要代码块围栏，不要说明文字，不要 `<!-- -->` 注释。
4. 全文中文标点用全角（，。：；！？（）），不得出现半角逗号、句号、括号、问号（数字、小数、百分号、半角英文缩写除外）。
5. 不得出现「课程」「讲师」「讲课」「课堂」「授课」「同学们」「学员」「分享者」「答疑」等字样。
6. 不得出现口语填充词：{oral}。

【压缩要求】
1. **结论先行**：第一句直接给出该段的判断或做法，不要铺垫。
2. **拆段**：把一个长段落拆成 2-3 个短段落；并列要点改用 `- ` 无序列表（每条 20-40 字、独立成立）。
3. **去冗余**：删除重复表述、冗余修饰与铺垫，句子尽量短。
4. **保留人称**：原文的「我／我们」等第一人称可以保留。
5. **长度**：输出的**每一段**（列表按每一项算）都不超过 {limit} 字；总字数不得比原文长。
6. **保留加粗**：原文若在段首用 `**加粗短语**` 标出主旨，改写后必须保留同样的加粗。

【原文】
{content}
"""


def num_tokens(text: str) -> set[str]:
    return {m.group(0).replace(",", "") for m in NUM_RE.finditer(text)}


def strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:markdown|md)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)
    return text.strip()


def restore_bold(src: str, out: str) -> str:
    """机械还原：原文段首的 `**加粗主旨**` 若在输出里丢了加粗标记，补回去。

    这是格式守恒，不是文字判断。同时把重复/嵌套加粗收敛成单层。
    """
    out = re.sub(r"\*\*\*\*(.+?)\*\*\*\*", r"**\1**", out)
    out = re.sub(r"\*\*\*(.+?)\*\*\*", r"**\1**", out)
    m = re.match(r"^\s*\*\*(.+?)\*\*", src)
    if not m:
        return out
    key = m.group(1).strip()
    core = key.rstrip("。！？；，")
    for cand in (key, core):
        if cand and re.search(r"\*\*" + re.escape(cand) + r"\*\*", out):
            return out
    for cand in (key, core):
        if not cand or cand not in out:
            continue
        return re.sub(r"(?<!\*\*)(" + re.escape(cand) + r")(?!\*\*)", r"**\1**", out, count=1)
    return out


def extract_tables(lines: list[str]) -> tuple[list[str], list[str]]:
    """把连续的表格行抽成独立块，返回 (剩余行, 表格块列表)。"""
    out: list[str] = []
    tables: list[str] = []
    i = 0
    while i < len(lines):
        if TABLE_RE.match(lines[i].strip()):
            blk: list[str] = []
            while i < len(lines) and TABLE_RE.match(lines[i].strip()):
                blk.append(lines[i])
                i += 1
            tables.append("\n".join(blk))
            out.append(f"[[TABLE_{len(tables) - 1}]]")
        else:
            out.append(lines[i])
            i += 1
    return out, tables


def parse_doc(md: str) -> tuple[list[str], list[dict]]:
    lines = md.splitlines()
    pre: list[str] = []
    sections: list[dict] = []
    cur: dict | None = None
    for ln in lines:
        m = re.match(r"^(#{2,3})\s+(.*)$", ln)
        if m:
            cur = {"level": len(m.group(1)), "title": ln, "body": []}
            sections.append(cur)
            continue
        if cur is None:
            pre.append(ln)
        else:
            cur["body"].append(ln)
    return pre, sections


def build_chunks(pre: list[str], sections: list[dict]) -> list[dict]:
    chunks: list[dict] = []
    pre_txt = "\n".join(pre).strip()
    if pre_txt:
        chunks.append({"id": "c-pre", "kind": "pre", "sec": -1, "body": pre_txt,
                       "tables": [], "h4": []})
    for idx, sec in enumerate(sections):
        body_lines = sec["body"]
        if sec["level"] == 2:
            lead = "\n".join(body_lines).strip()
            if lead:
                chunks.append({"id": "c-h2-%d" % idx, "kind": "h2lead", "sec": idx,
                               "body": lead, "tables": [], "h4": []})
        else:
            h4 = [l for l in body_lines if H_RE.match(l)]
            text, tables = extract_tables(body_lines)
            body = "\n".join(text).strip()
            if body:
                chunks.append({"id": "c-h3-%d" % idx, "kind": "h3", "sec": idx,
                               "body": body, "tables": tables, "h4": h4})
    return chunks


def split_blocks(lines: list[str]) -> list[tuple]:
    """把 md 切成 (kind, start, end, text)，kind ∈ head/para/list/table/blank。"""
    blocks: list[tuple] = []
    buf: list[str] = []
    start = None

    def flush(end_i):
        nonlocal buf, start
        if buf:
            blocks.append(("para", start, end_i, "\n".join(buf)))
            buf, start = [], None

    for i, ln in enumerate(lines):
        if not ln.strip():
            flush(i - 1)
            blocks.append(("blank", i, i, ""))
            continue
        if H_RE.match(ln):
            flush(i - 1)
            blocks.append(("head", i, i, ln))
            continue
        if start is None:
            start = i
        buf.append(ln)
    flush(len(lines) - 1)
    out: list[tuple] = []
    for kind, s, e, t in blocks:
        if kind != "para":
            out.append((kind, s, e, t))
            continue
        ls = t.splitlines()
        if all(x.lstrip().startswith("|") for x in ls):
            out.append(("table", s, e, t))
        elif all(LIST_RE.match(x) for x in ls):
            out.append(("list", s, e, t))
        else:
            out.append(("para", s, e, t))
    return out


def validate_common(src: str, out: str, terms: list[str]) -> list[str]:
    problems: list[str] = []
    miss_num = sorted(n for n in num_tokens(src) if n not in num_tokens(out))
    if miss_num:
        problems.append("数值丢失：" + ",".join(miss_num[:8]))
    miss_term = [t for t in terms if t in src and t not in out]
    if miss_term:
        problems.append("术语丢失：" + ",".join(miss_term[:8]))
    bad = [w for w in BANNED + ORAL if w in out]
    if bad:
        msg = "出现禁用词：" + ",".join(sorted(set(bad))[:8])
        # 附带违规词所在原句片段，帮助模型定位改写位置
        snippets = []
        for w in sorted(set(bad))[:4]:
            idxs = [m.start() for m in re.finditer(re.escape(w), out)]
            segs = ["…" + out[max(0, i - 14):i + len(w) + 16].replace("\n", " ") + "…"
                    for i in idxs[:6]]
            snippets.append("%s×%d：%s" % (w, len(idxs), "、".join(segs)))
        if snippets:
            msg += "；位置：" + " | ".join(snippets)
        problems.append(msg)
    return problems


_RESIDUAL_PATTERNS = (
    re.compile(
        r"(?:^|[。！？；\n])\s*(?:标准|结果|原因|问题|答案|目标|结论|依据|方法|逻辑|前提|核心|关键|本质|基础|判断|原则)"
        r"(?:就)?是(?:在|对|把|将|由|从)"
    ),
    re.compile(r"(?:^|[。！？；\n])\s*(?:其|这|那)(?:就)?是(?:在|对|把|将|由|从)"),
)


def residual_fluency_flags(text: str) -> list[str]:
    """v5.7 高精度缺主语/残句启发式：仅用于回填重试提示，不作为硬门禁。"""
    t = str(text or "")
    flags: list[str] = []
    for rx in _RESIDUAL_PATTERNS:
        for m in rx.finditer(t):
            seg = t[m.start():m.start() + 42].replace("\n", " ").strip()
            flags.append(seg)
    return flags[:4]


def validate_chunk(chunk: dict, out: str, terms: list[str]) -> list[str]:
    problems = validate_common(chunk["body"], out, terms)
    out_h4 = [l for l in out.splitlines() if H_RE.match(l)]
    if out_h4 != chunk["h4"]:
        problems.append("H4 标题被改动（%d→%d）" % (len(chunk["h4"]), len(out_h4)))
    for i in range(len(chunk["tables"])):
        if ("[[TABLE_%d]]" % i) not in out:
            problems.append("表格占位符 TABLE_%d 丢失" % i)
    return problems


def validate_long(src: str, out: str, terms: list[str], limit: int) -> list[str]:
    problems = validate_common(src, out, terms)
    if any(H_RE.match(l) for l in out.splitlines()):
        problems.append("输出里出现了标题行")
    if re.match(r"^\s*\*\*(.+?)\*\*", src) and "**" not in out:
        problems.append("原文段首的加粗主旨丢失")
    if len(out.strip()) > len(src.strip()):
        problems.append("输出比原文更长（%d > %d）" % (len(out.strip()), len(src.strip())))
    for seg in [x for x in out.split("\n\n") if x.strip()]:
        items = seg.splitlines()
        if all(LIST_RE.match(x) for x in items):
            lens = [len(x.strip()) for x in items]
        else:
            lens = [len(seg.strip())]
        over = [n for n in lens if n > limit]
        if over:
            problems.append("仍有超过 %d 字的段落/列表项：%s" % (limit, over[:5]))
            break
    return problems


def put_tables_back(out: str, tables: list[str]) -> str:
    for i, t in enumerate(tables):
        out = out.replace("[[TABLE_%d]]" % i, t)
    return out


def strip_stray_headings(out: str, keep: list[str]) -> tuple[str, list[str]]:
    kept, dropped = [], []
    for l in out.splitlines():
        if H_RE.match(l) and l not in keep:
            dropped.append(l)
            continue
        kept.append(l)
    return "\n".join(kept), dropped


def load_terms(path: str | None) -> list[str]:
    terms = list(DEFAULT_TERMS)
    if path:
        extra = Path(path).read_text(encoding="utf-8")
        for line in extra.splitlines():
            w = line.strip()
            if w and not w.startswith("#") and w not in terms:
                terms.append(w)
    return terms


def ask(prompt: str, model: str, problems: list[str], max_tokens: int) -> str:
    if problems:
        prompt += ("\n\n【上一次输出没通过校验，问题在这里，请修正后重新输出全文】\n"
                   + "\n".join(problems))
    return strip_fences(call_vision(prompt, [], model=model))


def run_chunk(chunk: dict, model: str, terms: list[str], limit: int) -> dict:
    t0 = time.time()
    rec = {"id": chunk["id"], "kind": chunk["kind"], "status": "ok", "notes": [],
           "in_chars": len(chunk["body"]), "out_chars": 0, "elapsed": 0.0,
           "attempts": 0, "text": ""}
    if not chunk["body"].strip():
        rec["status"] = "empty"
        return rec
    problems: list[str] = []
    for attempt in (1, 2, 3):
        try:
            prompt = CHUNK_PROMPT.replace("{content}", chunk["body"]) \
                .replace("{oral}", "、".join(ORAL) + ORAL_HINT).replace("{limit}", str(limit))
            out = ask(prompt, model, problems, 8000)
        except Exception as exc:
            rec["status"] = "error"
            rec["notes"].append("LLM 调用失败：%s" % str(exc)[:200])
            rec["elapsed"] = round(time.time() - t0, 1)
            rec["text"] = put_tables_back(chunk["body"], chunk["tables"])
            return rec
        out, dropped = strip_stray_headings(out, chunk["h4"])
        if dropped:
            rec["notes"].append("剔除模型多写的标题 %d 行" % len(dropped))
        problems = validate_chunk(chunk, out, terms)
        rec["attempts"] = attempt
        soft = [] if problems else residual_fluency_flags(out)
        if not problems and (not soft or attempt >= 3):
            if soft:
                rec["notes"].append("通顺提醒（未强制）：疑似残句：" + " | ".join(soft)[:120])
            rec["out_chars"] = len(out)
            rec["elapsed"] = round(time.time() - t0, 1)
            rec["text"] = put_tables_back(out, chunk["tables"])
            return rec
        msgs = list(problems)
        if soft:
            msgs.append("疑似缺主语/残句，请改写为完整主谓句：" + " | ".join(soft))
        problems = msgs
        rec["notes"].append("第 %d 次未过：%s" % (attempt, "；".join(msgs)))
    rec["status"] = "fallback"
    rec["out_chars"] = len(chunk["body"])
    rec["elapsed"] = round(time.time() - t0, 1)
    rec["notes"].append("最终回退为原文")
    rec["text"] = chunk["body"]
    return rec


def run_long(idx: int, text: str, model: str, terms: list[str], limit: int) -> dict:
    t0 = time.time()
    rec = {"idx": idx, "status": "ok", "notes": [], "in_chars": len(text),
           "out_chars": 0, "elapsed": 0.0, "attempts": 0, "text": text}
    problems: list[str] = []
    for attempt in (1, 2, 3):
        try:
            prompt = LONG_PROMPT.replace("{content}", text) \
                .replace("{oral}", "、".join(ORAL) + ORAL_HINT).replace("{limit}", str(limit))
            out = ask(prompt, model, problems, 4000)
        except Exception as exc:
            rec["status"] = "error"
            rec["notes"].append("LLM 调用失败：%s" % str(exc)[:200])
            rec["elapsed"] = round(time.time() - t0, 1)
            return rec
        out = restore_bold(text, out)
        problems = validate_long(text, out, terms, limit)
        rec["attempts"] = attempt
        if not problems:
            rec["out_chars"] = len(out)
            rec["elapsed"] = round(time.time() - t0, 1)
            rec["text"] = out
            return rec
        rec["notes"].append("第 %d 次未过：%s" % (attempt, "；".join(problems)))
    rec["status"] = "fallback"
    rec["out_chars"] = len(text)
    rec["elapsed"] = round(time.time() - t0, 1)
    rec["notes"].append("最终回退为原文")
    rec["text"] = text
    # LLM 未能过校验：改用按句末标点边界的确定性拆分（不改文字）
    parts = _split_sentences_to_limit(text, limit)
    if parts:
        rec["status"] = "ok"
        rec["notes"][-1] = "LLM 未过，改用句子边界拆分（不改文字）"
        rec["text"] = parts
    return rec


def assemble(pre: list[str], sections: list[dict], by_id: dict[str, dict]) -> str:
    out: list[str] = [l for l in pre if l.strip()]
    if out:
        out.append("")
    for idx, sec in enumerate(sections):
        out.append(sec["title"])
        key = "c-h2-%d" % idx if sec["level"] == 2 else "c-h3-%d" % idx
        rec = by_id.get(key)
        if rec and rec.get("text"):
            out.append(rec["text"])
        else:
            out.append("\n".join(sec["body"]).strip())
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def _is_prose_lines(lines: list[str]) -> bool:
    first = lines[0].strip() if lines else ""
    if not first:
        return False
    if first.startswith(("#", "|", ">", "```", "~~~", "<figure", "<div",
                         "<table", "<img", "![", "<!--")):
        return False
    if re.match(r"^\[\[[A-Za-z_]+_\d+\]\]$", first):
        return False
    if LIST_RE.match(first):
        return False
    return True


def _md_blocks(lines: list[str]) -> list[list[str]]:
    out: list[list[str]] = []
    cur: list[str] = []
    for ln in lines:
        if not ln.strip():
            if cur:
                out.append(cur)
                cur = []
        else:
            cur.append(ln)
    if cur:
        out.append(cur)
    return out


HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def merge_overflow_prose(text: str, max_prose: int = 8, max_chars: int = 1200,
                         max_para: int = 120) -> tuple[str, list[str]]:
    """S3 精炼会拆段，可能让某个叶子节散文段超过 G21 上限。

    这里对超限的叶子节，把相邻的短散文段两两合并（只合并换行，不改任何文字），
    合并后段落长度不超过 max_para；直到散文段 ≤ max_prose。返回 (新文本, 说明列表)。
    """
    lines = text.splitlines()
    heads: list[tuple[int, int, str]] = []  # (行号0基, 级别, 标题)
    in_fence = False
    for i, ln in enumerate(lines):
        st = ln.strip()
        if st.startswith("```") or st.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEAD_RE.match(ln)
        if m:
            heads.append((i, len(m.group(1)), m.group(2).strip()))

    # 找出叶子节：标题之后到下一个同级/更高级标题之间没有更深标题
    ranges: list[tuple[int, int, int, str]] = []  # (body_s, body_e, level, title)
    for pos, (li, lv, title) in enumerate(heads):
        if lv < 2 or lv > 4:
            continue
        end = len(lines)
        leaf = True
        for lj, lvj, _t in heads[pos + 1:]:
            if lvj <= lv:
                end = lj
                break
            if lvj > lv:
                leaf = False
        if leaf:
            ranges.append((li + 1, end, lv, title))

    notes: list[str] = []
    # 逆序处理，避免行号漂移
    for bs, be, lv, title in sorted(ranges, key=lambda x: -x[0]):
        body = lines[bs:be]
        blocks = _md_blocks(body)
        prose_idx = [i for i, b in enumerate(blocks) if _is_prose_lines(b)]
        chars = len(re.sub(r"\s+", "", "\n".join(body)))
        if len(prose_idx) <= max_prose and chars <= max_chars:
            continue
        before = len(prose_idx)
        merged_pairs = 0
        while len(prose_idx) > max_prose:
            best = None
            for a, b in zip(prose_idx, prose_idx[1:]):
                if b != a + 1:
                    continue
                t1 = "\n".join(blocks[a]).strip()
                t2 = "\n".join(blocks[b]).strip()
                merged = t1 + t2
                if len(merged) <= max_para and (best is None or len(merged) < best[0]):
                    best = (len(merged), a, b, merged)
            if best is None:
                break
            _ln, a, b, merged = best
            blocks[a] = [merged]
            del blocks[b]
            blocks_out: list[list[str]] = []
            # 重组：块之间补空行
            new_body: list[str] = []
            for k, blk in enumerate(blocks):
                if k:
                    new_body.append("")
                new_body.extend(blk)
            body = new_body
            merged_pairs += 1
            blocks = _md_blocks(body)
            prose_idx = [i for i, bb in enumerate(blocks) if _is_prose_lines(bb)]
        if merged_pairs:
            lines[bs:be] = body
            notes.append("L%d H%d %s：合并 %d 对相邻短段落（散文段 %d→%d，未改文字）"
                         % (bs, lv, title[:24], merged_pairs, before, len(prose_idx)))
    new_text = "\n".join(lines)
    if text.endswith("\n") and not new_text.endswith("\n"):
        new_text += "\n"
    return new_text, notes


def _split_sentences_to_limit(text: str, limit: int) -> str:
    """把一段超长正文按句末标点边界拆成多段（不改文字），每段 ≤ limit；做不到返回空串。"""
    s = text.strip()
    sents = [x.strip() for x in re.split(r"(?<=[。！？；!?;])", s) if x.strip()]
    if len(sents) < 2:
        return ""
    parts: list[str] = []
    cur = ""
    for sen in sents:
        if len(sen) > limit:
            return ""
        if cur and len(cur) + len(sen) > limit:
            parts.append(cur)
            cur = sen
        else:
            cur += sen
    if cur:
        parts.append(cur)
    if len(parts) < 2:
        return ""
    return "\n\n".join(parts)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["chunk", "long"], default="chunk")
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    ap.add_argument("--report", default="")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--model", default=os.environ.get("LDP_LLM_MODEL", ""))
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--terms-file", default="")
    args = ap.parse_args(argv)

    terms = load_terms(args.terms_file)
    src_path, dst_path = Path(args.src), Path(args.dst)
    md = src_path.read_text(encoding="utf-8")
    t0 = time.time()

    if args.mode == "chunk":
        pre, sections = parse_doc(md)
        chunks = build_chunks(pre, sections)
        print("[refine] 源 %d 字符 / %d 块" % (len(md), len(chunks)), flush=True)
        by_id: dict[str, dict] = {}
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(run_chunk, c, args.model, terms, args.limit): c for c in chunks}
            for fu in as_completed(futs):
                c = futs[fu]
                try:
                    rec = fu.result()
                except Exception as exc:
                    rec = {"id": c["id"], "kind": c["kind"], "status": "error",
                           "notes": ["异常：%s" % str(exc)[:200]], "in_chars": len(c["body"]),
                           "out_chars": 0, "elapsed": 0.0, "attempts": 0,
                           "text": put_tables_back(c["body"], c["tables"])}
                by_id[rec["id"]] = rec
                print("[refine] %-10s %-8s in=%-6d out=%-6d %5.1fs %s" % (
                    rec["id"], rec["status"], rec["in_chars"], rec["out_chars"],
                    rec["elapsed"], "；".join(rec["notes"])[:140]), flush=True)
        new_md = assemble(pre, sections, by_id)
        ok = sum(1 for r in by_id.values() if r["status"] == "ok")
        fb = sum(1 for r in by_id.values() if r["status"] == "fallback")
        er = sum(1 for r in by_id.values() if r["status"] == "error")
        rows = [(r["id"], r["status"], r["in_chars"], r["out_chars"], r["notes"]) for r in by_id.values()]
    else:
        lines = md.splitlines()
        blocks = split_blocks(lines)
        targets = []
        in_fm = False
        for (kind, s, e, t) in blocks:
            if kind == "blank":
                continue
            if s == 0 and t.strip() == "---":
                in_fm = True
                continue
            if in_fm:
                if t.strip() == "---":
                    in_fm = False
                continue
            if kind == "para" and len(t.strip()) > args.limit:
                targets.append((s, e, t))
        print("[refine] 源 %d 字符 / 超 %d 字的散文段落 %d 处"
              % (len(md), args.limit, len(targets)), flush=True)
        recs: dict[int, dict] = {}
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(run_long, i, t, args.model, terms, args.limit): i
                    for i, (s, e, t) in enumerate(targets)}
            for fu in as_completed(futs):
                i = futs[fu]
                try:
                    rec = fu.result()
                except Exception as exc:
                    rec = {"idx": i, "status": "error", "notes": ["异常：%s" % str(exc)[:200]],
                           "in_chars": len(targets[i][2]), "out_chars": 0, "elapsed": 0.0,
                           "attempts": 0, "text": targets[i][2]}
                recs[i] = rec
                print("[refine] #%-3d %-8s in=%-5d out=%-5d %5.1fs %s" % (
                    i, rec["status"], rec["in_chars"], rec["out_chars"],
                    rec["elapsed"], "；".join(rec["notes"])[:140]), flush=True)
        new_lines = list(lines)
        for i, (s, e, t) in enumerate(targets):
            rec = recs.get(i)
            if rec and rec["status"] == "ok":
                new_lines[s:e + 1] = rec["text"].splitlines()
        new_md = "\n".join(new_lines).rstrip() + "\n"
        ok = sum(1 for r in recs.values() if r["status"] == "ok")
        fb = sum(1 for r in recs.values() if r["status"] == "fallback")
        er = sum(1 for r in recs.values() if r["status"] == "error")
        rows = [("#%d" % i, recs[i]["status"], recs[i]["in_chars"], recs[i]["out_chars"],
                 recs[i]["notes"]) for i in sorted(recs)]

    new_md, merge_notes = merge_overflow_prose(new_md)
    if merge_notes:
        for n in merge_notes:
            print("[refine] 段数修复 %s" % n, flush=True)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    dst_path.write_text(new_md, encoding="utf-8", newline="\n")
    print("[refine] DONE ok=%d fallback=%d error=%d 用时 %.1fs"
          % (ok, fb, er, time.time() - t0), flush=True)

    if args.report:
        rl = ["# refine 报告（LLM 精炼）", "",
              "- 模式：%s" % args.mode, "- 源：`%s`" % src_path, "- 产物：`%s`" % dst_path,
              "- 模型：`%s`" % (args.model or "默认"),
              "- 结果：ok=%d / fallback=%d / error=%d" % (ok, fb, er),
              "", "## 段数修复（G21：合并相邻短段落，不改文字）"]
        if merge_notes:
            rl.extend("- " + n for n in merge_notes)
        else:
            rl.append("- 无（无叶子节超出散文段/字数上限）")
        rl.extend(["", "## 逐块明细", "", "| 块 | 状态 | 输入 | 输出 | 说明 |", "|---|---|---|---|---|"])
        for (rid, st, ic, oc, notes) in rows:
            rl.append("| %s | %s | %d | %d | %s |" % (
                rid, st, ic, oc, ("；".join(notes) or "校验通过").replace("|", "/")[:180]))
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text("\n".join(rl) + "\n", encoding="utf-8", newline="\n")
        print("[refine] 报告 %s" % args.report, flush=True)
    return 0 if er == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
