#!/usr/bin/env python3
"""group_headings.py — 全文版 S2：长正文分组小标题（拆分 + intro + 重编号）。

背景：全文版长正文里，单个 H4（或无 H4 的 H3 / 无 H3 的 H2 叶节）常塞进
20+ 段连续转写正文，没有观点型小标题。精炼阶段（refine_stage chunk）的守恒
校验禁止新增标题，所以**分组必须在精炼之前做**。

做法：
1. 扫描叶子小节（H4，或无 H4 的 H3，或无 H3 的 H2）；
2. 触发条件：连续散文段 > 6 或正文 > 900 字；
   其中「不达标」叶子（散文段 > 8 或正文 > 1200 字，对齐 G21 门禁）为 Phase A
   必处理；其余仅触发的为 Phase B，有空余容量才处理，否则跳过并记明「H4 护栏」；
3. 每个叶子用贪心分段算出最少需要 k 组（每组散文段 ≤ 8、正文 ≤ 1200 字），
   让 LLM 按「正好 k 组」切分并给每组起观点型标题（8–18 字、禁数字/框架词/口语词），
   可选一句 intro；LLM 输出不合规最多重试 3 次并把拒绝原因回填 prompt；
   LLM 切点若越过段落/字数上限，用 DP 在以原切点为优先的前提下重排切点；
4. 落盘方式（严格「只增不改」）：
   - H4 叶：原 H4 保留为第 1 组，后续组补同级 H4 兄弟标题；
   - H3 叶：保留 H3，每组补一个 H4 子标题；
   - H2 叶：保留 H2，每组补一个 H3 子标题；若 H3 预算不足则降级为
     「1 个包裹 H3 + 每组一个 H4」；
5. 守恒校验：原正文行逐字保留（插入式），数值 token 集合、列表项数、表格行数
   与术语集合不变；intro 不合格时丢弃 intro 而不是放弃分组；
6. 密度护栏：单 H3 下 H4 ≤ H4_PER_H3_MAX(10)；Phase A 的 H4 扩容超出时，
   按顺序切成连续段并拆出新的兄弟 H3（新 H3 由 LLM 起标题并写 intro）；
   H3 总量预算 max(20, 原文长度//3000)；
7. 最后用本地重编号把 H2→`N.`、H3→`N.M`、H4→`N.M.Z` 统一重排（N1 通过）。

对外 API（测试直接用）：
    split_blocks / is_prose_block / count_prose / collect_leaves
    find_candidates / build_prompt / parse_group_plan / validate_title
    apply_plan / verify_conservation / renumber_headings_text
    group_document / render_report / main

CLI:
    python scripts/group_headings.py <src.md> <dst.md> [--report r.md]
        [--workers 4] [--model ...] [--terms-file ...] [--limit N]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # pragma: no cover
    pass

sys.path.insert(0, str(Path(__file__).parent))

from heading_numbering import check_numbering, strip_heading_number  # noqa: E402

try:
    from _llm_vision import call_vision  # noqa: E402
except Exception:  # pragma: no cover - 测试未装依赖时允许注入 llm_fn
    def call_vision(prompt, image_paths=None, model=None):  # type: ignore
        raise RuntimeError("_llm_vision.call_vision 不可用")


# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

TRIGGER_PROSE = 6          # 连续散文段触发阈值
TRIGGER_CHARS = 900        # 正文非空白字符触发阈值
G21_MAX_PROSE = 8          # 与 check_quality_gates.G21_MAX_PROSE_PARAS 一致
G21_MAX_CHARS = 1200       # 与 check_quality_gates.G21_MAX_SECTION_CHARS 一致

MIN_GROUPS = 2
TITLE_MIN = 8
TITLE_MAX = 18
INTRO_MAX_CHARS = 80
INTRO_MIN_CHARS = 6
MAX_ATTEMPTS = 3

# 与 verify_all.py 保持一致（改一处必须同步另一处）
H4_PER_H3_MAX = 10
H3_PER_H2_MAX = 18
H3_TOTAL_BASE = 20
H3_CHARS_PER_HEADING = 3000

MAX_GROUPS = H4_PER_H3_MAX  # 单节最多切 10 组（再多必撞 H4 护栏）

_HEADING_RE = re.compile(r"^(#{2,4})\s+(.*?)\s*$")
_ANY_HEADING_RE = re.compile(r"^(#{1,6})\s+")
NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.、)])\s+")
TABLE_RE = re.compile(r"^\s*\|")
FORBIDDEN_TITLE_RE = re.compile(
    r"第一部分|第二部分|第三部分|第四部分|下面|接下来|首先|其次|最后|"
    r"我们来看|本节|这一节|总结一下|综上所述|本部分"
)
# 口语词：标题/intro 里出现即拒绝（与 check_quality_gates 的 G22 词表同源）
ORAL_TERMS = [
    "其实", "基本上", "就是说", "然后呢", "对吧", "你知道吗", "我跟你讲", "你看啊",
    "那么", "反正", "的话", "这个这个", "我们来看一下", "大家觉得",
    "能理解吗", "我们来看", "刚才说过", "对不对", "是吧", "你会发现",
    "我举个例子", "说白了", "讲白了", "你们知道", "是不是这样", "怎么办呢",
]


# ---------------------------------------------------------------------------
# 解析：块 / 叶子节
# ---------------------------------------------------------------------------

def split_blocks(lines: list[str]) -> list[tuple[int, int]]:
    """把正文行按空行切成块，返回每个块的 ``(start, end)``（end 不含，body 内下标）。"""
    blocks: list[tuple[int, int]] = []
    start = -1
    for i, ln in enumerate(lines):
        if ln.strip():
            if start < 0:
                start = i
        else:
            if start >= 0:
                blocks.append((start, i))
                start = -1
    if start >= 0:
        blocks.append((start, len(lines)))
    return blocks


def is_prose_block(lines: list[str]) -> bool:
    """块是否属于散文段（非标题/表格/列表/引用/图元/代码/HTML）。"""
    if not lines:
        return False
    first = lines[0].strip()
    if not first:
        return False
    if first.startswith(("#", "|", ">", "```", "~~~", "<figure", "<div",
                         "<table", "<img", "![", "<!--")):
        return False
    if LIST_RE.match(first):
        return False
    return True


def count_prose(blocks: list[tuple[int, int]], body: list[str]) -> int:
    return sum(1 for s, e in blocks if is_prose_block(body[s:e]))


def _iter_headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """返回 ``[(line_idx, level, title)]``（H2–H4，跳过代码围栏）。"""
    out: list[tuple[int, int, str]] = []
    in_fence = False
    for i, line in enumerate(lines):
        st = line.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = _HEADING_RE.match(line)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def collect_leaves(text: str) -> list[dict]:
    """切出叶子小节（H2/H3/H4 中下一标题层级不更深的节点）。"""
    lines = str(text).splitlines()
    heads = _iter_headings(lines)
    nodes: list[dict] = []
    for k, (idx, level, title) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        next_level = heads[k + 1][1] if k + 1 < len(heads) else 0
        if next_level > level:
            continue  # 有下级标题 ⇒ 非叶子
        body = lines[idx + 1:end]
        blocks = split_blocks(body)
        prose = count_prose(blocks, body)
        chars = len(re.sub(r"\s+", "", "\n".join(body)))
        parent_h3 = None
        for j in range(k - 1, -1, -1):
            if heads[j][1] == 3:
                parent_h3 = heads[j][0]
                break
            if heads[j][1] == 2:
                break
        nodes.append({
            "heading_idx": idx,
            "level": level,
            "raw_title": title,
            "title": title,
            "clean_title": strip_heading_number(title),
            "body_start": idx + 1,
            "body_end": end,
            "body_lines": body,
            "blocks": blocks,
            "prose_count": prose,
            "chars": chars,
            "parent_h3_idx": parent_h3,
            "lineno": idx + 1,
        })
    return nodes


def find_candidates(text: str, prose_thr: int = TRIGGER_PROSE,
                    char_thr: int = TRIGGER_CHARS) -> list[dict]:
    return [n for n in collect_leaves(text)
            if n["prose_count"] > prose_thr or n["chars"] > char_thr]


# ---------------------------------------------------------------------------
# 段落/字数预算：块权重、贪心最少组数、切点重排
# ---------------------------------------------------------------------------

def _block_weights(node: dict) -> list[tuple[bool, int]]:
    """每个块返回 ``(是否散文, 非空白字数)``。"""
    body = node["body_lines"]
    out: list[tuple[bool, int]] = []
    for s, e in node["blocks"]:
        seg = body[s:e]
        out.append((is_prose_block(seg), len(re.sub(r"\s+", "", "\n".join(seg)))))
    return out


def _limits_ok(weights: list[tuple[bool, int]], a: int, b: int) -> bool:
    prose = sum(1 for isp, _ in weights[a:b] if isp)
    chars = sum(c for _, c in weights[a:b])
    return prose <= G21_MAX_PROSE and chars <= G21_MAX_CHARS


def _greedy_kmin(weights: list[tuple[bool, int]]) -> int:
    """满足每组「散文段 ≤ 8 且字数 ≤ 1200」的最少组数；单块超字数返回 -1。"""
    if not weights:
        return 0
    for _isp, c in weights:
        if c > G21_MAX_CHARS:
            return -1
    groups = 1
    ps = cs = 0
    for isp, c in weights:
        p2 = ps + (1 if isp else 0)
        c2 = cs + c
        if p2 > G21_MAX_PROSE or c2 > G21_MAX_CHARS:
            groups += 1
            ps, cs = (1 if isp else 0), c
        else:
            ps, cs = p2, c2
    return groups


def _rebalance_plan(weights: list[tuple[bool, int]],
                    plan: list[dict]) -> tuple[str, list[dict] | None]:
    """校验并（必要时）重排切点，使每组满足段落/字数上限。

    返回 ``(status, new_plan)``：
    - ``("ok", None)``：原切点已满足；
    - ``("infeasible", None)``：k 组内放不下；
    - ``("rebalanced", new_plan)``：保持组数与标题顺序，仅移动切点。
    """
    n = len(weights)
    k = len(plan)
    prev = 0
    ok = True
    for g in plan:
        if not _limits_ok(weights, prev, g["end"]):
            ok = False
            break
        prev = g["end"]
    if ok:
        return "ok", None
    if k < 1 or n < k:
        return "infeasible", None
    llm_bounds = {g["end"] for g in plan[:-1]}
    total = sum(c for _, c in weights)
    target = total / max(1, k)
    inf = float("inf")
    dp = [[inf] * (k + 1) for _ in range(n + 1)]
    back = [[-1] * (k + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for j in range(1, k + 1):
        for i in range(1, n + 1):
            best = inf
            bi = -1
            for p in range(j - 1, i):
                if dp[p][j - 1] == inf:
                    continue
                if not _limits_ok(weights, p, i):
                    continue
                seg_chars = sum(c for _, c in weights[p:i])
                cost = dp[p][j - 1] + (seg_chars - target) ** 2
                if i < n and i not in llm_bounds:
                    cost += 1e9
                if cost < best:
                    best = cost
                    bi = p
            dp[i][j] = best
            back[i][j] = bi
    if dp[n][k] == inf:
        return "infeasible", None
    ends: list[int] = []
    i, j = n, k
    while j > 0:
        ends.append(i)
        i = back[i][j]
        j -= 1
    ends.reverse()
    starts = [1] + [e + 1 for e in ends[:-1]]
    new_plan: list[dict] = []
    for idx, (st, en) in enumerate(zip(starts, ends)):
        src = plan[idx]
        new_plan.append({
            "start": st,
            "end": en,
            "title": src["title"],
            "intro": src.get("intro", ""),
        })
    return "rebalanced", new_plan


def _deterministic_bounds(weights: list[tuple[bool, int]], k: int) -> list[dict] | None:
    """按段落/字数上限做「均匀 + DP 重排」的确定性切点（1-based start/end）。"""
    n = len(weights)
    if k < 1 or n < k:
        return None
    base: list[dict] = []
    prev = 0
    for i in range(1, k + 1):
        end = min(n, max(prev + 1, round(n * i / k)))
        base.append({"start": prev + 1, "end": end, "title": "t", "intro": ""})
        prev = end
    base[-1]["end"] = n
    for g in base:
        if g["end"] < g["start"]:
            return None
    st, np = _rebalance_plan(weights, base)
    if st == "infeasible":
        return None
    plan = np if (st == "rebalanced" and np) else base
    return [{"start": g["start"], "end": g["end"]} for g in plan]


# ---------------------------------------------------------------------------
# LLM prompt / 解析 / 校验
# ---------------------------------------------------------------------------

GROUP_PROMPT = """你是中文电商课程讲义的编辑。下面是一个小节（{level_desc}）的正文，按空行分成 {n} 个段落块（编号 1..{n}）。
请按语义把它切成正好 {k} 个逻辑组，并为每组起一个「观点型」小标题：
- 标题 8–18 个汉字，必须是明确的观点/结论（例：「成本上涨时优先保利润而非保规模」），不是话题词；
- 禁止出现任何数字；禁止「第一部分」「下面我们看」「首先」「接下来」「本节」「综上所述」这类框架词；禁止口语词（其实/就是说/对吧/那么/反正/的话/我们来看 等）；
- 各组必须连续覆盖全部段落块：第一组 start=1，下一组 start = 上一组 end + 1，最后一组 end={n}；
- 每组可选一句 intro（≤60 字、不含数字、不出现口语词、只复述本组主旨、不引入新事实）；
- 分组要尽量均匀，并控制每组散文段不超过 8 段、字数不超过 1200 字。
只输出 JSON，不要解释：
{{"groups":[{{"start":1,"end":3,"title":"...","intro":"..."}}]}}
{feedback}
小节标题：{title}
段落块：
{blocks}
"""

SPLIT_PROMPT = """你是中文电商课程讲义的编辑。需要为一个新拆出的「节」起标题，并写一句引言。
要求：
- title：8–18 个汉字，观点型标题（例：「成本上涨时优先保利润而非保规模」），禁止数字、禁止「第一部分」「下面」「首先」「接下来」「本节」「综上所述」等框架词、禁止口语词；
- intro：一句引言（6–60 字，不含数字、不出现口语词、不引入新事实，只概述该节主旨）；
只输出 JSON，不要解释：
{{"title":"...","intro":"..."}}
{feedback}
上级标题：{parent}
该节包含的小标题：
{children}
内容摘录：
{excerpt}
"""


def build_prompt(node: dict, k: int | None = None, feedback: str = "") -> str:
    body = node["body_lines"]
    parts: list[str] = []
    for i, (s, e) in enumerate(node["blocks"], start=1):
        chunk = "\n".join(body[s:e]).strip()
        if len(chunk) > 500:
            chunk = chunk[:500] + "…"
        parts.append(f"[{i}] {chunk}")
    level_desc = {2: "章 H2", 3: "节 H3", 4: "小节 H4"}.get(node["level"], f"H{node['level']}")
    if k is None:
        k = MIN_GROUPS
    return GROUP_PROMPT.format(
        level_desc=level_desc,
        n=len(node["blocks"]),
        k=k,
        feedback=feedback,
        title=node.get("clean_title") or node["title"],
        blocks="\n\n".join(parts),
    )


def _has_oral(text: str) -> bool:
    return any(w in (text or "") for w in ORAL_TERMS)


def validate_title(title: str) -> str:
    """返回错误原因（空串 = 通过）。"""
    t = (title or "").strip()
    if not t:
        return "标题为空"
    if "\n" in t or "#" in t or "|" in t:
        return "标题含非法字符"
    if len(t) < TITLE_MIN:
        return f"标题过短({len(t)}<{TITLE_MIN})"
    if len(t) > TITLE_MAX:
        return f"标题过长({len(t)}>{TITLE_MAX})"
    if re.search(r"\d", t):
        return "标题含数字"
    if FORBIDDEN_TITLE_RE.search(t):
        return "标题含框架词"
    if _has_oral(t):
        return "标题含口语词"
    return ""


def _strip_json_fence(raw: str) -> str:
    t = (raw or "").strip()
    t = re.sub(r"^```(?:json)?\s*", "", t)
    t = re.sub(r"\s*```$", "", t).strip()
    if not t.startswith("{"):
        s, e = t.find("{"), t.rfind("}")
        if s < 0 or e <= s:
            raise ValueError("响应里没有 JSON 对象")
        t = t[s:e + 1]
    return t


def parse_group_plan(raw: str, node: dict, expected_groups: int | None = None,
                     max_groups: int | None = None) -> list[dict]:
    """解析并校验 LLM 分组结果；不合法直接抛 ValueError（由调用方重试/记跳过）。"""
    data = json.loads(_strip_json_fence(raw))
    if not isinstance(data, dict):
        raise ValueError("JSON 顶层不是对象")
    groups = data.get("groups")
    if not isinstance(groups, list):
        raise ValueError("缺少 groups 数组")
    n = len(node["blocks"])
    if n < 2:
        raise ValueError(f"段落块不足({n})")
    hi = max_groups if max_groups is not None else MAX_GROUPS
    if not (MIN_GROUPS <= len(groups) <= hi):
        raise ValueError(f"分组数 {len(groups)} 不在 {MIN_GROUPS}–{hi}")
    if expected_groups is not None and len(groups) != expected_groups:
        raise ValueError(f"分组数 {len(groups)} 不等于要求的分组数 {expected_groups}")

    plan: list[dict] = []
    expect = 1
    for i, g in enumerate(groups):
        if not isinstance(g, dict):
            raise ValueError(f"第 {i + 1} 组不是对象")
        try:
            st = int(g.get("start"))
            en = int(g.get("end"))
        except Exception as exc:
            raise ValueError(f"第 {i + 1} 组 start/end 非整数") from exc
        if st != expect:
            raise ValueError(f"第 {i + 1} 组起点不连续: 期望 {expect}，实为 {st}")
        if en < st:
            raise ValueError(f"第 {i + 1} 组 end<start")
        if en > n:
            raise ValueError(f"第 {i + 1} 组 end 越界: {en}>{n}")
        title = str(g.get("title") or "").strip()
        err = validate_title(title)
        if err:
            raise ValueError(f"第 {i + 1} 组{err}: {title!r}")
        plan.append({
            "start": st,
            "end": en,
            "title": title,
            "intro": str(g.get("intro") or "").strip(),
        })
        expect = en + 1
    if expect != n + 1:
        raise ValueError(f"分组未覆盖全部段落块: 覆盖到 {expect - 1}/{n}")
    return plan


def intro_problem(intro: str, body_text: str, terms: list[str] | None = None) -> str:
    """intro 校验（返回问题原因，空串 = 可用）。"""
    if "\n" in intro or "#" in intro:
        return "含换行/标题符号"
    if re.search(r"\d", intro):
        return "含数字"
    if len(intro) < INTRO_MIN_CHARS:
        return "过短"
    if len(intro) > INTRO_MAX_CHARS:
        return "超长"
    if _has_oral(intro):
        return "含口语词"
    if terms:
        missing = [t for t in terms if t and t in intro and t not in body_text]
        if missing:
            return f"引入新术语 {'/'.join(missing[:3])}"
    return ""


# ---------------------------------------------------------------------------
# LLM 调用（带重试 + 拒绝原因回填）
# ---------------------------------------------------------------------------

TITLES_PROMPT = """你是中文电商课程讲义的编辑。下面一个{level_desc}的正文已由脚本切成正好 {k} 个连续段落组（组间互不重叠、覆盖全部内容），请只为每一组起「观点型」小标题并可选一句 intro：
- 标题 8–18 个汉字，必须是明确的观点/结论，不是话题词；
- 禁止数字、禁止「第一部分」「下面我们看」「首先」「接下来」「本节」「综上所述」等框架词、禁止口语词；
- intro ≤60 字、不含数字、不出现口语词、只复述本组主旨；
- 输出 groups 数组必须恰好 {k} 项，顺序与下面各组一致。
只输出 JSON，不要解释：
{{"groups":[{{"title":"...","intro":"..."}}]}}
{feedback}
小节标题：{title}
各组内容：
{segments}
"""


def _call_group_titles(fn, node: dict, segs: list[dict], model,
                       max_attempts: int = MAX_ATTEMPTS) -> dict:
    """切点已由脚本确定性给出，只让 LLM 起各组标题与 intro。"""
    body = node["body_lines"]
    blocks = node["blocks"]
    level_desc = {2: "章 H2", 3: "节 H3", 4: "小节 H4"}.get(node["level"], f"H{node['level']}")
    parts: list[str] = []
    for i, sg in enumerate(segs, start=1):
        s = blocks[sg["start"] - 1][0]
        e = blocks[sg["end"] - 1][1]
        chunk = "\n".join(body[s:e]).strip()
        if len(chunk) > 300:
            chunk = chunk[:300] + "…"
        parts.append(f"[组{i}] 段落块 {sg['start']}-{sg['end']}：\n{chunk}")
    feedback = ""
    last_err = ""
    for _ in range(max_attempts):
        prompt = TITLES_PROMPT.format(
            level_desc=level_desc, k=len(segs), feedback=feedback,
            title=node.get("clean_title") or node["title"],
            segments="\n\n".join(parts),
        )
        try:
            raw = fn(prompt, [], model=model)
            data = json.loads(_strip_json_fence(raw))
            gs = data.get("groups") if isinstance(data, dict) else None
            if not isinstance(gs, list) or len(gs) != len(segs):
                raise ValueError(f"groups 数量不等于 {len(segs)}")
            plan: list[dict] = []
            for i, (sg, g) in enumerate(zip(segs, gs)):
                if not isinstance(g, dict):
                    raise ValueError(f"第 {i + 1} 项不是对象")
                title = str(g.get("title") or "").strip()
                err = validate_title(title)
                if err:
                    raise ValueError(f"第 {i + 1} 组{err}: {title!r}")
                plan.append({
                    "start": sg["start"],
                    "end": sg["end"],
                    "title": title,
                    "intro": str(g.get("intro") or "").strip(),
                })
            return {"plan": plan, "error": ""}
        except Exception as exc:
            last_err = str(exc)[:200]
            feedback = ("上一次输出被拒绝：" + last_err +
                        f"。请重新输出恰好 {len(segs)} 项 groups 的 JSON。")
    return {"plan": None, "error": last_err or "LLM 输出不合法"}


def _call_group(fn, node: dict, k: int, model, max_attempts: int = MAX_ATTEMPTS) -> dict:
    feedback = ""
    last_err = ""
    for _ in range(max_attempts):
        prompt = build_prompt(node, k=k, feedback=feedback)
        try:
            raw = fn(prompt, [], model=model)
            plan = parse_group_plan(raw, node, expected_groups=k)
            return {"plan": plan, "error": ""}
        except Exception as exc:  # 不静默：错误进报告
            last_err = str(exc)[:200]
            feedback = ("上一次输出被拒绝：" + last_err +
                        f"。请严格按要求重新输出 JSON：恰好 {k} 组、连续覆盖全部段落块、"
                        "标题 8–18 个汉字且不含数字/框架词/口语词。")
    # 兜底：LLM 始终给不出连续切点 ⇒ 切点由脚本确定性给出，只让 LLM 起标题
    det = _deterministic_bounds(_block_weights(node), k)
    if det:
        res = _call_group_titles(fn, node, det, model)
        if res.get("plan"):
            res["note"] = "LLM 切点不合法，改用脚本确定性切点（标题由 LLM 生成）"
            return res
    return {"plan": None, "error": last_err or "LLM 输出不合法"}


def _call_section_title(fn, parent_title: str, children: list[str], excerpt: str,
                        model, max_attempts: int = MAX_ATTEMPTS) -> dict:
    feedback = ""
    last_err = ""
    for _ in range(max_attempts):
        prompt = SPLIT_PROMPT.format(
            parent=parent_title or "（未命名）",
            children="\n".join(f"- {c}" for c in children) if children else "（无）",
            excerpt=(excerpt or "")[:600],
            feedback=feedback,
        )
        try:
            raw = fn(prompt, [], model=model)
            data = json.loads(_strip_json_fence(raw))
            if not isinstance(data, dict):
                raise ValueError("JSON 顶层不是对象")
            title = str(data.get("title") or "").strip()
            err = validate_title(title)
            if err:
                raise ValueError(f"标题不合法：{err}")
            intro = str(data.get("intro") or "").strip()
            return {"title": title, "intro": intro, "error": ""}
        except Exception as exc:
            last_err = str(exc)[:200]
            feedback = "上一次输出被拒绝：" + last_err + "。请重新输出 {\"title\":\"...\",\"intro\":\"...\"}。"
    return {"title": "", "intro": "", "error": last_err or "LLM 输出不合法"}


# ---------------------------------------------------------------------------
# 应用分组 + 守恒校验
# ---------------------------------------------------------------------------

def apply_plan(node: dict, plan: list[dict], terms: list[str] | None = None,
               wrap_title: str = "", wrap_intro: str = "") -> tuple[list[str], list[str]]:
    """按 plan 在原 body 行之间插入标题/intro（只增不改）。返回 (new_body, notes)。

    ``wrap_title`` 非空时（H2 叶降级模式）：先在正文前插入一个包裹 H3 与 intro，
    再给每组插入 H4 子标题（第 1 组也插入）。
    """
    body = node["body_lines"]
    blocks = node["blocks"]
    body_text = "\n".join(body)
    inserts: dict[int, list[tuple[str, str]]] = {}
    notes: list[str] = []
    wrapping = bool((wrap_title or "").strip())
    if wrapping:
        wt = wrap_title.strip()
        wi = (wrap_intro or "").strip()
        if wi:
            bad = intro_problem(wi, body_text, terms)
            if bad:
                notes.append(f"包裹节 intro 丢弃：{bad}")
                wi = ""
        anchor = blocks[0][0] if blocks else 0
        inserts.setdefault(anchor, []).append(("### " + wt, wi))
    for gi, g in enumerate(plan):
        if node["level"] == 4 and gi == 0 and not wrapping:
            continue  # 原 H4 保留为第 1 组标题
        gs_idx = g["start"] - 1
        block_start = blocks[gs_idx][0]
        if wrapping:
            prefix = "#### "
        else:
            prefix = "#### " if node["level"] in (3, 4) else "### "
        heading = prefix + g["title"]
        intro = (g.get("intro") or "").strip()
        if intro:
            bad = intro_problem(intro, body_text, terms)
            if bad:
                notes.append(f"组{gi + 1} intro 丢弃：{bad}")
                intro = ""
        if intro:
            # intro 本身会作为散文段计入该组正文：加入后不得突破 G21 上限
            gw = _block_weights({"body_lines": body, "blocks": blocks[gs_idx:g["end"]]})
            g_prose = sum(1 for isp, _ in gw if isp)
            g_chars = sum(c for _, c in gw)
            intro_len = len(re.sub(r"\s+", "", intro))
            if g_prose + 1 > G21_MAX_PROSE or g_chars + intro_len > G21_MAX_CHARS:
                notes.append(f"组{gi + 1} intro 省略：加入后超过门禁上限")
                intro = ""
        inserts.setdefault(block_start, []).append((heading, intro))

    out: list[str] = []
    for i, line in enumerate(body):
        if i in inserts:
            for heading, intro in inserts[i]:
                if not out or out[-1].strip():
                    out.append("")
                out.append(heading)
                if intro:
                    out.append("")
                    out.append(intro)
                out.append("")
        out.append(line)
    return out, notes


def _num_tokens(text: str) -> set[str]:
    return set(NUM_RE.findall(text or ""))


def _count_lines(lines: list[str], pattern: re.Pattern) -> int:
    return sum(1 for ln in lines if pattern.match(ln))


def verify_conservation(orig_lines: list[str], new_lines: list[str],
                        terms: list[str] | None = None) -> tuple[bool, str]:
    """校验「只增不改」：原行逐字保留 + 数值/列表/表格/术语集合守恒。"""
    orig_text = "\n".join(orig_lines)
    new_text = "\n".join(new_lines)

    # 1) 原正文行必须是新正文行的子序列（逐字保留、顺序不变）
    j = 0
    for ln in new_lines:
        if j < len(orig_lines) and ln == orig_lines[j]:
            j += 1
    if j != len(orig_lines):
        return False, f"原正文行未逐字保留（匹配到 {j}/{len(orig_lines)}）"

    # 2) 数值 token 集合
    o_nums, n_nums = _num_tokens(orig_text), _num_tokens(new_text)
    if o_nums != n_nums:
        return False, (f"数值 token 集合变化: 新增={sorted(n_nums - o_nums)[:5]} "
                       f"丢失={sorted(o_nums - n_nums)[:5]}")

    # 3) 列表项 / 表格行数
    if _count_lines(orig_lines, LIST_RE) != _count_lines(new_lines, LIST_RE):
        return False, "列表项数变化"
    if _count_lines(orig_lines, TABLE_RE) != _count_lines(new_lines, TABLE_RE):
        return False, "表格行数变化"

    # 4) 术语集合（若提供术语表）
    if terms:
        o_terms = {t for t in terms if t and t in orig_text}
        n_terms = {t for t in terms if t and t in new_text}
        if o_terms != n_terms:
            return False, f"术语集合变化: 新增={sorted(n_terms - o_terms)[:3]} 丢失={sorted(o_terms - n_terms)[:3]}"
    return True, ""


# ---------------------------------------------------------------------------
# 本地重编号（H2→N.  H3→N.M  H4→N.M.Z）
# ---------------------------------------------------------------------------

def renumber_headings_text(text: str) -> str:
    """统一重排 H2/H3/H4 编号（H1 与代码围栏内不动）。"""
    text = str(text)
    trailing_nl = text.endswith("\n")
    lines = text.splitlines()
    out: list[str] = []
    in_fence = False
    n2 = n3 = n4 = 0
    for line in lines:
        st = line.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue
        m = _HEADING_RE.match(line)
        if not m:
            out.append(line)
            continue
        level = len(m.group(1))
        clean = strip_heading_number(m.group(2))
        if level == 2:
            n2 += 1
            n3 = 0
            n4 = 0
            out.append(f"## {n2}. {clean}")
        elif level == 3:
            n3 += 1
            n4 = 0
            out.append(f"### {n2}.{n3} {clean}")
        else:  # level == 4
            n4 += 1
            out.append(f"#### {n2}.{n3 or 0}.{n4} {clean}")
    merged = "\n".join(out)
    if trailing_nl and not merged.endswith("\n"):
        merged += "\n"
    return merged


# ---------------------------------------------------------------------------
# 编排
# ---------------------------------------------------------------------------

def _h4_counts_per_h3(text: str) -> tuple[dict[int, int], int]:
    """返回 (每个 H3 heading_idx 下已有 H4 数, 全文 H3 数)。"""
    heads = _iter_headings(str(text).splitlines())
    counts: dict[int, int] = {}
    cur_h3: int | None = None
    n_h3 = 0
    for idx, level, _title in heads:
        if level == 2:
            cur_h3 = None
        elif level == 3:
            cur_h3 = idx
            counts[cur_h3] = 0
            n_h3 += 1
        elif level == 4 and cur_h3 is not None:
            counts[cur_h3] = counts.get(cur_h3, 0) + 1
    return counts, n_h3


def _collapse_plan(plan: list[dict], k: int, n_blocks: int) -> list[dict]:
    """把分组数压到 k（k≥2）：保留前 k 组，最后一组延到 n_blocks。"""
    out = [dict(g) for g in plan[:k]]
    out[-1]["end"] = n_blocks
    return out


def _section_fallback_title(clean: str) -> str:
    base = re.sub(r"\s+", "", clean or "") or "本节内容"
    if not validate_title(base):
        return base
    cand = base + "的要点拆解"
    if not validate_title(cand):
        return cand
    return (base + "的核心要点与做法")[:TITLE_MAX]


def _fallback_intro(title: str) -> str:
    cand = f"本部分围绕{title}展开具体说明。"
    if not intro_problem(cand, "", None):
        return cand
    return "本部分说明相关的判断依据与具体做法。"


def _parent_title(text: str, idx: int) -> str:
    for i, _level, title in _iter_headings(str(text).splitlines()):
        if i == idx:
            return strip_heading_number(title)
    return ""


def group_document(text: str, *, llm_fn=None, model: str | None = None,
                   workers: int = 4, prose_thr: int = TRIGGER_PROSE,
                   char_thr: int = TRIGGER_CHARS,
                   terms: list[str] | None = None,
                   limit: int | None = None) -> dict:
    """执行 S2 分组。返回 dict（含新文本、逐节明细、汇总、编号问题）。"""
    text = str(text)
    lines = text.splitlines()
    all_leaves = collect_leaves(text)
    cand_all = [n for n in all_leaves
                if n["prose_count"] > prose_thr or n["chars"] > char_thr]
    total_candidates = len(cand_all)
    candidates = cand_all[:limit] if (limit is not None and limit >= 0) else cand_all
    by_key = {n["heading_idx"]: n for n in all_leaves}

    fn = llm_fn or call_vision
    workers = max(1, min(int(workers or 1), 8))

    h4_counts, h3_total = _h4_counts_per_h3(text)
    h3_budget = max(H3_TOTAL_BASE, len(text) // H3_CHARS_PER_HEADING)

    # --- 1) 每节预算：kmin / 是否违约（Phase A） ---
    info: dict[int, dict] = {}
    for node in candidates:
        w = _block_weights(node)
        kmin = _greedy_kmin(w)
        violating = node["prose_count"] > G21_MAX_PROSE or node["chars"] > G21_MAX_CHARS
        info[node["heading_idx"]] = {
            "node": node,
            "weights": w,
            "kmin": kmin,
            "violating": violating,
            "k_req": 0 if kmin < 0 else max(2, min(MAX_GROUPS, kmin)),
        }

    allow: dict[int, int] = {}
    skip_reason: dict[int, str] = {}
    h3_free = h3_budget - h3_total
    h3_extra = 0
    split_jobs: list[dict] = []

    # --- 2) level==4：按父 H3 分配 H4 容量；Phase A 超出时拆出新兄弟 H3 ---
    parents: list[int] = []
    for node in candidates:
        if node["level"] == 4 and node["parent_h3_idx"] is not None:
            if node["parent_h3_idx"] not in parents:
                parents.append(node["parent_h3_idx"])
    for p_key in parents:
        children = [n for n in all_leaves
                    if n["level"] == 4 and n["parent_h3_idx"] == p_key]
        counts: list[int] = []
        for c in children:
            ck = c["heading_idx"]
            if ck in info and info[ck]["violating"] and info[ck]["kmin"] > 0:
                counts.append(info[ck]["k_req"])
            else:
                counts.append(1)
        total = sum(counts)
        seg_sum_of: dict[int, int] = {}
        split_ok = False
        segments: list[list[dict]] = []
        if total <= H4_PER_H3_MAX:
            for c in children:
                seg_sum_of[c["heading_idx"]] = total
        else:
            cur: list[dict] = []
            cur_sum = 0
            seg_sums: list[tuple[list[dict], int]] = []
            for c, cnt in zip(children, counts):
                if cur and cur_sum + cnt > H4_PER_H3_MAX:
                    seg_sums.append((cur, cur_sum))
                    cur, cur_sum = [], 0
                cur.append(c)
                cur_sum += cnt
            if cur:
                seg_sums.append((cur, cur_sum))
            segments = [s for s, _ in seg_sums]
            n_split = len(segments) - 1
            if n_split <= h3_free:
                split_ok = True
                h3_free -= n_split
                h3_extra += n_split
                for seg, ssum in seg_sums:
                    for c in seg:
                        seg_sum_of[c["heading_idx"]] = ssum
                for seg in segments[1:]:
                    first = seg[0]
                    split_jobs.append({
                        "anchor_idx": first["heading_idx"],
                        "parent_title": _parent_title(text, p_key),
                        "children": [c["clean_title"] for c in seg],
                        "excerpt": "\n".join(first["body_lines"]).strip()[:600],
                        "seg_nodes": [c["heading_idx"] for c in seg],
                    })

        if total <= H4_PER_H3_MAX or split_ok:
            for c, cnt in zip(children, counts):
                ck = c["heading_idx"]
                if ck not in info:
                    continue
                kmin = info[ck]["kmin"]
                if kmin < 0:
                    skip_reason[ck] = "单块超过字数上限，无法再分"
                    continue
                if kmin > MAX_GROUPS:
                    skip_reason[ck] = f"需 {kmin} 组超过上限 {MAX_GROUPS}"
                    continue
                if info[ck]["violating"]:
                    allow[ck] = cnt
                    continue
                # Phase B：只有剩余容量够才处理
                ssum = seg_sum_of.get(ck, total)
                room = H4_PER_H3_MAX - (ssum - 1)
                if room >= MIN_GROUPS:
                    allow[ck] = min(info[ck]["k_req"], room)
                else:
                    skip_reason[ck] = (f"H4 护栏：该 H3 下已有 {ssum} 个 H4（含本节），"
                                       f"无法再拆")
        else:
            # H3 预算不足：退化为在原有 H3 内顺序分配容量（Phase B 不再扩容）
            used = sum(1 for c in children
                       if not (c["heading_idx"] in info and info[c["heading_idx"]]["violating"]))
            for c in children:
                ck = c["heading_idx"]
                if ck not in info or not info[ck]["violating"]:
                    continue
                kmin = info[ck]["kmin"]
                if kmin < 0 or kmin > MAX_GROUPS:
                    skip_reason[ck] = ("单块超过字数上限，无法再分" if kmin < 0
                                       else f"需 {kmin} 组超过上限 {MAX_GROUPS}")
                    continue
                room = H4_PER_H3_MAX - used
                k_req = info[ck]["k_req"]
                if room < k_req:
                    skip_reason[ck] = (f"H4 护栏：该 H3 容量不足且 H3 预算不足以拆节"
                                       f"（需 {k_req} 组，可用 {room}）")
                else:
                    allow[ck] = k_req
                    used += k_req

    # --- 3) level==3：每组新增一个 H4，容量 10 ---
    for node in candidates:
        if node["level"] != 3:
            continue
        ck = node["heading_idx"]
        kmin = info[ck]["kmin"]
        k_req = info[ck]["k_req"]
        if kmin < 0:
            skip_reason[ck] = "单块超过字数上限，无法再分"
            continue
        if kmin > MAX_GROUPS:
            skip_reason[ck] = f"需 {kmin} 组超过上限 {MAX_GROUPS}"
            continue
        existing = h4_counts.get(ck, 0)
        room = H4_PER_H3_MAX - existing
        if info[ck]["violating"]:
            if room < k_req:
                skip_reason[ck] = (f"H4 护栏：该 H3 下已用 {existing} 个 H4，"
                                   f"可用 {room} 组不足 {k_req}")
            else:
                allow[ck] = k_req
        else:
            if room >= MIN_GROUPS:
                allow[ck] = min(k_req, room)
            else:
                skip_reason[ck] = f"H4 护栏：该 H3 下已有 {existing} 个 H4，无法再拆"

    # --- 4) level==2：默认「每组补 H3」；H3 预算不足时降级「包裹 H3 + 每组 H4」 ---
    h2_nodes = [n for n in candidates if n["level"] == 2]
    h2_a = [n for n in h2_nodes if info[n["heading_idx"]]["violating"]]
    h2_ordered = h2_a + [n for n in h2_nodes if n not in h2_a]
    h2_needed = sum(info[n["heading_idx"]]["k_req"] for n in h2_a)
    h2_mode = "h3" if h2_needed <= h3_free else "wrap"
    wrap_nodes: list[dict] = []
    for node in h2_ordered:
        ck = node["heading_idx"]
        kmin = info[ck]["kmin"]
        k_req = info[ck]["k_req"]
        violating = info[ck]["violating"]
        if kmin < 0:
            skip_reason[ck] = "单块超过字数上限，无法再分"
            continue
        if kmin > MAX_GROUPS:
            skip_reason[ck] = f"需 {kmin} 组超过上限 {MAX_GROUPS}"
            continue
        if h2_mode == "h3":
            if h3_free >= k_req:
                allow[ck] = k_req
                h3_free -= k_req
            elif violating:
                skip_reason[ck] = f"H3 预算不足（需 {k_req} 组，剩余 {h3_free}）"
            else:
                skip_reason[ck] = f"H3 预算不足（剩余 {h3_free}）"
        else:
            if h3_free < 1:
                skip_reason[ck] = f"H3 预算不足（剩余 {h3_free}）"
            else:
                allow[ck] = k_req
                wrap_nodes.append(node)
                h3_free -= 1

    # --- 5) 并发调用 LLM（分组 + 新 H3 标题 + H2 包裹节标题） ---
    wrap_keys = {n["heading_idx"] for n in wrap_nodes}
    job_specs: list[tuple[str, int, dict]] = []
    for node in candidates:
        ck = node["heading_idx"]
        if ck in allow and ck not in skip_reason:
            job_specs.append(("group", ck, {"node": node, "k": allow[ck]}))
    for sj in split_jobs:
        job_specs.append(("split", sj["anchor_idx"], sj))
    for node in wrap_nodes:
        job_specs.append(("wrap", node["heading_idx"], {"node": node}))

    def _run_one(kind: str, payload: dict) -> dict:
        if kind == "group":
            return _call_group(fn, payload["node"], payload["k"], model)
        if kind == "wrap":
            n = payload["node"]
            return _call_section_title(
                fn, n["clean_title"], [],
                "\n".join(n["body_lines"]).strip()[:600], model)
        return _call_section_title(
            fn, payload["parent_title"], payload["children"],
            payload["excerpt"], model)

    outputs: dict[tuple[str, int], dict] = {}
    if workers > 1 and len(job_specs) > 1:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_run_one, kind, payload): (kind, key)
                    for kind, key, payload in job_specs}
            for fut, kk in futs.items():
                try:
                    outputs[kk] = fut.result()
                except Exception as exc:
                    outputs[kk] = {"error": str(exc)[:200]}
    else:
        for kind, key, payload in job_specs:
            try:
                outputs[(kind, key)] = _run_one(kind, payload)
            except Exception as exc:
                outputs[(kind, key)] = {"error": str(exc)[:200]}

    # 拆节标题生成失败的片段：其 Phase A 候选一并跳过
    for sj in split_jobs:
        sres = outputs.get(("split", sj["anchor_idx"])) or {}
        if not (sres.get("title") or "").strip():
            for ck in sj["seg_nodes"]:
                if ck in allow and ck not in skip_reason:
                    skip_reason[ck] = ("H3 拆分标题生成失败："
                                       + (sres.get("error") or "未知"))
                    allow.pop(ck, None)

    # --- 6) 应用分组 + 守恒校验 ---
    splices: list[tuple[int, int, list[str]]] = []
    items: list[dict] = []
    applied = skipped = added_headings = 0
    applied_keys: set[int] = set()

    for node in candidates:
        ck = node["heading_idx"]
        item = {
            "lineno": node["lineno"],
            "level": node["level"],
            "title": node["title"],
            "prose": node["prose_count"],
            "chars": node["chars"],
            "blocks": len(node["blocks"]),
            "groups": [],
            "added": 0,
            "notes": [],
            "status": "",
            "error": "",
        }
        if ck in skip_reason or ck not in allow:
            item["status"] = "skipped"
            item["error"] = skip_reason.get(ck, "容量不足，跳过")
            skipped += 1
            items.append(item)
            continue
        res = outputs.get(("group", ck)) or {}
        plan = res.get("plan")
        if not plan:
            item["status"] = "skipped"
            item["error"] = res.get("error", "无分组计划")
            skipped += 1
            items.append(item)
            continue

        notes: list[str] = []
        if res.get("note"):
            notes.append(str(res["note"]))
        status, newplan = _rebalance_plan(info[ck]["weights"], plan)
        if status == "infeasible":
            item["status"] = "skipped"
            item["error"] = "无法在目标组数内满足段落/字数上限"
            skipped += 1
            items.append(item)
            continue
        if status == "rebalanced" and newplan:
            plan = newplan
            notes.append("按段落数/字数上限重排切点（标题沿用原分组）")

        wrapping = ck in wrap_keys
        wrap_title = ""
        wrap_intro = ""
        if wrapping:
            wres = outputs.get(("wrap", ck)) or {}
            wrap_title = (wres.get("title") or "").strip()
            wrap_intro = (wres.get("intro") or "").strip()
            if not wrap_title:
                wrap_title = _section_fallback_title(node["clean_title"])
                wrap_intro = ""
                notes.append(f"包裹节标题改用兜底（LLM：{wres.get('error') or '失败'}）")

        new_body, intro_notes = apply_plan(
            node, plan, terms=terms, wrap_title=wrap_title, wrap_intro=wrap_intro)
        notes.extend(intro_notes)
        ok, why = verify_conservation(node["body_lines"], new_body, terms=terms)
        if not ok:
            item["status"] = "skipped"
            item["error"] = f"守恒校验失败：{why}"
            item["notes"] = notes
            skipped += 1
            items.append(item)
            continue

        splices.append((node["body_start"], node["body_end"], new_body))
        applied_keys.add(ck)
        if node["level"] == 4:
            n_add = len(plan) - 1
        elif node["level"] == 3:
            n_add = len(plan)
        elif wrapping:
            n_add = len(plan) + 1
            notes.append(f"包裹 H3：{wrap_title}")
        else:
            n_add = len(plan)
        added_headings += n_add
        applied += 1
        item["status"] = "applied"
        item["groups"] = plan
        item["added"] = n_add
        item["notes"] = notes
        items.append(item)

    # --- 7) 拆出的新兄弟 H3：片段内至少有一节真正分组才插入 ---
    for sj in split_jobs:
        if not any(ck in applied_keys for ck in sj["seg_nodes"]):
            continue
        sres = outputs.get(("split", sj["anchor_idx"])) or {}
        title = (sres.get("title") or "").strip()
        if not title:
            continue
        intro = (sres.get("intro") or "").strip()
        if not intro or intro_problem(intro, "", None):
            intro = _fallback_intro(title)
        splices.append((sj["anchor_idx"], sj["anchor_idx"],
                        ["### " + title, "", intro, ""]))

    # --- 8) 逆序拼接 + 重编号 ---
    out_lines = list(lines)
    for a, b, rep in sorted(splices, key=lambda x: (x[0], x[1]), reverse=True):
        out_lines[a:b] = rep
    merged = "\n".join(out_lines)
    if text.endswith("\n") and not merged.endswith("\n"):
        merged += "\n"
    final_text = renumber_headings_text(merged)
    numbering_issues = check_numbering(final_text)
    h3_final = sum(1 for _i, lv, _t in _iter_headings(final_text.splitlines()) if lv == 3)

    return {
        "text": final_text,
        "items": items,
        "numbering_issues": numbering_issues,
        "summary": {
            "candidates": total_candidates,
            "selected": len(candidates),
            "applied": applied,
            "skipped": skipped,
            "added_headings": added_headings,
            "h3_budget": h3_budget,
            "h3_total": h3_total,
            "h3_final": h3_final,
            "h3_remaining": max(0, h3_budget - h3_final),
            "h2_mode": h2_mode,
            "h3_split": h3_extra,
        },
    }


def _esc(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def render_report(result: dict, date_str: str = "") -> str:
    s = result["summary"]
    lines: list[str] = []
    lines.append("# 长正文分组小标题报告（S2 · group_headings）")
    lines.append("")
    if date_str:
        lines.append(f"- 日期：{date_str}")
    lines.append("- 触发阈值：散文段 > 6 或正文 > 900 字（Phase A：> 8 段或 > 1200 字必处理）；"
                 "分组 2–10 组；标题 8–18 字观点型（禁数字/框架词/口语词）")
    lines.append(
        f"- 候选节：{s['candidates']}（本次处理 {s['selected']}）｜已分组：{s['applied']}｜"
        f"跳过：{s['skipped']}｜新增标题：{s['added_headings']}"
    )
    lines.append(
        f"- H3 预算：{s['h3_budget']}（原有 {s['h3_total']}，HN 模式下 H2 包裹/拆节后共 "
        f"{s.get('h3_final', s['h3_total'])}，剩余 {s['h3_remaining']}；"
        f"H2 模式 {s.get('h2_mode', '-')}，拆出新 H3 {s.get('h3_split', 0)}）"
    )
    lines.append("")
    lines.append("| 行号 | 级别 | 原节标题 | 散文段 | 字数 | 组数 | 新增标题 | 状态 | 说明 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for it in result["items"]:
        groups_txt = " / ".join(g["title"] for g in it["groups"]) if it["groups"] else ""
        notes = "；".join(it["notes"] + ([it["error"]] if it["error"] else []))
        lines.append(
            f"| L{it['lineno']} | H{it['level']} | {_esc(it['title'])} | {it['prose']} | "
            f"{it['chars']} | {len(it['groups']) or '-'} | {_esc(groups_txt) or '-'} | "
            f"{it['status']} | {_esc(notes) or '-'} |"
        )
    lines.append("")
    if result.get("numbering_issues"):
        lines.append("## 编号校验（N1）")
        lines.append("")
        for x in result["numbering_issues"][:20]:
            lines.append(f"- {x}")
    else:
        lines.append("## 编号校验（N1）")
        lines.append("")
        lines.append("- PASS（无问题）")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="全文版 S2：长正文分组小标题")
    ap.add_argument("src", help="输入 md 路径")
    ap.add_argument("dst", help="输出 md 路径（不得与 src 相同）")
    ap.add_argument("--report", default="", help="报告路径（默认与 dst 同目录 group_headings_report.md）")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--model", default=None)
    ap.add_argument("--terms-file", default="", help="术语表（每行一个术语）")
    ap.add_argument("--limit", type=int, default=None, help="仅处理前 N 个候选节（试跑用）")
    ap.add_argument("--prose-threshold", type=int, default=TRIGGER_PROSE)
    ap.add_argument("--char-threshold", type=int, default=TRIGGER_CHARS)
    args = ap.parse_args(argv)

    src = Path(args.src)
    dst = Path(args.dst)
    if not src.exists():
        print(f"输入不存在: {src}", file=sys.stderr)
        return 2
    if src.resolve() == dst.resolve():
        print("拒绝覆盖输入文件：dst 必须不同于 src", file=sys.stderr)
        return 2

    terms: list[str] = []
    if args.terms_file and Path(args.terms_file).exists():
        terms = [ln.strip() for ln in Path(args.terms_file).read_text(encoding="utf-8").splitlines()
                 if ln.strip() and not ln.strip().startswith("#")]

    text = src.read_text(encoding="utf-8")
    result = group_document(
        text, model=args.model, workers=args.workers,
        prose_thr=args.prose_threshold, char_thr=args.char_threshold,
        terms=terms or None, limit=args.limit,
    )
    dst.write_text(result["text"], encoding="utf-8")
    report_path = Path(args.report) if args.report else dst.parent / "group_headings_report.md"
    report_path.write_text(render_report(result), encoding="utf-8")
    s = result["summary"]
    print(f"完成：候选 {s['candidates']}，处理 {s['selected']}，已分组 {s['applied']}，"
          f"跳过 {s['skipped']}，新增标题 {s['added_headings']}")
    print(f"输出：{dst}\n报告：{report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
