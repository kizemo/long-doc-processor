#!/usr/bin/env python3
"""figspec_long.py — 长文图元 spec 生成（v5.7 契约：24 族 + shape/caption/insight，图注去过程化）

用法（经 _llm_step.py 运行，凭据由它注入）：
    python _llm_step.py figspec_long.py <src_md> <spec_out.json> [n_target]

产出：顶层 {"figures": [...]} 的图元契约 JSON，每条含
  id / type / shape（"族名｜形态说明"）/ title(≤24) / relation(8–120) /
  caption（可选阅读信息，如「单位：元」；无则留空 ""，禁一切过程话术）/
  insight(≤120，只写业务结论) / source（原文逐字子串）/ anchor（原文标题行纯文本）/ data

硬约束（全部在脚本内**自校验**，不合格的条目带反馈重试，仍不行则换成确定性兜底图元）：
  * 族 ∈ render_figures.FIG_TYPES（只用可渲染的非交互族）
  * render_figures.validate_spec == ""（data 必填键 + 最小规模）
  * source 逐字 ∈ 源文（单行连续子串，不跨行）
  * anchor 必须是源文里真实存在的标题行纯文本（去 # 后 strip）
  * 用 check_visual_diversity.audit_figures 对**实际渲染结果**逐图审计 V1–V17 零命中
  * data 里所有可见文字（label/title/desc/value/note/hint/text/time/name/tag/quote…）
    归一化后逐字命中原文（比门禁 V8 更严格：覆盖全族）
  * 单一族占比 ≤60%；同族多图 shape 两两不同；一图一锚点行

本模块同时导出公共工具（llm / parse_json_obj / validate_item / collect_visible 等）
供 _recap_gen_v52.py 复用。
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:  # 宿主运行时的注入层（仅 _llm_step.py 启动时存在；单测/直接导入时不强依赖）
    import _llm_step  # noqa: E402,F401  导入即打补丁（call_vision 拼接 / max_tokens / 截断检测）
except Exception:  # pragma: no cover
    _llm_step = None
try:
    from _llm_vision import call_vision  # noqa: E402
except Exception:  # pragma: no cover
    call_vision = None
import render_figures as rf  # noqa: E402
import check_visual_diversity as cvd  # noqa: E402
from fig_note_policy import (  # noqa: E402
    FIG_NOTE_PROMPT_RULES,
    note_problems,
    sanitize_caption,
    sanitize_insight,
)

MODEL = os.environ.get("LDP_LLM_MODEL", "MiniMax-M3")
SEP = rf.SHAPE_SEP  # "｜"

# ---------------------------------------------------------------------------
# 族清单（24 族里的可渲染族；交互族 data 复杂且易触发 CSS 约束，不进轮转）
# ---------------------------------------------------------------------------

CATALOG: dict[str, tuple[str, str]] = {
    "时间线": ('{"nodes":[{"time":"时间或阶段(逐字,≤8字)","label":"发生了什么(逐字,≤18字)"}]}',
              "nodes 3–6 个；time 用短时间词/阶段词（如「10 月」「启动期」），禁止整句、口语残句和句末标点；label ≤18 字"),
    "对照": ('{"left":{"title":"左栏标题(逐字)","items":["要点(逐字)","要点(逐字)"]},"right":{"title":"右栏标题(逐字)","items":["要点(逐字)","要点(逐字)"]}}', "左右各 ≥2 条 items"),
    "流程": ('{"steps":[{"label":"步骤名(逐字,≤10字)","hint":"说明(逐字,可省)"}]}', "steps ≥3 个"),
    "账本铭牌": ('{"plaques":[{"value":"数字或短词(逐字)","label":"指标名(逐字)","note":"补充(逐字,可省)"}]}', "plaques ≥3 个"),
    "分层架构": ('{"layers":[{"name":"层名(逐字)","items":["要素(逐字)"]}]}', "layers ≥3 层"),
    "关系机制": ('{"nodes":[{"id":"a","label":"节点名(逐字)"},{"id":"b","label":"节点名(逐字)"}],"edges":[["a","b","关系(逐字,可省)"]]}', "nodes ≥2 且 edges ≥1，edge 首尾必须是 nodes 的 id"),
    "叙事块": ('{"quote":"逐字原话(15-60字)"}', "quote 非空"),
    "配速条": ('{"segments":[{"value":"40%或短词(逐字)","label":"名称(逐字)","tone":"hot"}],"reasons":["原因(逐字)"]}', "segments ≥2 段"),
    "并置对比": ('{"cards":[{"label":"标题(逐字)","value":"核心(逐字)","note":"补充(逐字,可省)","tone":"bad"}]}', "cards ≥2 张"),
    "多栏裁定": ('{"left":{"tag":"标签(逐字)","items":["要点(逐字)"],"verdict":{"text":"裁定(逐字)","tone":"bad"}},"right":{"tag":"标签(逐字)","items":["要点(逐字)"],"verdict":{"text":"裁定(逐字)","tone":"good"},"new":true}}', "左右 items 均非空"),
    "比例柱": ('{"bars":[{"label":"名称(逐字)","value":"值(逐字)","level":"low"}]}', "bars ≥2 根"),
    "步骤卡": ('{"steps":[{"title":"步骤名(逐字)","detail":"说明(逐字)"}]}', "steps ≥3 步"),
    "话术拆解": ('{"rows":[{"said":"逐字原话","truth":"真实含义(逐字,≤16字)","note":"补充(逐字,可省)"}]}', "rows ≥1 行且含 said"),
    "情境卡": ('{"chips":[{"label":"标签(逐字)","text":"内容(逐字)"}]}', "chips ≥2 枚"),
    "分支卡": ('{"cards":[{"title":"逐字短标题(≤16字)","desc":"逐字描述","tag":"逐字标签","tone":"ok"}]}', "cards ≥2 张；title 必须是 source 的逐字子串，desc/tag 逐字取自正文"),
    "阶梯递进": ('{"steps":[{"value":"值或短词(逐字)","label":"阶段名(逐字)","note":"说明(逐字,可省)"}]}', "steps ≥3 阶"),
    "闭环流程": ('{"nodes":[{"id":"a","label":"节点(逐字)"},{"id":"b","label":"节点(逐字)"}],"edges":[["a","b"],["b","a"]]}', "nodes ≥2 且至少一对双向边"),
    "汇流机制": ('{"nodes":[{"id":"a","label":"来源1(逐字)"},{"id":"b","label":"来源2(逐字)"},{"id":"c","label":"终点(逐字)"}],"edges":[["a","c"],["b","c"]]}', "nodes ≥3 且 ≥2 个来源汇入同一终点"),
    "辐射拓扑": ('{"center":{"label":"核心(逐字)"},"spokes":[{"label":"分支1(逐字)"},{"label":"分支2(逐字)"},{"label":"分支3(逐字)"}]}', "spokes ≥3 片"),
    "卡片矩阵": ('{"cards":[{"title":"标题(逐字)","note":"说明(逐字)","tone":"ok"}]}', "cards ≥3 张"),
    "实比柱": ('{"bars":[{"label":"名称(逐字)","value":"120","unit":"单位(逐字,可省)"}]}', "bars ≥2 根且 value 必须是原文里出现过的数字"),
    "上下文块": ('{"blocks":[{"kind":"repeat","label":"标签(逐字)","ratio":2},{"kind":"new","label":"标签(逐字)","ratio":1}]}', "blocks ≥2 块"),
    "路径链": ('{"path":[{"label":"节点(逐字)"}]}', "path ≥3 节点"),
}

# 形态说明池（每族多条；同族多图从池里取不同的一条；避开「编号/序号」变体 ——
# 编号变体会把 1..N 数字画进 SVG 文本，V7 会要求这些数字在原文出现）
DESIGN_POOL: dict[str, list[str]] = {
    "时间线": ["横向时间轴节点图", "节点交错标签版式", "阶段推进时间线版式"],
    "对照": ["左右卡片对置版式", "双栏要点清单排布", "成对条目逐条对照"],
    "流程": ["箭头串联步骤图示", "折行环节链版式", "环节顺序推进图示"],
    "账本铭牌": ["并排指标卡阵列", "大号指标卡墙版式", "指标铭牌横排组"],
    "分层架构": ["自上而下层条堆叠", "多层条目分层版式", "层级条块渐变排布"],
    "关系机制": ["节点连线关系图", "带标签箭头连线图", "要素关系网络图示"],
    "叙事块": ["引述要点卡版式", "原话引用卡片版式", "重点摘录卡排布"],
    "配速条": ["分段比例条版式", "比例色条配原因清单", "节奏分段横条图示"],
    "并置对比": ["并列指标卡对照", "双卡对照版式", "对照卡组并排布局"],
    "多栏裁定": ["左右裁定对照版式", "裁定结论左右排布", "两方观点裁定图示"],
    "比例柱": ["竖柱高度分档图", "比例柱高低对照版式", "柱高对照分档图示"],
    "步骤卡": ["圆点步骤清单版式", "步骤标题说明竖列", "步骤要点卡片列表"],
    "话术拆解": ["原话与含义拆解卡", "逐句话术对照表版式", "说法与真意对照卡"],
    "情境卡": ["标签胶囊情境组", "小标签情境卡片组", "场景标签卡排布"],
    "分支卡": ["判定分支双卡版式", "分支选项标签卡组", "条件分支卡片排布"],
    "阶梯递进": ["台阶逐级升高图示", "阶梯层级递进版式", "由低到高层叠台阶"],
    "闭环流程": ["双向回路闭环图示", "节点回路循环版式", "首尾相接回路图示"],
    "汇流机制": ["多源汇入终点图示", "分支汇聚目标版式", "多路汇总箭头图示"],
    "辐射拓扑": ["中心辐射多叶图示", "核心向外发散版式", "中心向四周辐射图"],
    "卡片矩阵": ["网格卡片矩阵版式", "多卡宫格排布图示", "卡片网格阵列布局"],
    "实比柱": ["数值等比竖柱图示", "真实比例柱状版式", "按数值定高柱图"],
    "上下文块": ["重复与新增宽块对比", "上下文占比块版式", "宽窄块占比图示"],
    "路径链": ["链式节点推进图示", "路径节点串联版式", "节点链式推进图"],
}

# 长文轮转：16 个不同族轮着上（每锚点一族 ⇒ 天然满足单一族占比与 shape 唯一）
ROT_LONG = [
    "时间线", "流程", "步骤卡", "账本铭牌", "对照", "关系机制", "并置对比", "多栏裁定",
    "情境卡", "卡片矩阵", "阶梯递进", "分支卡", "话术拆解", "配速条", "分层架构", "叙事块",
]

# 可见文字字段（渲染到图上的）；结构字段（样式类名/布尔/数值比例）跳过
SKIP_KEYS = {"tone", "level", "kind", "new", "highlight", "checked", "done", "ratio", "id"}
FORBIDDEN_WORDS = ("课程", "讲师", "学员", "课堂", "授课", "同学们", "分享者")


# ---------------------------------------------------------------------------
# LLM 调用 & JSON 解析（带重试 / 超时）
# ---------------------------------------------------------------------------

def llm(prompt: str, retries: int = 3, timeout: int = 300) -> str:
    """MiniMax-M3（非 thinking）调用；超时/异常退避重试。"""
    last = None
    for i in range(retries):
        try:
            with ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(call_vision, prompt, [], MODEL)
                return fut.result(timeout=timeout)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError("LLM 失败: %s" % str(last)[:200])


def _try_load(cand: str):
    try:
        return json.loads(cand)
    except Exception:  # noqa: BLE001
        pass
    c2 = re.sub(r",\s*([}\]])", r"\1", cand)
    try:
        return json.loads(c2)
    except Exception:  # noqa: BLE001
        return None


def parse_json_obj(raw: str):
    """从 LLM 输出里稳健地取一个 JSON 对象（剥围栏 / 截首尾大括号 / 去尾逗号 / raw_decode）。"""
    if not raw:
        return None
    s = raw.strip()
    s = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", s)
    s = re.sub(r"\s*```\s*$", "", s)
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j <= i:
        return None
    cand = s[i:j + 1]
    obj = _try_load(cand)
    if isinstance(obj, dict):
        return obj
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", s):
        sub = s[m.start():]
        try:
            obj, _ = dec.raw_decode(sub)
            if isinstance(obj, dict):
                return obj
        except Exception:  # noqa: BLE001
            obj = _try_load(sub[:sub.rfind("}") + 1]) if "}" in sub else None
            if isinstance(obj, dict):
                return obj
    return None


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def one_line(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def squash(text: str) -> str:
    return re.sub(r"\s+", "", str(text or ""))


def norm(text: str) -> str:
    return cvd._norm(text or "")


def pick_design(family: str, used: set[str]) -> str:
    """从池里取一条该族未用过的形态说明；用尽后追加「之N」保证唯一。"""
    pool = DESIGN_POOL.get(family) or [f"{family}定制版式"]
    for d in pool:
        if d not in used:
            used.add(d)
            return d
    k = 2
    while True:
        cand = f"{pool[0]}之{k}"
        if cand not in used:
            used.add(cand)
            return cand
        k += 1


def collect_visible(obj, out: list[str]) -> None:
    """递归收集 data 里的可见文字（跳过结构字段；edges 只取第 3 项关系词）。"""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k) in SKIP_KEYS:
                continue
            if str(k) == "edges":
                for e in (v or []):
                    if isinstance(e, (list, tuple)) and len(e) > 2 and str(e[2]).strip():
                        out.append(str(e[2]).strip())
                continue
            collect_visible(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            collect_visible(v, out)
    elif isinstance(obj, str):
        s = obj.strip()
        if s:
            out.append(s)


def extract_data(ftype: str, d: dict) -> dict:
    """把 LLM 放错位置的 data 收回来：顶层直接给 cards/steps/... 或 data 是 list。"""
    data = d.get("data")
    req = rf.REQUIRED_DATA.get(ftype, ())
    if isinstance(data, dict) and data:
        # 顶层给了必填键、data 里缺 ⇒ 补齐
        for k in req:
            if k not in data and k in d:
                data[k] = d[k]
        return data
    if isinstance(data, list):
        for k in req:
            if k in ("cards", "steps", "nodes", "plaques", "bars", "segments",
                     "chips", "layers", "blocks", "path", "rows"):
                return {k: data}
    cand = {k: d[k] for k in req if k in d}
    return cand if cand else (data if isinstance(data, dict) else {})


def clean_data(ftype: str, data) -> dict:
    """轻量归一：字符串步骤转 dict，保证各族 builder 不因类型崩。"""
    if not isinstance(data, dict):
        return {}
    if ftype in ("流程", "阶梯递进"):
        out = []
        for s in data.get("steps") or []:
            if isinstance(s, dict):
                out.append(s)
            elif isinstance(s, str) and s.strip():
                out.append({"label": s.strip()} if ftype == "流程" else {"label": s.strip()})
        data["steps"] = out
    elif ftype == "步骤卡":
        out = []
        for s in data.get("steps") or []:
            if isinstance(s, dict):
                out.append(s)
            elif isinstance(s, str) and s.strip():
                out.append({"title": s.strip()})
        data["steps"] = out
    return data


def make_item(ftype: str, d: dict, anchor: str, shape: str, idx: int,
              fixed_source: str | None = None) -> dict:
    """LLM JSON → 契约条目（字段清洗 / 去过程话术 / 截长度）。"""
    title = one_line(d.get("title") or "").strip("《》\"'“”")[:24]
    relation = one_line(d.get("relation") or "")[:120]
    # 图注去过程化：命中「口径 / 原文 / 逐字 / 本图」等话术一律置空（宁可不显示图注）
    caption = sanitize_caption(one_line(d.get("caption") or d.get("note") or ""))
    insight = sanitize_insight(one_line(d.get("insight") or "")[:120], fallback=relation)
    source = one_line(fixed_source if fixed_source is not None else (d.get("source") or ""))
    # LLM 放的 data 位置可能不对（顶层 / list）⇒ 回收
    if isinstance(d, dict):
        d = dict(d, data=extract_data(ftype, d))
    data = clean_data(ftype, d.get("data") if isinstance(d.get("data"), dict) else {})
    return {
        "id": "lf-%02d" % (idx + 1),
        "type": ftype,
        "shape": shape,
        "title": title,
        "relation": relation,
        "caption": caption,
        "insight": insight,
        "source": source,
        "anchor": anchor,
        "data": data,
    }


def validate_item(item: dict, origin: str, heads=None, must_in_md: str | None = None,
                  check_branch_in_source: bool = False) -> list[str]:
    """逐条自校验：返回错误列表（空 = 合格）。"""
    errs: list[str] = []
    ftype = str(item.get("type") or "")
    if ftype not in rf.FIG_TYPES:
        errs.append("type 不在 24 族里: %s" % ftype)
        return errs
    shape = str(item.get("shape") or "")
    fam, sep, design = shape.partition(SEP)
    if not sep or fam.strip() != ftype or len(design.strip()) < 6:
        errs.append('shape 必须是 "族名｜形态说明"（形态说明≥6字）')
    if len(design.strip()) > 40:
        errs.append("shape 形态说明过长")
    title = str(item.get("title") or "")
    if not title or len(title) > 24:
        errs.append("title 为空或 >24 字（当前 %d）" % len(title))
    rel = str(item.get("relation") or "")
    if not (8 <= len(squash(rel)) <= 120):
        errs.append("relation 须 8–120 字（当前 %d）" % len(squash(rel)))
    cap = str(item.get("caption") or "")
    for tag in note_problems(cap):
        errs.append("caption 含笔记处理过程话术（%s），必须删除或留空" % tag)
    ins = str(item.get("insight") or "")
    if not ins or len(ins) > 120:
        errs.append("insight 为空或 >120 字（当前 %d）" % len(ins))
    for tag in note_problems(ins):
        errs.append("insight 含笔记处理过程话术（%s），改为业务结论" % tag)
    src = str(item.get("source") or "")
    if not src:
        errs.append("source 为空")
    elif "\n" in src:
        errs.append("source 含换行（必须单行连续子串）")
    elif src not in origin:
        errs.append("source 不是原文逐字子串")
    if must_in_md is not None and src and src not in must_in_md:
        errs.append("source 未逐字出现在骨架 md（R12）")
    anchor = str(item.get("anchor") or "")
    if not anchor:
        errs.append("anchor 为空")
    elif heads is not None and anchor not in heads:
        errs.append("anchor 不是文中存在的标题/锚点行: %s" % anchor[:24])

    # data 可见文字逐字（粒度比 V8 更严：全族覆盖）
    vis: list[str] = []
    collect_visible(item.get("data"), vis)
    onorm = norm(origin)
    bad = []
    for v in vis:
        nv = norm(v)
        if nv and nv not in onorm:
            bad.append(v[:20])
    if bad:
        errs.append("data 可见文字非原文逐字: " + "; ".join(bad[:5]))

    # 分支卡：title 必须是 source 的逐字子串（S5）
    if ftype == "分支卡" and check_branch_in_source:
        cards = (item.get("data") or {}).get("cards") or []
        if not isinstance(cards, list) or len(cards) < 2:
            errs.append("分支卡 cards < 2")
        else:
            snorm = squash(src)
            for c in cards:
                tt = ""
                if isinstance(c, dict):
                    tt = str(c.get("title") or c.get("desc") or "")
                elif isinstance(c, str):
                    tt = c
                if not tt or squash(tt) not in snorm:
                    errs.append("分支卡 title 未在 source 中逐字出现: %s" % tt[:16])

    # 渲染器校验 + 实际渲染结果审计（V1–V17）
    try:
        spec = rf._build_specs([dict(item, anchor="")], origin)[0]
        err = rf.validate_spec(spec)
        if err:
            errs.append("validate_spec: " + err)
        else:
            html = rf.render_figure(spec)
            if not html:
                errs.append("渲染为空（该族无 builder）")
            else:
                for p in cvd.audit_figures(html, origin):
                    rules = "/".join(sorted(set(p["rules"])))
                    errs.append("%s: %s" % (rules, "；".join(p["reasons"])))
    except Exception as e:  # noqa: BLE001
        errs.append("渲染异常: %s" % str(e)[:120])
    return errs


# ---------------------------------------------------------------------------
# 源文结构解析
# ---------------------------------------------------------------------------

HEAD_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def parse_sections(md: str) -> list[dict]:
    """按标题切节：body = 直到下一个同级或更高级标题（含子级标题行）。"""
    lines = md.splitlines()
    heads = []
    for i, ln in enumerate(lines):
        m = HEAD_RE.match(ln)
        if m and m.group(1) != "#":
            heads.append((i, len(m.group(1)), m.group(2).strip()))
    out = []
    for k, (i, lv, title) in enumerate(heads):
        j = i + 1
        while j < len(lines):
            m = HEAD_RE.match(lines[j])
            if m and len(m.group(1)) <= lv:
                break
            j += 1
        out.append({
            "line": i, "level": lv, "title": title, "raw": lines[i],
            "body": "\n".join(lines[i + 1:j]).strip(),
        })
    return out


def heading_set(md: str) -> set[str]:
    return {m.group(2).strip() for m in (HEAD_RE.match(l) for l in md.splitlines()) if m and m.group(1) != "#"}


# ---------------------------------------------------------------------------
# 图元内容提示词
# ---------------------------------------------------------------------------

PROMPT = """你在为一份整理好的中文长文设计「图元契约」里的一张图。

章节锚点：{anchor}
章节正文：
---
{body}
---

指定族：{ftype}
该族 data 结构（字段名必须完全一致）：{contract}
最小规模：{minrule}

只输出一个 JSON 对象（不要 ``` 围栏、不要解释），字段：
{{"title":"结论性短标题(≤24字)","shape":"{ftype}｜{design}",
  "relation":"一句关系或结论(12-60字，不要只罗列标签)",
  "caption":"可选阅读信息：只允许「单位：…」「时间：…」这类，没有就给空字符串 \\"\\"",
  "insight":"1-2 句业务结论(≤100字，把图和本节结论连起来，不写处理过程)",
  "source":"从正文逐字复制的一句原话(15-60字，单行，一字不改)",
  "data":{contract}}}

{note_rules}

硬规则（写错会被门禁判红）：
1. data 里所有可见文字（label / title / desc / value / note / hint / text / time / name / quote 等）
   必须从上面正文里**逐字复制**（短词或短语都行），不得同义改写、不得换算单位、不得加字加括号。
2. 数字与单位必须和正文完全一致；正文没有的数字、人名、机构名一律不要造。
3. title 与 relation 里尽量不出现数字；若出现，必须能在本节正文里逐字找到。
   caption 里不要写「共 N 步 / N 项」这类数量词。
4. source 只能是单行连续片段（不许跨行、不许用省略号或斜杠拼接）。
5. relation 要写「这条图说明了什么关系或结论」，不是图内标签的拼接。
6. {minrule}{extra}
7. 只输出 JSON 对象本身。"""

EXTRA_LONG = {
    "关系机制": "\n7. edges 的每个元素是 [源id, 目标id, 关系词(可省)]，首尾必须是 nodes 里出现过的 id。",
    "闭环流程": "\n7. edges 必须含一对方向相反的边（如 [\"a\",\"b\"] 与 [\"b\",\"a\"]）。",
    "汇流机制": "\n7. edges 必须让 ≥2 个不同来源节点指向同一个终点节点。",
    "分支卡": "\n7. cards 每张的 title 必须逐字出现在 source 里（S5 硬核对），desc / tag 也取自正文。",
    "账本铭牌": "\n7. plaques 的 value 用正文里出现过的数字或短词，label 用原文短语。",
    "实比柱": "\n7. bars 的 value 必须是正文里逐字出现过的数字（可带单位），不能写模糊量（几万/数十）。",
}


def build_prompt(ftype: str, anchor: str, body: str, design: str, extra_rules: str = "") -> str:
    contract, minrule = CATALOG.get(ftype, ('{"label":"…"}', ""))
    extra = EXTRA_LONG.get(ftype, "") + (extra_rules or "")
    return PROMPT.format(
        anchor=anchor, body=body[:4500], ftype=ftype, contract=contract,
        minrule=minrule, design=design, extra=extra,
        note_rules=FIG_NOTE_PROMPT_RULES,
    )


# ---------------------------------------------------------------------------
# 确定性兜底（LLM 重试仍不合格时）
# ---------------------------------------------------------------------------

PUNCT_SPLIT = re.compile(r"[，。；：、,;:!?！？\n]+")
END_PUNCT = "。！？!?；;：:”」）)】"


def prose_lines(body: str, origin: str) -> list[str]:
    """抽可用的散文原句候选（无序列表/表格/引用/标题/代码行）。"""
    out = []
    for ln in body.splitlines():
        s = ln.strip()
        if len(s) < 12 or len(s) > 90:
            continue
        if s[0] in "#>|!`*":
            continue
        if re.match(r"^(\d+[.)、]|[-+])\s+", s):
            continue
        if "**" in s or "`" in s or "|" in s:
            continue
        if s not in origin:
            continue
        out.append(s)
    return out


def pick_source_line(body: str, origin: str, used: set[str] | None = None) -> str:
    """选一句干净的原文（优先以句末标点收尾、长度 16–80）。"""
    cands = prose_lines(body, origin)
    used = used or set()

    def score(s: str) -> tuple:
        end_ok = 1 if s[-1] in END_PUNCT else 0
        length_ok = 1 if 16 <= len(s) <= 70 else 0
        fresh = 0 if s in used else 1
        return (fresh, end_ok, length_ok, min(len(s), 60))

    if cands:
        cands.sort(key=score, reverse=True)
        return cands[0]
    # 兜底：从任一原文行切一段（切片仍是逐字子串）
    for ln in body.splitlines():
        s = ln.strip()
        if len(s) >= 12 and s in origin:
            cut = s[:60]
            if cut[-1] not in END_PUNCT:
                for k in range(len(cut) - 1, 10, -1):
                    if cut[k] in END_PUNCT:
                        cut = cut[:k + 1]
                        break
                if len(cut) >= 40:
                    cut = cut[:30]
            return cut
    return ""


# v5.7: 纯连接词/口头过渡分句不能当图元条目的「一步」（如流程兜底里的「例如」）
FILLER_CLAUSES = frozenset({
    "例如", "比如", "譬如", "也就是说", "换句话说", "同时", "另外", "此外",
    "因此", "所以", "但是", "不过", "而且", "并且", "然后", "接着", "最后",
})


def split_clauses(text: str, origin: str, min_len: int = 2, max_len: int = 18) -> list[str]:
    """把一句原文按标点拆成原文逐字子串的短语（去重保序，跳过纯连接词）。"""
    out: list[str] = []
    for c in PUNCT_SPLIT.split(text or ""):
        c = c.strip()
        if c in FILLER_CLAUSES:
            continue
        if not (min_len <= len(c) <= max_len):
            continue
        if c in origin and c not in out:
            out.append(c)
    return out


def slice_three(text: str) -> list[str]:
    """把一句原文均切成 3 个连续子串（保底凑够条目数；每个都是原文子串）。"""
    s = (text or "").strip()
    if len(s) < 6:
        return [s] if s else []
    parts = [s[: len(s) // 3].strip(), s[len(s) // 3: 2 * len(s) // 3].strip(), s[2 * len(s) // 3:].strip()]
    return [p for p in parts if p]


def fallback_item(ftype: str, anchor: str, body: str, origin: str, idx: int, shape: str,
                  source: str | None = None) -> dict | None:
    """确定性兜底：优先保持原族（流程 / 账本铭牌 / 分支卡 / 叙事块 / 情境卡），否则叙事块。"""
    src = source or pick_source_line(body, origin)
    if not src or src not in origin:
        return None
    clauses = split_clauses(src, origin)
    if len(clauses) < 2:
        clauses = [c for c in split_clauses(body, origin) if c != src]
    base = {
        "id": "lf-%02d" % (idx + 1),
        "type": ftype,
        "shape": shape,
        "title": "要点梳理",
        "relation": "这组要点共同构成一个完整判断",
        "caption": "",
        "insight": "",  # 末尾统一回填为 relation（validate_item 要求非空）
        "source": src,
        "anchor": anchor,
    }
    if ftype == "流程":
        # v5.7: 不再用 slice_three 硬切（会切断词中，出现「…规模和利 / 润规模同步…」）；
        # 标点切不出 ≥3 条 ⇒ 放弃本族，由调用方退叙事块（宁缺毋滥）。
        labels = clauses[:5]
        if len(labels) < 3:
            return None
        d = dict(base, data={"steps": [{"label": x} for x in labels]})
        d["title"] = "按先后顺序串联的环节"
        d["relation"] = "各环节按先后顺序串联，形成一条可执行主线"
    elif ftype == "账本铭牌":
        vals = clauses[:6]
        if len(vals) < 3:
            return None
        d = dict(base, data={"plaques": [{"value": v, "label": v} for v in vals[:3]]})
        d["title"] = "关键要点铭牌"
        d["relation"] = "三块铭牌分别对应三个关键表述，并列呈现便于对照"
    elif ftype == "分支卡":
        titles = clauses[:2]
        if len(titles) < 2:
            return None
        d = dict(base, data={"cards": [
            {"title": titles[0], "tone": "no"},
            {"title": titles[1], "tone": "ok"},
        ]})
        d["title"] = "给出的两条判定分支"
        d["relation"] = "两条分支条件来自同一句表述，对应不同的判断方向"
    elif ftype == "叙事块":
        d = dict(base, data={"quote": src})
        d["title"] = "原话摘录"
        d["relation"] = "这段表述点出了本节要处理的核心问题与判断依据"
    elif ftype == "情境卡":
        chips = clauses[:4]
        if len(chips) < 2:
            return None
        d = dict(base, data={"chips": [{"label": c, "text": c} for c in chips[:3]]})
        d["title"] = "原文提到的几个关键情境"
        d["relation"] = "这些情境标签都出自原文，放在一起能看清适用场景"
    elif ftype in ("叙事块", "情境卡"):
        pass  # 上面已处理
    else:
        # 其他族不在这里硬换族 —— 由调用方用 pick_design 取唯一的叙事块/情境卡 shape 再兜底
        return None
    # v5.7: insight 兜底 = relation（不允许留空，validate_item/V15 要求结论段；也不再写通用套话）
    d["insight"] = d["relation"]
    # 兜底也过一遍自校验
    errs = validate_item(d, origin)
    return d if not errs else None


# ---------------------------------------------------------------------------
# 单锚点生成（带反馈重试）
# ---------------------------------------------------------------------------

def gen_one(ftype: str, anchor: str, body: str, origin: str, idx: int, shape: str,
            fixed_source: str | None = None, must_in_md: str | None = None,
            check_branch: bool = False, heads=None, extra_rules: str = "") -> dict | None:
    design = shape.partition(SEP)[2]
    prompt = build_prompt(ftype, anchor, body, design, extra_rules)
    for attempt in range(3):
        try:
            raw = llm(prompt)
        except Exception as e:  # noqa: BLE001
            print("[fig %02d %s] LLM 失败: %s" % (idx + 1, ftype, str(e)[:100]), file=sys.stderr)
            time.sleep(2)
            continue
        d = parse_json_obj(raw)
        if not isinstance(d, dict):
            fb = ("\n\n上一版输出无法解析成 JSON 对象。请只输出一个合法 JSON 对象，"
                  "不要任何解释或围栏。")
            prompt = build_prompt(ftype, anchor, body, design, extra_rules) + fb
            continue
        item = make_item(ftype, d, anchor, shape, idx, fixed_source=fixed_source)
        # source 不是逐字子串时先自动接地（取该节里一句原文），避免无谓重试
        if fixed_source is None and item["source"] not in origin:
            grounded = pick_source_line(body, origin)
            if grounded:
                item["source"] = grounded
        errs = validate_item(item, origin, heads=heads, must_in_md=must_in_md,
                             check_branch_in_source=check_branch)
        if not errs:
            return item
        print("[fig %02d %s] 第%d版不合格：%s" % (idx + 1, ftype, attempt + 1, " | ".join(errs)[:260]),
              file=sys.stderr)
        prompt = build_prompt(ftype, anchor, body, design, extra_rules) + (
            "\n\n上一版 JSON 被门禁判红，原因：\n- " + "\n- ".join(errs[:8]) +
            "\n请逐条修正后重新只输出一个 JSON 对象（字段名与 data 结构保持不变）。"
        )
    return None


# ---------------------------------------------------------------------------
# 长文主流程
# ---------------------------------------------------------------------------

def default_target(md: str) -> int:
    req = rf.density_requirement(md)["required"]
    if req >= 16:
        return 16
    return max(14, req)


def pick_anchors(secs: list[dict], target: int) -> list[dict]:
    """优先覆盖全部 H3（### 模块）；不足时从「独立 H4 小节 + 无子 H3 的 H2」均匀补位
    （不用带子 H3 的 H2 —— 那会和已选 H3 内容重叠）。"""
    h3 = [s for s in secs if s["level"] == 3 and len(s["body"]) >= 40]
    fill_pool = []
    for s in secs:
        if s["level"] == 4 and len(s["body"]) >= 250:
            fill_pool.append(s)
        elif s["level"] == 2 and len(s["body"]) >= 80:
            if not any(re.match(r"^###\s", ln) for ln in s["body"].splitlines()):
                fill_pool.append(s)

    def sample(arr: list[dict], k: int) -> list[dict]:
        if k <= 0 or not arr:
            return []
        if k >= len(arr):
            return list(arr)
        if k == 1:
            return [arr[0]]
        return [arr[round(i * (len(arr) - 1) / (k - 1))] for i in range(k)]

    if len(h3) >= target:
        picks = sample(h3, target)
    else:
        picks = list(h3) + sample(fill_pool, target - len(h3))
    picks.sort(key=lambda s: s["line"])
    return picks


def main() -> int:
    if len(sys.argv) < 3:
        raise SystemExit("usage: _longfigs_gen_v52.py <src_md> <spec_out.json> [n_target]")
    src = Path(sys.argv[1])
    out = Path(sys.argv[2])
    md = src.read_text(encoding="utf-8")
    heads = heading_set(md)
    secs = parse_sections(md)
    target = int(sys.argv[3]) if len(sys.argv) > 3 else default_target(md)
    target = max(1, min(20, target))
    picks = pick_anchors(secs, target)
    if not picks:
        raise SystemExit("没有可用锚点")

    # 预先按顺序分族 + 定 shape（同族唯一）
    used_designs: dict[str, set[str]] = {}
    jobs = []
    for i, sec in enumerate(picks):
        fam = ROT_LONG[i % len(ROT_LONG)]
        design = pick_design(fam, used_designs.setdefault(fam, set()))
        jobs.append({
            "i": i, "family": fam, "anchor": sec["title"], "body": sec["body"],
            "shape": f"{fam}{SEP}{design}",
        })
    print("[longfigs v5.2] src=%s chars=%d required=%d target=%d anchors=%d" % (
        src.name, rf.count_body_chars(md), rf.density_requirement(md)["required"],
        target, len(jobs)), flush=True)

    workers = int(os.environ.get("LDP_WORKERS", "4"))

    def work(job):
        item = gen_one(
            job["family"], job["anchor"], job["body"], md, job["i"], job["shape"],
            heads=heads, check_branch=True,
        )
        return job, item

    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(work, jobs))

    figs: list[dict] = []
    for job, item in results:
        if item is not None:
            figs.append(item)
            continue
        # 兜底：先尝试保持原族，再退叙事块/情境卡
        fb = fallback_item(job["family"], job["anchor"], job["body"], md, job["i"], job["shape"])
        if fb is None:
            used = used_designs.setdefault("叙事块", set())
            shp = "叙事块%s%s" % (SEP, pick_design("叙事块", used))
            fb = fallback_item("叙事块", job["anchor"], job["body"], md, job["i"], shp)
        if fb is None and job["family"] in ("流程", "账本铭牌", "分支卡"):
            fb = fallback_item(job["family"], job["anchor"], job["body"], md, job["i"], job["shape"])
        if fb is None:
            print("[longfigs] 丢弃锚点 %s（LLM 与兜底均不合格）" % job["anchor"], file=sys.stderr)
            continue
        print("[longfigs] 兜底: anchor=%s family=%s" % (job["anchor"], fb["type"]))
        figs.append(fb)

    # 后置：锚点唯一 / id 唯一 / 族占比 ≤60%
    seen_anchor = set()
    uniq = []
    for f in figs:
        if f["anchor"] in seen_anchor or f["anchor"] not in heads:
            continue
        seen_anchor.add(f["anchor"])
        uniq.append(f)
    figs = uniq
    for k, f in enumerate(figs):
        f["id"] = "lf-%02d" % (k + 1)
    if figs:
        counts = Counter(f["type"] for f in figs)
        total = len(figs)
        # 超出 60% 的族改成确定性情境卡（换锚点不变，只换图型）
        over = {t for t, c in counts.items() if c / total > 0.6}
        if over:
            for job in jobs:
                if job["anchor"] not in seen_anchor:
                    continue
                f = next((x for x in figs if x["anchor"] == job["anchor"]), None)
                if f and f["type"] in over:
                    used = used_designs.setdefault("情境卡", set())
                    fb = fallback_item("情境卡", job["anchor"], job["body"], md, 0,
                                       "情境卡%s%s" % (SEP, pick_design("情境卡", used)))
                    if fb:
                        fb["id"] = f["id"]
                        figs[figs.index(f)] = fb
            counts = Counter(f["type"] for f in figs)
            if any(c / len(figs) > 0.6 for c in counts.values()):
                # 仍超标 ⇒ 删掉超限族多出来的图（宁缺毋滥）
                keep, seen = [], Counter()
                for f in figs:
                    lim = math.floor(len(figs) * 0.6)
                    if seen[f["type"]] >= max(1, lim):
                        continue
                    seen[f["type"]] += 1
                    keep.append(f)
                figs = keep

    figs.sort(key=lambda f: next((s["line"] for s in secs if s["title"] == f["anchor"]), 0))
    for k, f in enumerate(figs):
        f["id"] = "lf-%02d" % (k + 1)

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"figures": figs}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8", newline="\n")
    dist = dict(Counter(f["type"] for f in figs))
    print("[longfigs v5.2] 产出 %d 个图元，族分布 %s" % (len(figs), dist))
    return 0


if __name__ == "__main__":
    sys.exit(main())
