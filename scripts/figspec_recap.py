#!/usr/bin/env python3
"""figspec_recap.py — 九段模板 recap 生成器：一次产出 recap.md + recap_spec.json

用法（经 _llm_step.py 运行）：
    python _llm_step.py figspec_recap.py <src_md> <recap_md> <recap_spec.json>

设计（对齐 references/recap-spec.md §2 / §9 与 check_recap R1–R12、check_summary_schema S1–S6）：
  * recap 骨架：kicker（首行 `> 文字`，≤12 字）/ 唯一 H1 / lede / chips / PART（`## PART A · …`）/
    module（`### …`，≥3，每个 module 都有非空正文 + `> [!quote]` 逐字引述 + 可选 `> [!insight]`）。
  * 不写 `<!-- fold -->`：折叠会把整个 module 包进 <details>，九段门禁的「收束块必须位于
    最后两个顶层块」会判 MISSING（`content_blocks` 只看顶层元素）。
  * 结构顺序（S3）：module1 挂 流程 / module2 挂 账本铭牌 / 最后一个 module 挂 分支卡；
    最后 module 的 `> [!insight]` 收束 ⇒ 流程图在指标卡与分支之前、分支图在洞察与收束之前、
    结构图元分属 ≥3 个 module。
  * 每个 module 至少 1 图（R9）；中间 module 追加第二张图时锚到一句**原文逐字句**（正文段，
    `--replace` 会用它替换该句），其余图锚到 `### module 标题`（一图一锚点行）。
  * 每张图的 `source` 同时 ∈ 原长文（R3）与 recap.md（R12）：标题锚定的图用该 module 的
    `> [!quote]` 原句；正文句锚定的图用那句正文原句。
  * 分支卡：cards.title 必须是 source 的逐字子串（S5）。
  * 生成后脚本内**自校验**（渲染 + audit_figures 零命中 + 可见文字逐字 + 分支卡 S5），
    不合格带反馈重试，仍不行走**保持原族的确定性兜底**（流程 / 账本铭牌 / 分支卡保证 S1–S5 结构）。

图元子生成逻辑（LLM / JSON 解析 / 自校验 / 兜底）复用 `figspec_long.py`。
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:  # 宿主运行时的注入层（仅 _llm_step.py 启动时存在）
    import _llm_step  # noqa: E402,F401
except Exception:  # pragma: no cover
    _llm_step = None
import figspec_long as G  # noqa: E402
from recap_style_policy import (  # noqa: E402
    cliche_prompt_hint,
    is_cliche,
)

FORBIDDEN = G.FORBIDDEN_WORDS
SEP = G.SEP


def clean_line(s: str) -> str:
    """单行化 + 去 markdown 标记。"""
    s = G.one_line(s)
    s = re.sub(r"[*`#>]+", "", s).strip()
    return s


def has_forbidden(s: str) -> bool:
    return any(w in s for w in FORBIDDEN)


# ---------------------------------------------------------------------------
# 模块分组
# ---------------------------------------------------------------------------

def group_h2(h2s: list[dict], m: int) -> list[list[dict]]:
    """把 H2 章节按体量均衡切成 m 组（连续）。"""
    n = len(h2s)
    weights = [max(1, len(s["body"])) for s in h2s]
    total = sum(weights)
    groups: list[list[dict]] = []
    cur: list[dict] = []
    acc = 0
    gi = 0
    for idx, s in enumerate(h2s):
        cur.append(s)
        acc += weights[idx]
        left = n - (idx + 1)
        need_after = m - (gi + 1)
        target = total * (gi + 1) / m
        if gi < m - 1 and acc >= target and left >= need_after:
            groups.append(cur)
            cur = []
            gi += 1
    if cur:
        groups.append(cur)
    while len(groups) < m:
        gi_max = max(range(len(groups)), key=lambda i: len(groups[i]))
        g = groups[gi_max]
        if len(g) < 2:
            break
        mid = len(g) // 2
        groups[gi_max:gi_max + 1] = [g[:mid], g[mid:]]
    return groups


# ---------------------------------------------------------------------------
# ① 骨架头部 / 分区名 / 模块名（1 次 LLM，失败走确定性兜底）
# ---------------------------------------------------------------------------

PLAN_PROMPT = """你在为一份中文长文设计「概括版（recap）」的骨架头部与标题。

规则：
- KICKER：场景/分类标签，1–12 个汉字（如「实战纪要」「方法复盘」）。
- HERO：全文标题，12–24 字，概括全文主题。
- LEDE：导语，1–2 句，总字数 ≤110 字，说清这篇讲什么、核心结论是什么。
- CHIPS：3–5 个关键词，用 ` | ` 分隔。
- 固定输出 {n_part} 个 PART 名（PART1..PART{n_part}），每个 4–16 字。
- 固定输出 {m} 个 MODULE 名（MODULE1..MODULE{m}），每个 4–16 字，依次对应下面的分组。
- 全部输出不得出现「课程 / 讲师 / 学员 / 课堂 / 授课 / 同学们 / 分享者」等词。
- 不要使用任何 Markdown 标记（#、*、`、>），每项一行。

严格按下列格式输出（不要解释）：
KICKER: ……
HERO: ……
LEDE: ……
CHIPS: A | B | C
PART1: ……
MODULE1: ……

分组大纲：
{outline}
"""


def fallback_plan(groups: list[list[dict]], n_parts: int) -> dict:
    mods = []
    for gi, g in enumerate(groups):
        title = re.sub(r"^[\d.、\s]+", "", g[0]["title"]).strip() or ("第%d部分要点" % (gi + 1))
        title = clean_line(title)[:16]
        mods.append(title or ("第%d部分要点" % (gi + 1)))
    # 去重
    seen: dict[str, int] = {}
    for i, t in enumerate(mods):
        if t in seen:
            seen[t] += 1
            mods[i] = (t[:12] + "要点") if (t[:12] + "要点") not in seen else t[:10] + "进阶"
        seen[mods[i]] = 1
    part_names = ["工具与操作", "策略与执行", "推广与复盘"]
    return {
        "kicker": "实战纪要",
        "hero": "AI 自动化操作与低价引流实战纪要",
        "lede": "全文梳理了自动化工具落地、页面点击与低价引流的完整链路，并给出可执行的复盘要点。",
        "chips": ["自动化工具", "页面点击", "低价引流", "全站推广"],
        "parts": part_names[:n_parts],
        "modules": mods,
    }


def build_plan(groups: list[list[dict]], src_md: str, n_parts: int) -> dict:
    m = len(groups)
    outline_lines = []
    for gi, g in enumerate(groups):
        titles = " / ".join(s["title"] for s in g)
        brief_src = "\n".join(s["body"] for s in g)
        brief = clean_line(brief_src)[:180]
        outline_lines.append("第%d组：%s\n  摘录：%s" % (gi + 1, titles, brief))
    prompt = PLAN_PROMPT.format(n_part=n_parts, m=m, outline="\n".join(outline_lines))
    plan = {"kicker": "", "hero": "", "lede": "", "chips": [], "parts": [], "modules": []}
    try:
        raw = G.llm(prompt)
    except Exception as e:  # noqa: BLE001
        print("[recap] plan LLM 失败：%s" % str(e)[:120], file=sys.stderr)
        raw = ""
    for ln in (raw or "").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        m_kick = re.match(r"^KICKER[:：]\s*(.+)$", ln)
        m_hero = re.match(r"^HERO[:：]\s*(.+)$", ln)
        m_lede = re.match(r"^LEDE[:：]\s*(.+)$", ln)
        m_chips = re.match(r"^CHIPS[:：]\s*(.+)$", ln)
        m_part = re.match(r"^PART(\d+)[:：]\s*(.+)$", ln)
        m_mod = re.match(r"^MODULE(\d+)[:：]\s*(.+)$", ln)
        if m_kick:
            plan["kicker"] = clean_line(m_kick.group(1))
        elif m_hero:
            plan["hero"] = clean_line(m_hero.group(1))
        elif m_lede:
            plan["lede"] = clean_line(m_lede.group(1))
        elif m_chips:
            plan["chips"] = [clean_line(c) for c in re.split(r"[|｜]", m_chips.group(1)) if clean_line(c)]
        elif m_part:
            plan["parts"].append(clean_line(m_part.group(2)))
        elif m_mod:
            plan["modules"].append((int(m_mod.group(1)), clean_line(m_mod.group(2))))
    fb = fallback_plan(groups, n_parts)
    # 校验 & 回填
    kick = plan["kicker"] if (1 <= len(plan["kicker"]) <= 12 and not has_forbidden(plan["kicker"])) else fb["kicker"]
    hero = plan["hero"] if (len(plan["hero"]) >= 6 and not has_forbidden(plan["hero"])) else fb["hero"]
    lede = plan["lede"] if (len(plan["lede"]) >= 8 and not has_forbidden(plan["lede"])) else fb["lede"]
    if len(lede) > 120:
        cut = lede[:120]
        for k in range(len(cut) - 1, 60, -1):
            if cut[k] in "。！？":
                cut = cut[:k + 1]
                break
        lede = cut
    chips = [c for c in (plan["chips"] or []) if 1 <= len(c) <= 10 and not has_forbidden(c)][:5]
    if len(chips) < 3:
        chips = fb["chips"]
    parts = [p for p in plan["parts"] if 2 <= len(p) <= 18 and not has_forbidden(p)]
    while len(parts) < n_parts:
        parts.append(fb["parts"][len(parts) % len(fb["parts"])])
    parts = parts[:n_parts]
    mod_map = {idx: t for idx, t in plan["modules"]}
    mods: list[str] = []
    used: set[str] = set()
    for i in range(m):
        t = mod_map.get(i + 1, "")
        if not (2 <= len(t) <= 18) or has_forbidden(t) or t in used:
            t = ""
            # 用兜底标题，若冲突再加后缀
            cand = fb["modules"][i]
            if cand in used:
                cand = (cand[:12] + "%d" % (i + 1))
            t = cand
            if not t or t in used:
                t = "要点回顾%d" % (i + 1)
        used.add(t)
        mods.append(t)
    # 去重兜底后再次确保唯一
    final_mods = []
    seen2: set[str] = set()
    for i, t in enumerate(mods):
        base = t
        k = 2
        while t in seen2:
            t = (base[:12] + "之%d" % k)
            k += 1
        seen2.add(t)
        final_mods.append(t)
    return {"kicker": kick, "hero": hero, "lede": lede, "chips": chips,
            "parts": parts, "modules": final_mods}


# ---------------------------------------------------------------------------
# ② 每个 module 的摘述与洞察（并行 LLM，失败走确定性兜底）
# ---------------------------------------------------------------------------

MOD_PROMPT = """请为下面这一节写「概括版（recap）」的正文摘要与一句洞察。

要求：
1. 只输出两行，格式严格：
摘要：<2 句以内的中文摘要，≤110 字，单行，不用列表、不用 Markdown 标记>
洞察：<一句话洞察，≤50 字，单行>
2. 不得出现「课程 / 讲师 / 学员 / 课堂 / 授课 / 同学们 / 分享者」等词。
3. 摘要要具体（保留关键数字与方法名），不要空话。
4. **不得用套话**：{cliche_hint}
   洞察必须是一个**新的判断或可执行动作**（含具体对象、数字或条件），
   不得改写摘要里的句子，不得复述引述块原句，不得写「便于理解 / 抓住要点 / 落到执行 / 梳理原文」这类空转句。
5. 洞察若与摘要或引述内容重复，宁可只写摘要（洞察留空由调用方处理），也不要重复一遍。

模块标题：{title}
原文：
---
{body}
---
"""


def parse_mod_summary(raw: str, title: str) -> tuple[str, str]:
    summary = insight = ""
    for ln in (raw or "").splitlines():
        ln = ln.strip()
        m1 = re.match(r"^(?:摘要|概要|正文)[:：]\s*(.+)$", ln)
        m2 = re.match(r"^(?:洞察|一句话洞察|启示)[:：]\s*(.+)$", ln)
        if m1 and not summary:
            summary = clean_line(m1.group(1))
        elif m2 and not insight:
            insight = clean_line(m2.group(1))
    if not summary or len(summary) < 8 or has_forbidden(summary) or summary.startswith(("#", ">", "-", "*")):
        # 兜底也不能是套话：只回标题本身的最小事实句，不写「梳理了原文…」这类空话
        summary = "本节要点：%s。" % title
    if len(summary) > 140:
        summary = summary[:140]
    if not insight or has_forbidden(insight) or len(insight) > 70 or is_cliche(insight):
        # 洞察兜底 = 空（调用方按需省略），而不是再补一句套话
        insight = ""
    return summary, insight


def write_mod_summary(title: str, body: str) -> tuple[str, str]:
    prompt = MOD_PROMPT.format(title=title, body=body[:4500], cliche_hint=cliche_prompt_hint())
    try:
        raw = G.llm(prompt)
    except Exception as e:  # noqa: BLE001
        print("[recap] module 摘要 LLM 失败（%s）：%s" % (title[:10], str(e)[:100]), file=sys.stderr)
        raw = ""
    summary, insight = parse_mod_summary(raw, title)
    # 摘要缺失 / 命中套话 / 只剩「本节要点：<标题>」这种结构性占位
    # ⇒ 用原文里第一句带事实的句子兜底（不是「梳理了原文…」这类空话）
    if is_cliche(summary) or len(summary) < 8 or summary == "本节要点：%s。" % title:
        fallback = first_concrete_sentence(body)
        summary = fallback or summary
    return summary, insight


def first_concrete_sentence(body: str) -> str:
    """从正文里取第一句「有事实」的句子（优先带数字/方法名），截到 110 字。

    兜底文案必须是**内容型**的 —— 直接复述原文的一句话，
    而不是「本节围绕…梳理了…」「抓住…的要点，是…的关键一步」这类空转套话。
    """
    cands = G.prose_lines(body, body) or []
    best = ""
    for s in cands:
        s = s.strip()
        if len(s) < 8:
            continue
        has_fact = bool(re.search(r"\d", s)) or any(
            k in s for k in ("先", "再", "把", "用", "按", "根据", "取决于", "控制在")
        )
        if has_fact:
            best = s
            break
    if not best and cands:
        best = cands[0].strip()
    return best[:110]


# ---------------------------------------------------------------------------
# ③ 原句挑选
# ---------------------------------------------------------------------------

def pick_quote_line(body: str, origin: str, used: set[str], hint: str) -> str:
    cands = [s for s in G.prose_lines(body, origin) if s not in used]
    if not cands:
        cands = G.prose_lines(body, origin)
    if not cands:
        return G.pick_source_line(body, origin)

    def score(s: str) -> tuple:
        end_ok = 1 if s[-1] in G.END_PUNCT else 0
        commas = sum(s.count(c) for c in "，；：")
        digits = len(re.findall(r"\d", s))
        seq = 1 if re.search(r"先|再|然后|最后|第一|第二|步骤|首先|接着", s) else 0
        ln_ok = 1 if 16 <= len(s) <= 70 else 0
        if hint == "流程":
            bonus = seq + (1 if commas >= 1 else 0)
        elif hint == "账本铭牌":
            bonus = 2 if 0 < digits <= 5 else (1 if digits else 0)
        elif hint == "分支卡":
            bonus = 2 * min(commas, 2)
        else:
            bonus = min(commas, 2)
        return (end_ok, bonus, ln_ok, -abs(len(s) - 40))

    cands.sort(key=score, reverse=True)
    return cands[0]


def pick_anchor_sentence(body: str, origin: str, used: set[str]) -> str:
    cands = [s for s in G.prose_lines(body, origin) if s not in used]
    if not cands:
        return ""
    cands.sort(key=lambda s: (1 if s[-1] in G.END_PUNCT else 0, 1 if 14 <= len(s) <= 70 else 0, -abs(len(s) - 40)),
               reverse=True)
    return cands[0]


# ---------------------------------------------------------------------------
# ④ 图元编排（族分配 / 顺序）
# ---------------------------------------------------------------------------

def plan_figures(n: int) -> list[tuple[int, str, str]]:
    """返回 [(module_idx, family, mode)]；mode: heading（锚 module 标题）| anchor（锚正文句）。"""
    plan: list[tuple[int, str, str]] = []
    if n >= 1:
        plan.append((0, "流程", "heading"))
    if n >= 2:
        plan.append((1, "账本铭牌", "heading"))
    if n >= 3:
        plan.append((n - 1, "分支卡", "heading"))
    mid_pool = ["并置对比", "关系机制", "卡片矩阵", "情境卡", "对照", "时间线"]
    for i in range(n):
        if i in (0, 1, n - 1):
            continue
        fam = mid_pool.pop(0) if mid_pool else "叙事块"
        plan.append((i, fam, "heading"))
    used = {f for _, f, _ in plan}
    extra_pool = ["卡片矩阵", "对照", "情境卡", "并置对比", "叙事块", "时间线"]
    if n >= 5:
        for i in (2, 3):
            if i < n - 1:
                fam = next((f for f in extra_pool if f not in used), None)
                if fam:
                    used.add(fam)
                    plan.append((i, fam, "anchor"))
    plan.sort(key=lambda x: (x[0], 0 if x[2] == "heading" else 1))
    return plan


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main() -> int:
    if len(sys.argv) < 4:
        raise SystemExit("usage: _recap_gen_v52.py <src_md> <recap_md> <recap_spec.json>")
    src = Path(sys.argv[1])
    out_md = Path(sys.argv[2])
    out_spec = Path(sys.argv[3])
    origin = src.read_text(encoding="utf-8")
    secs = G.parse_sections(origin)
    h2s = [s for s in secs if s["level"] == 2]
    if len(h2s) < 3:
        # 没有足够 H2 时退用 H3 作为分组单元（仍需 ≥3 个 module）
        alt = [s for s in secs if s["level"] == 3]
        if len(alt) < 3:
            raise SystemExit("源文可分组章节不足 3 个，无法生成九段 recap")
        h2s = alt
    m = min(6, max(3, len(h2s)))
    groups = group_h2(h2s, m)
    m = len(groups)
    n_parts = 1 if m <= 2 else (2 if m <= 4 else 3)
    n_parts = min(n_parts, m)
    workers = int(os.environ.get("LDP_WORKERS", "4"))

    plan = build_plan(groups, origin, n_parts)
    print("[recap v5.2] modules=%d parts=%d kicker=%s hero=%s" % (
        m, n_parts, plan["kicker"], plan["hero"]), flush=True)

    # 每个 module 的正文合并 / 原句挑选
    mods: list[dict] = []
    used_lines: set[str] = set()
    fig_plan = plan_figures(m)
    by_mod_fams: dict[int, list[str]] = {}
    for mi, fam, mode in fig_plan:
        by_mod_fams.setdefault(mi, []).append(fam)
    for i, grp in enumerate(groups):
        body = "\n".join(s["body"] for s in grp)
        fams = by_mod_fams.get(i, [])
        hint = fams[0] if fams else "叙事块"
        quote = pick_quote_line(body, origin, used_lines, hint)
        if quote:
            used_lines.add(quote)
        anchor_sentence = ""
        if "anchor" in [mode for mi, _, mode in fig_plan if mi == i]:
            anchor_sentence = pick_anchor_sentence(body, origin, used_lines | {quote})
            if anchor_sentence:
                used_lines.add(anchor_sentence)
        mods.append({
            "idx": i, "sections": grp, "body": body, "title": plan["modules"][i],
            "quote": quote, "anchor_sentence": anchor_sentence,
        })

    # 摘要 + 洞察（并行）
    def sum_job(md_: dict):
        s, ins = write_mod_summary(md_["title"], md_["body"])
        return md_["idx"], s, ins

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, s, ins in ex.map(sum_job, mods):
            mods[idx]["summary"] = s
            mods[idx]["insight"] = ins

    # 组装 recap.md
    letters = "ABCDEFGH"
    lines: list[str] = ["> " + plan["kicker"], "", "# " + plan["hero"], "", plan["lede"], ""]
    if plan["chips"]:
        lines.append("<!-- chips: %s -->" % " | ".join(plan["chips"]))
        lines.append("")
    per_part = math.ceil(m / float(n_parts))
    for pi in range(n_parts):
        part_mods = mods[pi * per_part:(pi + 1) * per_part]
        if not part_mods:
            continue
        lines.append("## PART %s · %s" % (letters[pi % len(letters)], plan["parts"][pi]))
        lines.append("")
        for md_ in part_mods:
            lines.append("### " + md_["title"])
            lines.append("")
            lines.append(md_["summary"])
            lines.append("")
            if md_["anchor_sentence"]:
                lines.append(md_["anchor_sentence"])
                lines.append("")
            lines.append("> [!quote] " + md_["quote"])
            lines.append("")
            # 洞察为空 ⇒ 整个块不写（避免产出空的 > [!insight] 块占位、也避免再补套话）
            if md_["insight"]:
                lines.append("> [!insight] " + md_["insight"])
                lines.append("")
    recap_md = "\n".join(lines).strip() + "\n"
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(recap_md, encoding="utf-8", newline="\n")

    # 骨架 md 里可用的锚点集合（标题 / 正文行，去 #）
    md_anchors = {ln.strip().lstrip("#").strip() for ln in recap_md.splitlines() if ln.strip()}

    # 生成图元（并行）
    used_designs: dict[str, set[str]] = {}
    jobs = []
    for k, (mi, fam, mode) in enumerate(fig_plan):
        mod = mods[mi]
        if mode == "anchor":
            if not mod["anchor_sentence"]:
                print("[recap] module%d 无可用正文锚点句，跳过额外图 (%s)" % (mi + 1, fam))
                continue
            anchor = mod["anchor_sentence"]
            fixed_source = mod["anchor_sentence"]
        else:
            anchor = mod["title"]
            fixed_source = mod["quote"]
        if not fixed_source or anchor not in md_anchors:
            print("[recap] module%d 锚点/溯源缺失，跳过图 (%s)" % (mi + 1, fam))
            continue
        design = G.pick_design(fam, used_designs.setdefault(fam, set()))
        shape = f"{fam}{SEP}{design}"
        extra = ""
        if fam == "分支卡":
            extra = ("\n8. 本图 source 固定为：%s\n   cards 每张的 title 必须从这句 source 里逐字截取"
                     "（原文连续子串，不要改写、不要加字）。" % fixed_source)
        else:
            extra = "\n8. 本图 source 固定为这句原文：%s" % fixed_source
        jobs.append({
            "k": k, "mi": mi, "family": fam, "anchor": anchor, "body": mod["body"],
            "fixed_source": fixed_source, "shape": shape, "extra": extra,
        })

    def gen_job(job):
        item = G.gen_one(
            job["family"], job["anchor"], job["body"], origin, job["k"], job["shape"],
            fixed_source=job["fixed_source"], must_in_md=recap_md,
            check_branch=True, heads=md_anchors, extra_rules=job["extra"],
        )
        return job, item

    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(gen_job, jobs))

    figs: list[dict] = []
    covered_mods: set[int] = set()
    for job, item in results:
        if item is not None:
            figs.append(item)
            covered_mods.add(job["mi"])
            continue
        # 兜底：保持原族（流程 / 账本铭牌 / 分支卡 保证结构类别不丢）
        fb = G.fallback_item(job["family"], job["anchor"], job["body"], origin, job["k"],
                             job["shape"], source=job["fixed_source"])
        if fb is None:
            used = used_designs.setdefault("叙事块", set())
            shp = "叙事块%s%s" % (SEP, G.pick_design("叙事块", used))
            fb = G.fallback_item("叙事块", job["anchor"], job["body"], origin, job["k"],
                                 shp, source=job["fixed_source"])
        if fb is not None:
            errs = G.validate_item(fb, origin, heads=md_anchors, must_in_md=recap_md,
                                   check_branch_in_source=True)
            if errs:
                print("[recap] 兜底仍不合格(%s): %s" % (job["family"], " | ".join(errs)[:200]),
                      file=sys.stderr)
                fb = None
        if fb is None:
            print("[recap] 丢弃图元 module%d %s" % (job["mi"] + 1, job["family"]), file=sys.stderr)
            continue
        print("[recap] 兜底: module%d %s -> %s" % (job["mi"] + 1, job["family"], fb["type"]))
        figs.append(fb)
        covered_mods.add(job["mi"])

    # R9 兜底：某 module 万一一张图都没有 ⇒ 在 module 标题上补一张确定性叙事块
    for i, mod in enumerate(mods):
        if i in covered_mods:
            continue
        used = used_designs.setdefault("叙事块", set())
        shp = "叙事块%s%s" % (SEP, G.pick_design("叙事块", used))
        fb = G.fallback_item("叙事块", mod["title"], mod["body"], origin, len(figs),
                             shp, source=mod["quote"])
        if fb and not G.validate_item(fb, origin, heads=md_anchors, must_in_md=recap_md):
            figs.append(fb)
            covered_mods.add(i)
            print("[recap] R9 兜底: module%d 补叙事块" % (i + 1))

    # 排序（按锚点在 recap.md 的行号）并重排 id
    line_of = {}
    for ln_i, ln in enumerate(recap_md.splitlines()):
        key = ln.strip().lstrip("#").strip()
        line_of.setdefault(key, ln_i)
    figs.sort(key=lambda f: line_of.get(f["anchor"], 10 ** 6))
    for k, f in enumerate(figs):
        f["id"] = "rc-%02d" % (k + 1)

    # 最终自检（结构顺序 / 占比 / id / 锚点）
    total = len(figs)
    dist = Counter(f["type"] for f in figs)
    problems = []
    if total > 20:
        problems.append("图元数 %d > 20" % total)
    if total and any(c / total > 0.6 for c in dist.values()):
        problems.append("单一族占比 > 60%%：%s" % dict(dist))
    ids = [f["id"] for f in figs]
    if len(set(ids)) != len(ids):
        problems.append("id 重复")
    flow_pos = [line_of.get(f["anchor"], -1) for f in figs if f["type"] in ("流程", "步骤卡", "闭环流程")]
    ledger_pos = [line_of.get(f["anchor"], -1) for f in figs if f["type"] == "账本铭牌"]
    branch_pos = [line_of.get(f["anchor"], -1) for f in figs if f["type"] == "分支卡"]
    if flow_pos and (ledger_pos or branch_pos):
        if max(flow_pos) >= min(ledger_pos + branch_pos):
            problems.append("流程族图元未在账本铭牌/分支卡之前（S3）")
    # 收束块 = 最后一个 module 末尾的 > [!insight]，锚点行号必然小于它（分支图在 module 标题行）
    last_mod_line = line_of.get(mods[-1]["title"], 10 ** 6)
    if branch_pos and max(branch_pos) > last_mod_line + 2:
        problems.append("分支卡锚点异常（S3）")

    out_spec.parent.mkdir(parents=True, exist_ok=True)
    out_spec.write_text(json.dumps({"figures": figs}, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
    print("[recap v5.2] recap.md=%d B, figures=%d, 族分布=%s" % (
        len(recap_md.encode("utf-8")), total, dict(dist)))
    if problems:
        for p in problems:
            print("[recap][WARN] " + p, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
