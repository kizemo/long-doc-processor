#!/usr/bin/env python3
"""check_visual_diversity.py — v4.28 P1：图元质量门禁（2026-12-25 P1-3 增 V7–V11）。

Usage:
    python check_visual_diversity.py <figure.md> [--source <origin.md>]
                                     [--recap] [--report <report.md>]

按 references/qa-gates.md「Phase 3 · 图元质量（v4.28 P1）」验收：

V1. 元数据完整性 —— 每个 figure 带齐 5 个 data-visual-* 属性（且非空），覆盖率 100%；
V2. 溯源有效性   —— data-visual-source 必须是源文的**逐字子串**，覆盖率 100%；
V3. 图注覆盖率   —— 每个 figure 必须有 <figcaption>，覆盖率 100%；
V4. 类型多样性   —— 单一 data-visual-type 占比不得 > 60%；
V5. id 唯一性    —— data-visual-id 不得重复；
V6. 位图禁令     —— --recap 模式下图元内不得出现 <img>（recap 坚持零位图）。

V7. 数值一致     —— 图元 data / title / note 里的**数字**必须在 --source 原文里逐字出现；
V8. 关系有据     —— 节点标签 / 边标签 / 步骤标签（≥2 字）必须在原文命中（标点与空白归一化后比对）；
V9. 引用归属     —— 叙事块归属（「— 某人」/「某人认为」形态）必须在原文命中；
V10. 标题图注一致 —— title 里的数量词（如「3 项」「三步」）必须等于 data 实际条目数；
V11. 单位口径一致 —— 图元里的单位（% / 元 / 万 / 亿 / 天 / 个月 / 年 / 次 / 倍 …）
                    必须在原文出现**同种单位**（原文用「万」而图元写「亿」⇒ 命中）。
V12. 图注口径     —— 量化族（实比柱 / 阶梯递进 / 账本铭牌）的图注必须写明口径
                    （单位 / 时间范围 / 概数）；只对量化族生效（对照 / 叙事块无单位语义）。

任一项不过 ⇒ 退出码 1。

**V7–V11 只在提供了 --source 时生效**（没有原文就没有比对基准 ⇒ 按「跳过」处理，
与 V2 同一口径）；**V12 只看图注，与源文无关 ⇒ 始终生效**。V7–V12 命中只把**该图元**
判为「图元错误」并写进报告的清单段，不影响 V1–V6 的判定，也不会让整个文件崩掉。

红线：溯源逐字 · 不伪造关系 · 宁缺毋滥 —— V7–V11 只收紧、不放宽既有判定。
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

FIG_RE = re.compile(r"<figure\b([^>]*)>(.*?)</figure>", re.S | re.I)
ATTR_RE = re.compile(r'(data-visual-[a-z]+)\s*=\s*"([^"]*)"', re.I)
IMG_RE = re.compile(r"<img\b", re.I)
MD_IMG_RE = re.compile(r"!\[[^\]]*\]\([^)]+\)")

REQUIRED_ATTRS = (
    "data-visual-id",
    "data-visual-type",
    "data-visual-title",
    "data-visual-relation",
    "data-visual-source",
)

MAX_TYPE_RATIO = 0.6


def collect_figures(text: str) -> list[dict]:
    out = []
    for m in FIG_RE.finditer(text):
        attrs = {k.lower(): html.unescape(v) for k, v in ATTR_RE.findall(m.group(1))}
        inner = m.group(2)
        note_m = re.search(r"<figcaption\b[^>]*>(.*?)</figcaption>", inner, re.S | re.I)
        note_text = ""
        if note_m:
            note_text = re.sub(r"<[^>]+>", "", note_m.group(1))
            note_text = html.unescape(note_text).strip()
        out.append(
            {
                "attrs": attrs,
                "inner": inner,
                "has_note": "<figcaption" in inner.lower(),
                "note_text": note_text,
                "has_img": bool(IMG_RE.search(inner)),
            }
        )
    return out


# ---------------------------------------------------------------------------
# 轻量 DOM（stdlib html.parser）—— 只为读图元内部的标签文本，不引入第三方依赖
# ---------------------------------------------------------------------------

_VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


class _El:
    """极简元素节点（children 里可以混放 str 文本节点）。"""

    __slots__ = ("tag", "attrs", "children")

    def __init__(self, tag: str, attrs: dict | None = None):
        self.tag = tag
        self.attrs = attrs or {}
        self.children: list = []

    def own_text(self) -> str:
        return "".join(c for c in self.children if isinstance(c, str))

    def text(self) -> str:
        parts: list[str] = []

        def walk(node: "_El") -> None:
            for c in node.children:
                if isinstance(c, str):
                    parts.append(c)
                else:
                    walk(c)

        walk(self)
        return "".join(parts)

    def walk(self):
        """按文档序产出所有后代元素。"""
        for c in self.children:
            if not isinstance(c, str):
                yield c
                yield from c.walk()


class _DomParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _El("#root")
        self._stack = [self.root]

    def _make(self, tag: str, attrs) -> _El:
        return _El(tag, {k.lower(): (v if v is not None else "") for k, v in attrs})

    def handle_starttag(self, tag, attrs):
        el = self._make(tag, attrs)
        self._stack[-1].children.append(el)
        if tag not in _VOID_TAGS:
            self._stack.append(el)

    def handle_startendtag(self, tag, attrs):
        self._stack[-1].children.append(self._make(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self._stack) - 1, 0, -1):
            if self._stack[i].tag == tag:
                del self._stack[i:]
                return

    def handle_data(self, data):
        self._stack[-1].children.append(data)


def _parse_fragment(fragment: str) -> _El:
    parser = _DomParser()
    try:
        parser.feed(fragment)
        parser.close()
    except Exception:
        pass  # 片段不完整时不抛错 —— 门禁不得因解析失败而崩掉
    return parser.root


def _class_list(el: _El) -> set[str]:
    return set(el.attrs.get("class", "").split())


def _find_by_class(root: _El, cls: str) -> list[_El]:
    return [el for el in root.walk() if cls in _class_list(el)]


def _body_elements(root: _El):
    """产出图元正文元素（跳过 <figcaption> —— 图注单独判，不参与标签/归属扫描）。"""
    for el in root.walk():
        if el.tag == "figcaption":
            continue
        yield el


# ---------------------------------------------------------------------------
# 归一化与取词
# ---------------------------------------------------------------------------

# 归一化：只保留字母 / 数字 / 汉字 / 下划线（去掉标点、空白、箭头、省略号）
_NORM_RE = re.compile(r"[^\w]+", re.UNICODE)

# 数字 token（不含单位，便于「数值」与「单位」分开判）
_NUM_RE = re.compile(r"\d+(?:\.\d+)?")

# 计量单位（**不含**「个/条/项/张」这类计数词 —— 计数词口径松，误判风险高）
_UNITS = (
    "%|％|‰|万元|亿元|个月|元|万|亿|天|日|年|月|次|倍|台|件|人|家|小时|分钟|秒"
)
# 中文数词只认「白名单量词」——「一次性」「生日」「工作日」这类**词汇型**组合里的
# 数词+单位不是计量（V11 误判源）。收窄只作用在**图元侧**（strict_cn=True）；
# 源文侧仍按全量单位收 —— 源文是「证据侧」，多认单位只会少误报，不放宽红线。
_CN_UNITS_ALLOWED = (
    "%|％|‰|万元|亿元|个月|元|万|亿|天|年|月|倍|台|件|人|家|小时|分钟|秒"
)
_ASCII_UNIT_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?\s*(" + _UNITS + r")")
_CN_UNIT_RE = re.compile(r"[零一二三四五六七八九十两]{1,3}\s*(" + _UNITS + r")")
_CN_UNIT_STRICT_RE = re.compile(
    r"[零一二三四五六七八九十两]{1,3}\s*(" + _CN_UNITS_ALLOWED + r")"
)
# 单位口径归一（万元/亿元 视作 万/亿；个月 视作 月；全角百分号视作 半角）
_UNIT_CANON = {"％": "%", "个月": "月", "万元": "万", "亿元": "亿"}

# 标题里的数量词：「3 项」「三步」「五个层级」……
_COUNT_UNITS = (
    "步骤|阶段|节点|关系|个月|张|根|块|步|项|条|个(?!月)|点|层|段|组|轮|牌|行|类"
)
_COUNT_RE = re.compile(r"([0-9]{1,4}|[零一二三四五六七八九十两]{1,3})\s*(" + _COUNT_UNITS + r")")
# 歧义量词：「三阶段推进」「两轮复盘」「三个月」在没有「共 / 合计」这类引导词时
# **不表示总数**（V10 误判源）⇒ 引导词缺失时不参与总数比对。
_COUNT_AMBIGUOUS_UNITS = {"步骤", "阶段", "节点", "关系", "个月", "点", "轮"}

_CN_DIGITS = {
    "零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}


def _norm(text: str) -> str:
    """归一化：去标点与空白（比对用，避免「逐字」被排版差异误伤）。"""
    return _NORM_RE.sub("", text or "")


def _canon_unit(unit: str) -> str:
    return _UNIT_CANON.get(unit, unit)


def _units_in(text: str, strict_cn: bool = False) -> set[str]:
    """抽取文本里的计量单位。

    strict_cn=True（图元侧）：中文数词只认白名单量词 —— 「一次性」「工作日」这类
    词汇型组合不是计量，判红是误伤。strict_cn=False（源文侧）：按全量单位收。
    """
    text = text or ""
    units = {_canon_unit(m.group(1)) for m in _ASCII_UNIT_RE.finditer(text)}
    cn_re = _CN_UNIT_STRICT_RE if strict_cn else _CN_UNIT_RE
    units |= {_canon_unit(m.group(1)) for m in cn_re.finditer(text)}
    return units


def _numbers_in(text: str) -> set[str]:
    return set(_NUM_RE.findall(text or ""))


def _cn_to_int(text: str) -> int | None:
    if text.isdigit():
        return int(text)
    if "十" in text:
        left, _, right = text.partition("十")
        tens = _CN_DIGITS.get(left, 1) if left else 1
        ones = _CN_DIGITS.get(right, 0) if right else 0
        return tens * 10 + ones
    if len(text) == 1 and text in _CN_DIGITS:
        return _CN_DIGITS[text]
    return None


# 数量词前的引导词（「共 5 项」里的「共」）—— 只有这些前缀时数量词才代表「总数」
_LEADIN_RE = re.compile(r"^[共共计合含有的]{0,4}$")

# 标签拆分符：图元里「采集温度 · 采集振动」这类并列标签要**逐项**比对，
# 否则拼接后的整串在原文里找不到（原文是表格，逐格分开的）⇒ 假阳性。
_LABEL_SPLIT_RE = re.compile(r"[·、,，;；/／|]+")


def _count_phrases(text: str) -> list[tuple[int, str]]:
    """抽取标题/图注里的**总数**型数量词，返回 [(数值, 单位词), ...]。

    只认「总数」形态：数量词前面不得有别的字（最多允许「共 / 共计 / 合计 / 含」这类
    引导词），序数形态（「第 3 步」）不算 —— 否则「第一步」会被当成「共 1 步」而误判。
    **歧义量词**（阶段 / 轮 / 个月 / 节点 / 关系 / 点 / 步骤）还要求**有**引导词 ——
    「三阶段推进」「两轮复盘」不是「共 3 个」的总数量词（V10 误判源）。
    """
    out = []
    for m in _COUNT_RE.finditer(text or ""):
        prefix = (text[: m.start()]).strip()
        has_leadin = bool(prefix) and bool(_LEADIN_RE.match(prefix))
        if prefix and not has_leadin:
            continue
        if m.group(2) in _COUNT_AMBIGUOUS_UNITS and not has_leadin:
            continue
        value = _cn_to_int(m.group(1))
        if value is not None:
            out.append((value, m.group(2)))
    return out


def _count_outside_defs(root: "_El", tag: str) -> int:
    """统计 <defs> 之外的指定标签数 —— SVG 箭头 marker 里的 <path> 不是「边」。"""
    inside = set()
    for d in [el for el in root.walk() if el.tag == "defs"]:
        for el in d.walk():
            inside.add(id(el))
    return sum(1 for el in root.walk() if el.tag == tag and id(el) not in inside)


# ---------------------------------------------------------------------------
# 图元断言素材抽取（按族）
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# P3 新增 8 族的断言素材抽取（v4.34）—— 新族不能成为门禁盲区
# ---------------------------------------------------------------------------

def _new_family_claims(ftype: str, root: "_El"):
    """P3 新增 8 族（阶梯递进 / 闭环流程 / 汇流机制 / 辐射拓扑 / 卡片矩阵 /
    实比柱 / 上下文块 / 路径链）的**标签**与**主条目数**。

    这 8 族只走显式 --spec（不参与自动发现，防止伪造关系），但**照样过
    V8（标签溯源）/ V10（标题数量词 == 实际条目数）** —— 否则作者在 spec 里
    写错标签不会有任何门禁发现。
    返回 (labels, count, count_units)；该族不适用时返回 None。
    """
    def texts(cls: str) -> list[str]:
        return [e.text().strip() for e in _find_by_class(root, cls)]

    if ftype == "阶梯递进":
        return (texts("fig-stair-label"),
                len(_find_by_class(root, "fig-stair-step")),
                {"步", "阶段", "项", "条", "个"})
    if ftype == "闭环流程":
        return (texts("fig-loop-label") + texts("fig-loop-elabel"),
                len(_find_by_class(root, "fig-loop-node")),
                {"节点", "环节", "步", "项", "个"})
    if ftype == "汇流机制":
        return (texts("fig-conf-label") + texts("fig-conf-sink-label")
                + texts("fig-conf-elabel"),
                len(_find_by_class(root, "fig-conf-src")),
                {"来源", "分支", "节点", "项", "个"})
    if ftype == "辐射拓扑":
        return (texts("fig-hub-core-label") + texts("fig-hub-spoke-label"),
                len(_find_by_class(root, "fig-hub-spoke")),
                {"分支", "叶", "节点", "项", "个"})
    if ftype == "卡片矩阵":
        return (texts("fig-card-title"),
                len(_find_by_class(root, "fig-card")),
                {"卡", "项", "个", "张"})
    if ftype == "实比柱":
        return (texts("fig-rbar-label"),
                len(_find_by_class(root, "fig-rbar")),
                {"根", "柱", "项", "条", "个"})
    if ftype == "上下文块":
        return (texts("fig-ctxblock-label"),
                len(_find_by_class(root, "fig-ctxblock")),
                {"块", "段", "项", "个"})
    if ftype == "路径链":
        return (texts("fig-path-label"),
                len(_find_by_class(root, "fig-path-node")),
                {"节点", "步", "段", "项", "个"})
    return None


# 各族的「主条目数」与可接受的数量词（V10 用；拿不准的族不给 count ⇒ 跳过）
def _extract_claims(fig: dict) -> dict:
    """从图元内部 HTML 抽出 V7–V11 需要的断言素材。

    返回 {"type", "text", "labels", "attributions", "count", "count_units"}：
      labels       —— 节点标签 / 边标签 / 步骤标签（V8）
      attributions —— 归属文本（V9）
      count        —— 主条目数（V10，None = 不判）
      text         —— data + title + relation + note 的全量文本（V7 / V11）
    """
    attrs = fig["attrs"]
    ftype = attrs.get("data-visual-type", "")
    root = _parse_fragment(fig["inner"])

    title = attrs.get("data-visual-title", "")
    relation = attrs.get("data-visual-relation", "")
    note = fig.get("note_text", "")
    # 用 \n 分隔而不是无分隔拼接：相邻兄弟元素（「ROI 增加 0.2」+「50 元」）无分隔
    # 会被拼成假数字「0.250」⇒ V7 假阳性（v4.33 既存债，本轮修掉）。
    body = "\n".join(el.text() for el in _body_elements(root) if el.tag in ("div", "p", "li", "span", "h4"))
    text = "\n".join(x for x in (title, relation, note, body) if x)

    labels: list[str] = []
    attributions: list[str] = []
    count: int | None = None
    count_units: set[str] = set()

    if ftype == "时间线":
        # SVG 时间线：时间字号 19 / 标签字号 15（见 render_figures.svg_timeline）
        texts = [e for e in root.walk() if e.tag == "text"]
        labels = [e.text().strip() for e in texts if e.attrs.get("font-size") == "15"]
        count = len([e for e in texts if e.attrs.get("font-size") == "19"])
        count_units = {"个", "点", "节点", "项", "条"}
    elif ftype == "流程":
        texts = [e for e in root.walk() if e.tag == "text"]
        labels = [e.text().strip() for e in texts if e.attrs.get("font-size") == "15"]
        count = len([e for e in root.walk() if e.tag == "rect"])
        count_units = {"步", "步骤", "项", "条", "点"}
    elif ftype == "关系机制":
        texts = [e for e in root.walk() if e.tag == "text"]
        labels = [e.text().strip() for e in texts if e.attrs.get("font-size") in ("14", "12")]
        count = _count_outside_defs(root, "path")  # 箭头 marker 的 <path> 不算「边」
        count_units = {"边", "关系", "条"}
    elif ftype == "对照":
        two = _find_by_class(root, "fig-two")
        items: list[str] = []
        if two:
            sides = [c for c in two[0].children if isinstance(c, _El)]
            side_counts = []
            for side in sides:
                its = [e.text().strip() for e in side.walk() if "it" in _class_list(e)]
                items.extend(its)
                side_counts.append(len(its))
            if side_counts and len(set(side_counts)) == 1:
                count = side_counts[0]
        labels = items
        count_units = {"项", "条", "个"}
    elif ftype == "账本铭牌":
        plaques = _find_by_class(root, "fig-plaque")
        for plaque in plaques:
            for cls in ("l", "n"):
                els = _find_by_class(plaque, cls)
                if els:
                    labels.append(els[0].text().strip())
        count = len(plaques)
        count_units = {"块", "项", "条", "个", "牌"}
    elif ftype == "分层架构":
        layers = _find_by_class(root, "fig-layer")
        for layer in layers:
            for cls in ("nm", "it"):
                els = _find_by_class(layer, cls)
                if els:
                    labels.append(els[0].text().strip())
        count = len(layers)
        count_units = {"层"}
    elif ftype == "步骤卡":
        ols = _find_by_class(root, "fig-steps")
        steps: list[str] = []
        if ols:
            for li in ols[0].children:
                if not isinstance(li, _El) or li.tag != "li":
                    continue
                st = _find_by_class(li, "st")
                steps.append(st[0].text().strip() if st else li.text().strip())
        labels = steps
        count = len(steps)
        count_units = {"步", "步骤", "项", "条", "个"}
    elif ftype == "叙事块":
        ats = _find_by_class(root, "at")
        for el in ats:
            attributions.append(el.text().strip())

    # 通用归属形态扫描：「— 某人」「某某认为」
    for el in _body_elements(root):
        own = el.own_text().strip()
        if not own:
            continue
        m = re.match(r"^[—–\-]{1,2}\s*(.+)$", own)
        if m:
            cand = re.sub(r"(说|表示|指出|认为|提到|强调|坦言)$", "", m.group(1).strip())
            if len(_norm(cand)) >= 2:
                attributions.append(cand)
            continue
        m2 = re.match(r"^(.{2,12}?)(认为|说|表示|指出|提到|强调|坦言)$", own)
        if m2:
            cand = m2.group(1).strip()
            if len(_norm(cand)) >= 2:
                attributions.append(cand)

    # 去重（保持顺序）
    seen = set()
    uniq = []
    for a in attributions:
        if a not in seen:
            seen.add(a)
            uniq.append(a)

    # 计数兜底：抽取不到条目时**不判**（宁缺毋滥）——
    # 不能拿 0 去比标题数量词（那会凭空判错）。
    if count is not None and count <= 0:
        count = None

    # P3 新增 8 族：补标签与条目数（否则新族绕过 V8 / V10 两关）
    if not labels:
        _new = _new_family_claims(ftype, root)
        if _new:
            labels, count, count_units = _new
            if count is not None and count <= 0:
                count = None

    return {
        "type": ftype,
        "text": text,
        "title_text": title,
        "note_text": note,
        "labels": labels,
        "attributions": uniq,
        "count": count,
        "count_units": count_units,
    }


# ---------------------------------------------------------------------------
# V7–V11 判定
# ---------------------------------------------------------------------------

def _check_content_claims(claims: dict, origin: str) -> tuple[list[str], list[str]]:
    """V7–V11：判定单个图元的断言是否忠于原文。

    返回 (命中的规则号, 原因列表)。全部为**机械可判**的口径，宁缺毋滥。
    """
    rules: list[str] = []
    reasons: list[str] = []

    origin_norm = _norm(origin)
    origin_nums = _numbers_in(origin)
    origin_units = _units_in(origin)

    text = claims["text"]

    # V7 数值一致 —— 图元里的数字必须在原文逐字出现
    bad_nums = sorted(_numbers_in(text) - origin_nums)
    if bad_nums:
        rules.append("V7")
        reasons.append("数值未在原文出现：" + ", ".join(bad_nums[:5]))

    # V8 关系有据 —— 节点 / 边 / 步骤标签必须在原文命中（归一化后比对）
    # 并列标签（「采集温度 · 采集振动」）**逐项**比对：原文是表格分格的，
    # 拼起来的整串在原文里必然找不到 ⇒ 不拆分会假阳性。
    bad_labels = []
    for label in claims["labels"]:
        for seg in _LABEL_SPLIT_RE.split(label):
            norm = _norm(seg)
            if len(norm) < 2:
                continue
            if norm not in origin_norm:
                bad_labels.append(seg)
    if bad_labels:
        rules.append("V8")
        reasons.append("标签在原文无依据：" + "; ".join(bad_labels[:3]))

    # V9 引用归属 —— 归属必须在原文命中
    bad_attr = []
    for attr in claims["attributions"]:
        norm = _norm(attr)
        if len(norm) < 2:
            continue
        if norm not in origin_norm:
            bad_attr.append(attr)
    if bad_attr:
        rules.append("V9")
        reasons.append("归属在原文无依据：" + "; ".join(bad_attr[:3]))

    # V10 标题 / 图注与 data 矛盾 —— 只判机械可判的**总数**型数量词
    count = claims["count"]
    count_units = claims["count_units"]
    if count is not None and count_units:
        hit = None
        for src_text in (claims.get("title_text", ""), claims.get("note_text", "")):
            for value, unit in _count_phrases(src_text):
                if unit in count_units and value != count:
                    hit = (value, unit)
                    break
            if hit:
                break
        if hit:
            rules.append("V10")
            reasons.append(
                f"标题/图注数量词「{hit[0]}{hit[1]}」与实际条目数 {count} 不一致"
            )

    # V11 单位口径一致 —— 图元单位必须在原文出现同种单位
    # 图元侧用白名单（strict_cn=True）——「一次性」这类词汇型组合不算「次」单位；
    # 源文侧全量收（源文是证据侧，多认单位只会少误报）。
    bad_units = sorted(u for u in _units_in(text, strict_cn=True) if u not in origin_units)
    if bad_units:
        rules.append("V11")
        reasons.append("单位口径与原文不一致：" + ", ".join(bad_units))

    return rules, reasons


# ---------------------------------------------------------------------------
# V12 · 图注口径检查（v4.34）
# ---------------------------------------------------------------------------

# 只对「量化族」生效 —— 对照 / 叙事块本就没有单位语义，做成全族规则误伤面大。
V12_TYPES = ("实比柱", "阶梯递进", "账本铭牌")
# 口径标记词：命中任一即视为「写明了口径」
_V12_SCOPE_WORDS = (
    "单位", "口径", "时间", "时段", "期间", "截至", "概数", "约", "区间", "范围",
    "最近", "近", "同期", "环比", "同比", "年度", "月度", "每日", "日均", "截至目前",
)


def _check_caption_scope(fig: dict) -> str | None:
    """V12：量化图元必须写明口径（单位 / 时间范围 / 概数）。

    通过返回 None；不通过返回原因（进图元错误清单，不改正文结论）。
    """
    ftype = fig["attrs"].get("data-visual-type", "")
    if ftype not in V12_TYPES:
        return None
    cap = (fig.get("note_text") or "").strip()
    if not cap:
        return "量化图元缺少口径说明（figcaption 为空）"
    if any(w in cap for w in _V12_SCOPE_WORDS):
        return None
    if _units_in(cap):
        return None
    return "图注未写明单位 / 口径 / 时间范围"


def audit_figures(text: str, origin: str | None = None) -> list[dict]:
    """逐图元审计：返回问题清单（供 check_visual_diversity 与 verify_all 共用）。

    每条形如 {"index": 1, "type": "账本铭牌", "rules": ["V7"], "reasons": [...]}。
    origin=None 时只判 V1 / V3 / V12（元数据、图注与口径，不依赖原文）。
    """
    figs = collect_figures(text)
    issues: list[dict] = []
    for i, f in enumerate(figs, 1):
        attrs = f["attrs"]
        rules: list[str] = []
        reasons: list[str] = []

        missing = [a for a in REQUIRED_ATTRS if not attrs.get(a)]
        if missing:
            rules.append("V1")
            reasons.append("缺少属性 " + ", ".join(missing))

        if not f["has_note"]:
            rules.append("V3")
            reasons.append("缺少 <figcaption>")

        # V12 图注口径（与源文无关 ⇒ 没有 --source 也生效）
        v12 = _check_caption_scope(f)
        if v12:
            rules.append("V12")
            reasons.append(v12)

        if origin is not None:
            source = attrs.get("data-visual-source", "")
            if not source or source not in origin:
                rules.append("V2")
                reasons.append("溯源不是原文逐字子串")

            claims = _extract_claims(f)
            v_rules, v_reasons = _check_content_claims(claims, origin)
            rules.extend(v_rules)
            reasons.extend(v_reasons)

        if rules:
            issues.append(
                {
                    "index": i,
                    "id": attrs.get("data-visual-id", ""),
                    "type": attrs.get("data-visual-type", "?"),
                    "source": attrs.get("data-visual-source", ""),
                    "rules": rules,
                    "reasons": reasons,
                }
            )
    return issues


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("input")
    ap.add_argument("--source", default="")
    ap.add_argument("--recap", action="store_true")
    ap.add_argument("--report", default="")
    args = ap.parse_args(argv[1:])

    src = Path(args.input)
    if not src.exists():
        print(f"[FAIL] file not found: {src}")
        return 2
    text = src.read_text(encoding="utf-8", errors="replace")

    origin = None
    if args.source:
        p = Path(args.source)
        if not p.exists():
            print(f"[FAIL] source not found: {p}")
            return 2
        origin = p.read_text(encoding="utf-8", errors="replace")

    figs = collect_figures(text)
    issues: list[str] = []
    lines: list[str] = []
    figure_errors: list[dict] = []

    if not figs:
        print("[INFO] no figure blocks found (nothing to check)")
        print("[OK] check_visual_diversity passed")
        return 0

    per_fig = audit_figures(text, origin)

    # V1 元数据完整性
    missing = []
    for i, f in enumerate(figs):
        for a in REQUIRED_ATTRS:
            if not f["attrs"].get(a):
                missing.append(f"figure#{i + 1} missing {a}")
    if missing:
        issues.append(f"V1: metadata incomplete ({len(missing)}): " + "; ".join(missing[:5]))
    else:
        lines.append(f"V1 metadata: OK ({len(figs)}/{len(figs)})")

    # V2 溯源有效性
    if origin is not None:
        bad = []
        for i, f in enumerate(figs):
            s = f["attrs"].get("data-visual-source", "")
            if not s or s not in origin:
                bad.append(f"figure#{i + 1} source not verbatim")
        if bad:
            issues.append(f"V2: source traceability ({len(bad)}/{len(figs)} failed): "
                          + "; ".join(bad[:5]))
        else:
            lines.append(f"V2 source traceability: OK ({len(figs)}/{len(figs)})")
    else:
        lines.append("V2 source traceability: SKIPPED (no --source)")

    # V3 图注覆盖率
    no_note = [i + 1 for i, f in enumerate(figs) if not f["has_note"]]
    if no_note:
        issues.append(f"V3: figure caption missing in figure(s) {no_note}")
    else:
        lines.append(f"V3 caption coverage: OK ({len(figs)}/{len(figs)})")

    # V4 类型多样性
    types = Counter(f["attrs"].get("data-visual-type", "?") for f in figs)
    total = sum(types.values())
    over = [(t, c) for t, c in types.items() if c / total > MAX_TYPE_RATIO]
    if over:
        detail = ", ".join(f"{t}={c}/{total}" for t, c in over)
        issues.append(f"V4: single visual type exceeds {int(MAX_TYPE_RATIO * 100)}%: {detail}")
    else:
        lines.append("V4 type diversity: OK (" + ", ".join(f"{t}={c}" for t, c in types.items()) + ")")

    # V5 id 唯一性
    ids = [f["attrs"].get("data-visual-id", "") for f in figs]
    dup = [k for k, c in Counter(ids).items() if c > 1]
    if dup:
        issues.append(f"V5: duplicate data-visual-id: {dup}")
    else:
        lines.append(f"V5 id uniqueness: OK ({len(set(ids))} unique)")

    # V6 位图禁令
    if args.recap:
        with_img = [i + 1 for i, f in enumerate(figs) if f["has_img"]]
        md_imgs = MD_IMG_RE.findall(text)
        if with_img or md_imgs:
            issues.append(
                f"V6: recap mode forbids bitmaps (figures with <img>: {with_img}, "
                f"markdown images: {len(md_imgs)})"
            )
        else:
            lines.append("V6 zero-bitmap: OK (recap mode)")

    # V7–V12 图元错误清单（V7–V11 只在有 --source 时生效；V12 只看图注，与源文无关）
    figure_errors = [
        p for p in per_fig
        if any(r in ("V7", "V8", "V9", "V10", "V11", "V12") for r in p["rules"])
    ]
    if origin is not None:
        if figure_errors:
            for p in figure_errors:
                issues.append(
                    f"{'/'.join(sorted(set(p['rules'])))}: figure#{p['index']} "
                    f"(type={p['type']}) " + "; ".join(p["reasons"])
                )
            lines.append(
                f"V7–V12 figure fidelity: {len(figure_errors)}/{len(figs)} figure(s) "
                "judged wrong (see 图元错误清单)"
            )
        else:
            lines.append(f"V7–V12 figure fidelity: OK ({len(figs)}/{len(figs)})")
    else:
        lines.append("V7–V11 figure fidelity: SKIPPED (no --source)")
        if figure_errors:
            for p in figure_errors:
                issues.append(
                    f"V12: figure#{p['index']} (type={p['type']}) "
                    + "; ".join(p["reasons"])
                )
            lines.append(
                f"V12 caption scope: {len(figure_errors)}/{len(figs)} figure(s) judged wrong"
            )
        else:
            lines.append(f"V12 caption scope: OK ({len(figs)}/{len(figs)})")

    report = ["# check_visual_diversity 报告", "", f"- 输入：`{src}`", ""]
    if args.source:
        report.append(f"- 溯源基准：`{args.source}`")
    report.append("")
    report.append("## 明细")
    report.append("")
    for line in lines:
        report.append(f"- {line}")
    report.append("")
    report.append("## 图元错误清单（V7–V12）")
    report.append("")
    if figure_errors:
        for p in figure_errors:
            report.append(
                f"- figure#{p['index']}（type={p['type']}）命中 "
                f"{'、'.join(sorted(set(p['rules'])))}：" + "；".join(p["reasons"])
            )
    else:
        report.append("- 无（所有图元断言均可在原文找到依据）")
    report.append("")
    report.append("## 结论")
    report.append("")
    if issues:
        for issue in issues:
            report.append(f"- FAIL {issue}")
    else:
        report.append("- PASS 全部通过")
    if args.report:
        Path(args.report).write_text("\n".join(report) + "\n", encoding="utf-8", newline="\n")

    for line in lines:
        print(f"[OK] {line}")
    if issues:
        for issue in issues:
            print(f"[FAIL] {issue}")
        return 1
    print("[OK] check_visual_diversity passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
