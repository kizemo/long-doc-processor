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

V7. 数值一致     —— 图元 data / title / relation 里的**数字**必须在 --source 原文里逐字出现
                    （**图注口径句与结论段 fig-insight 是分析性散文，不参与逐字比对**）；
V8. 关系有据     —— 节点标签 / 边标签 / 步骤标签（≥2 字）必须在原文命中（标点与空白归一化后比对）；
V9. 引用归属     —— 叙事块归属（「— 某人」/「某人认为」形态）必须在原文命中；
V10. 标题图注一致 —— title 里的数量词（如「3 项」「三步」）必须等于 data 实际条目数；
V11. 单位口径一致 —— 图元里的单位（% / 元 / 万 / 亿 / 天 / 个月 / 年 / 次 / 倍 …）
                    必须在原文出现**同种单位**（原文用「万」而图元写「亿」⇒ 命中）。
V12. 图注口径     —— 量化族（实比柱 / 阶梯递进 / 账本铭牌）的图注必须写明口径
                    （单位 / 时间范围 / 概数）；只对量化族生效（对照 / 叙事块无单位语义）。

v5.1 P9（2026-12-25）新增 **V13–V17**（深提炼门禁）：

V13. 形态说明一致 —— **新契约图元**（data-visual-design 非空）：data-visual-type 含「｜」时
                    design 必须等于「｜」之后的尾串；type 不含「｜」⇒ 判红。
V14. 关系句质量 —— **新契约图元**：relation 为空 / <8 字 / 是图内标签的拼接或复述 ⇒ 判红。
V15. 深提炼双段 —— **新契约图元**：量化族图注必须带口径词；图元内必须有非空的
                    <div class="fig-insight"> 结论段 ⇒ 否则判红。
V16. token 层完整 —— **新契约图元**：figure 块内不得出现硬编码色值
                    （style="..." / svg fill= / stroke= 里的 #rgb / #rrggbb）⇒ 判红。
V17. 溯源逐段   —— **所有图元**：data-visual-source 先整串逐字比对；整串不在原文时按 " / "
                    拆段，每段各自须是原文逐字子串 ⇒ 任一段不在原文即判红。
V19. 备注去过程化 —— **所有图元**（文档级，v5.5）：图注（figcaption）与结论段（fig-insight）
                    不得出现「本图无数值换算」「文字均取自原文」「均为文中数值」这类
                    笔记处理过程 / 溯源口吻 ⇒ 命中即判红。
V21. 聚合图元逐项有据 —— **role="overview" 的图元**（v5.11）：每一条内容
                    （thesis / metrics / items / path）都必须带 basis，且 basis
                    **逐字命中源文**；条目里的数字必须出现在自己的 basis 内
                    （拦截数字漂移）；缺 basis / 条目数为 0 / 超上限 ⇒ 判红。
                    判定逻辑在 scripts/overview_gate.py（与 recap_density_gate.py 同风格）。
V22. 页面级暗色 token 层 —— **长文页 HTML**（v5.12）：必须有
                    @media (prefers-color-scheme: dark) 暗色块，作用域逐条隔离到
                    body:not(.recap)（recap 页的手动主题开关不受影响）；暗色 token 集合与
                    亮色 :root 完全一致；亮色 CSS 里所有硬编码色选择器暗色块逐条覆盖。
                    判定逻辑在 scripts/dark_token_gate.py。

任一项不过 ⇒ 退出码 1。

**V7–V11 只在提供了 --source 时生效**（没有原文就没有比对基准 ⇒ 按「跳过」处理，
与 V2 同一口径）；**V12 只看图注，与源文无关 ⇒ 始终生效**。V7–V17 命中只把**该图元**
判为「图元错误」并写进报告的清单段，不影响 V1–V6 的判定，也不会让整个文件崩掉。

**迁移原则（P9）**：V13 / V14 / V15 / V16 只对**新契约图元**（`data-visual-design` 非空）
生效 ⇒ 老图元（design 为空）与老产物 / 老夹具**不炸红**；V17 对所有图元生效，但它
**只放宽不收紧**（整串优先，整串不中才拆段逐段逐字）。

红线：溯源逐字 · 不伪造关系 · 宁缺毋滥 —— V7–V17 只收紧、不放宽既有判定。
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

# v5.11：V21「聚合图元逐项有据」的判定逻辑放在独立模块（常量集中、调用点不硬编码）
_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import overview_gate  # noqa: E402
import dark_token_gate  # noqa: E402

try:  # v5.7：图注去过程化策略 + 版式几何估算（与 render_figures 共用）
    from fig_note_policy import BAD_NOTE_PATTERNS, note_problems
    from fig_layout_geom import boxes_overlap, text_bbox
except ImportError:  # 作为包被导入时
    from scripts.fig_note_policy import BAD_NOTE_PATTERNS, note_problems
    from scripts.fig_layout_geom import boxes_overlap, text_bbox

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

# 图元错误清单（报告「图元错误清单（V7–V21）」段）收录的规则
FIGURE_ERROR_RULES = (
    "V7", "V8", "V9", "V10", "V11", "V12",
    "V13", "V14", "V15", "V16", "V17", "V21",
)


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
                "block": m.group(0),
                "start": m.start(),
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


def _is_analytic(el: _El) -> bool:
    """分析性段落（口径句 / 结论句）—— 不参与逐字扫描。

    口径句（figcaption / fig-note）与结论句（fig-insight）是**分析性散文**，
    按设计**不要求**逐字有据 ⇒ 逐字约束（V7–V11 / R10）只管图元**本体标签**。
    判定精确到 class 名（fig-insight / fig-note 及其派生名）——
    **不得**因此跳过图元本体（fig-plaque / fig-two / fig-br 等）。
    """
    if el.tag == "figcaption":
        return True
    for c in _class_list(el):
        if c.startswith("fig-insight") or c.startswith("fig-note"):
            return True
    return False


def _skip_ids(el: _El) -> set[int]:
    """el 及其全部后代的 id 集合（跳过整棵子树，避免子树里的文本被单独收集）。"""
    ids = {id(el)}
    for d in el.walk():
        ids.add(id(d))
    return ids


def _body_elements(root: _El):
    """产出图元正文元素（跳过 <figcaption> 与分析性段落 —— 图注 / 结论段单独判，
    不参与标签 / 归属 / 逐字扫描；图元本体标签不受影响）。"""
    skipped: set[int] = set()
    for el in root.walk():
        if _is_analytic(el):
            skipped |= _skip_ids(el)
    for el in root.walk():
        if id(el) in skipped:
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
def _extract_claims(fig: dict, root: "_El | None" = None) -> dict:
    """从图元内部 HTML 抽出 V7–V11 需要的断言素材。

    返回 {"type", "family", "text", "labels", "attributions", "count", "count_units"}：
      type         —— data-visual-type 原文（可能是「族名｜形态说明」）
      family       —— 族名（形态说明双写契约下按族名取素材）
      labels       —— 节点标签 / 边标签 / 步骤标签（V8）
      attributions —— 归属文本（V9）
      count        —— 主条目数（V10，None = 不判）
      text         —— title + relation + 图元本体文本（V7 / V11；图注口径句与结论段不参与）
    """
    attrs = fig["attrs"]
    vtype = attrs.get("data-visual-type", "")
    ftype = _family_name(vtype)
    if root is None:
        root = _parse_fragment(fig["inner"])

    title = attrs.get("data-visual-title", "")
    relation = attrs.get("data-visual-relation", "")
    note = fig.get("note_text", "")
    # 用 \n 分隔而不是无分隔拼接：相邻兄弟元素（「ROI 增加 0.2」+「50 元」）无分隔
    # 会被拼成假数字「0.250」⇒ V7 假阳性（v4.33 既存债，本轮修掉）。
    body = "\n".join(el.text() for el in _body_elements(root) if el.tag in ("div", "p", "li", "span", "h4"))
    # 图注（口径句）与结论段（fig-insight）是**分析性散文**，按设计**不要求**逐字有据
    # ⇒ V7 / V11 的数值与单位比对只看**图元本体**（标题 / 关系句 / 本体文本）。
    text = "\n".join(x for x in (title, relation, body) if x)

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

    elif ftype == "交互":
        # G-48：交互族原先完全没有标签抽取（V8 盲区）⇒ 可见标签纳入逐字校验。
        # own_text() 只取元素直接文本 ⇒ 不会把「正面/反面」等结构标签算成内容标签。
        for cls in ("fig-inter-t", "fig-tab-l", "fig-check-l",
                    "fig-flip-front", "fig-flip-back"):
            for el in _find_by_class(root, cls):
                val = el.own_text().strip()
                if val:
                    labels.append(val)
        for el in _find_by_class(root, "fig-inter-tip"):
            val = el.own_text().strip()
            if val:
                labels.append(val)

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
        "type": vtype,
        "family": ftype,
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
    ftype = _family_name(fig["attrs"].get("data-visual-type", ""))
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


# ---------------------------------------------------------------------------
# V13–V17 · P9 图示表达力 v5.1（2026-12-25）—— 深提炼门禁
# ---------------------------------------------------------------------------
# 迁移原则：V13 / V14 / V15 / V16 只对**新契约图元**（data-visual-design 非空）生效
# ⇒ 老图元（design 为空）、老产物、老夹具**不炸红**。
# V17（溯源逐段）对所有图元生效，但它**只放宽不收紧**：整串逐字优先，
# 整串不在原文时才按 " / " 拆段逐段逐字比对 ⇒ 任一段不在原文 ⇒ 判红。

# 「族名｜形态说明」的全角分隔符（v5.1 P9 的 type 双写契约）
_SHAPE_SEP = "｜"

# 量化族（V15 的口径段只对量化族生效）—— 宁多勿漏：关键词命中即算量化族
V15_QUANT_FAMILIES = (
    "实比柱", "比例柱", "阶梯递进", "账本铭牌", "数字铭牌", "柱状", "条形",
    "对比条形", "配速条", "柱", "条",
)
# 量化族关键词（族名里出现即算）—— 覆盖 W1 可能新增的量化族名
_V15_QUANT_KEYS = ("柱", "条", "铭牌", "比例", "数量", "金额")

# V15 口径词（在 V12 口径词基础上补「受访者 / 预计」这类对方写法）
_V15_SCOPE_WORDS = _V12_SCOPE_WORDS + (
    "受访者", "预计", "预计值", "上下限", "参考值", "统计口径", "口径为",
)

# relation 拆段符：空格斜杠 / 箭头 / 中英文逗号 / 分号
_REL_SPLIT_RE = re.compile(r"\s*/\s*|→|，|,|；|;")

# 硬编码色值：#rgb / #rgba / #rrggbb / #rrggbbaa
_HEX_COLOR_RE = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})\b")
# style="..." 属性（figure 块内）
_STYLE_ATTR_RE = re.compile(r"style\s*=\s*\"([^\"]*)\"", re.I)
# 内联 SVG 的 fill= / stroke= 属性
_PAINT_ATTR_RE = re.compile(r"\b(?:fill|stroke)\s*=\s*\"([^\"]*)\"", re.I)
# url(#id) 里的 # 不是颜色 ⇒ 先剔掉
_URL_FUNC_RE = re.compile(r"url\s*\([^)]*\)", re.I)

# 溯源多片段分隔符（对方写法：「片段一 / 片段二」）
_SOURCE_SEG_SEP = " / "


def _squash(text: str) -> str:
    """去全部空白（比较用）。"""
    return re.sub(r"\s+", "", text or "")


def _family_name(vtype: str) -> str:
    """从 data-visual-type 里取族名：「族名｜形态说明」⇒ 「族名」。"""
    return (vtype or "").split(_SHAPE_SEP, 1)[0].strip()


def _is_new_contract(fig: dict) -> bool:
    """新契约图元 = data-visual-design 非空（V13 / V14 / V15 / V16 的适用前提）。"""
    return bool((fig["attrs"].get("data-visual-design") or "").strip())


def _is_quant_family(vtype: str) -> bool:
    """量化族判定：族名精确命中或含量化关键词。"""
    fam = _family_name(vtype)
    if not fam:
        return False
    if fam in V15_QUANT_FAMILIES:
        return True
    return any(k in fam for k in _V15_QUANT_KEYS)


def source_trace_ok(source: str, origin: str) -> tuple[bool, list[str]]:
    """溯源判定（V2 / V17 / R3 共用）：整串优先、否则逐段。

    ① 整串是原文逐字子串 ⇒ 通过；
    ② 否则按 " / " 拆段，**每段各自**须是原文逐字子串 ⇒ 全部命中才通过；
    ③ 两步都失败 ⇒ 不通过（返回失败原因）。

    **不放宽为「非空即过」**：逐段比对仍要求逐字有据。
    """
    src = (source or "").strip()
    if not src:
        return False, ["溯源字段为空"]
    if src in origin:
        return True, []
    segs = [s.strip() for s in src.split(_SOURCE_SEG_SEP)]
    segs = [s for s in segs if s]
    if len(segs) > 1:
        bad = [f"第{i}段不在原文：{s[:20]}" for i, s in enumerate(segs, 1) if s not in origin]
        if not bad:
            return True, []
        return False, bad
    return False, ["溯源不是原文逐字子串"]


def _relation_is_label_echo(relation: str, labels: list[str]) -> bool:
    """relation 是否只是图内标签的拼接 / 复述。

    判定：把 relation 按 " / "、"→"、"，"、";" 拆段；**所有**片段都能在图内标签
    集合里找到 ⇒ 判为「标签复述」（关系句必须写关系或结论，不是复述节点名）。
    另外：整串是某个标签的子集 ⇒ 同样判红。
    """
    label_norms = {_norm(l) for l in labels if l and _norm(l)}
    if not label_norms:
        return False  # 抽不到标签 ⇒ 不判（宁缺毋滥）
    rel_norm = _norm(relation)
    if rel_norm and any(rel_norm in ln for ln in label_norms):
        return True
    segs = [s.strip() for s in _REL_SPLIT_RE.split(relation) if s.strip()]
    if not segs:
        return False
    return all(_norm(s) in label_norms for s in segs)


def _check_shape_consistency(fig: dict) -> str | None:
    """V13：形态说明双写一致（type 的「｜」尾串 == data-visual-design）。

    仅对新契约图元生效；通过返回 None，否则返回原因。
    """
    if not _is_new_contract(fig):
        return None
    design = (fig["attrs"].get("data-visual-design") or "").strip()
    vtype = (fig["attrs"].get("data-visual-type") or "").strip()
    if _SHAPE_SEP not in vtype:
        return "data-visual-type 缺形态说明分隔符「｜」（形态说明与 type 写法不一致）"
    tail = vtype.split(_SHAPE_SEP, 1)[1]
    if _squash(tail) != _squash(design):
        return (
            f"data-visual-design 与 type 尾串不一致：design「{design[:24]}」"
            f"≠ type 尾串「{tail[:24]}」"
        )
    return None


def _check_relation_quality(relation: str, labels: list[str]) -> str | None:
    """V14：关系句质量（空 / 过短 / 标签复述）。

    仅对新契约图元生效；通过返回 None，否则返回原因。
    """
    rel = (relation or "").strip()
    if not rel:
        return "data-visual-relation 为空（须写一句关系 / 结论）"
    if len(_squash(rel)) < 8:
        return f"data-visual-relation 过短（{len(_squash(rel))} 字 < 8）"
    if _relation_is_label_echo(rel, labels):
        return "data-visual-relation 是图内标签的拼接 / 复述（须写关系或结论）"
    return None


def _check_deep_caption(fig: dict, root: "_El", require_insight: bool = True) -> str | None:
    """V15：深提炼双段（量化族图注带口径 + 图元自带 fig-insight 结论段）。

    仅对新契约图元生效；通过返回 None，否则返回原因。
    recap 模式（require_insight=False）下图下结论可留空：结论由节级
    blockquote.ins 承担，避免图下结论与节洞察重复造成满屏强调。
    """
    if _is_quant_family(fig["attrs"].get("data-visual-type", "")):
        cap = (fig.get("note_text") or "").strip()
        if not cap:
            return "量化图元缺少口径说明（figcaption 为空）"
        if not (any(w in cap for w in _V15_SCOPE_WORDS) or _units_in(cap)):
            return "量化图元图注未写明单位 / 口径 / 时间范围"
    insights = [el for el in root.walk() if "fig-insight" in _class_list(el)]
    if not any(el.text().strip() for el in insights):
        if not require_insight:
            return None
        if not insights:
            return "缺少 <div class=\"fig-insight\"> 结论段（深提炼的另一半）"
        return "<div class=\"fig-insight\"> 文本为空"
    return None


def _hex_colors_in(value: str) -> list[str]:
    """取一个属性值里的硬编码色值（url(#id) 里的 # 不算颜色）。"""
    cleaned = _URL_FUNC_RE.sub(" ", value or "")
    return [m.group(0) for m in _HEX_COLOR_RE.finditer(cleaned)]


def _check_token_layer(fig: dict) -> str | None:
    """V16：token 层完整 —— figure 块内不得残留硬编码色值。

    扫描范围**只在 figure 块内**（style="..." 属性 + 内联 svg 的 fill= / stroke=），
    页面级 CSS 不在本规则范围。仅对新契约图元生效。
    """
    block = fig.get("block") or fig.get("inner", "")
    hits: list[str] = []
    for m in _STYLE_ATTR_RE.finditer(block):
        hits.extend(_hex_colors_in(m.group(1)))
    for m in _PAINT_ATTR_RE.finditer(block):
        hits.extend(_hex_colors_in(m.group(1)))
    if hits:
        uniq = sorted(set(hits))
        return "图元内残留硬编码色值：" + ", ".join(uniq[:5]) + "（须写 var(--ldp-*)）"
    return None


def audit_figures(text: str, origin: str | None = None, recap: bool = False) -> list[dict]:
    """逐图元审计：返回问题清单（供 check_visual_diversity 与 verify_all 共用）。

    每条形如 {"index": 1, "type": "账本铭牌", "rules": ["V7"], "reasons": [...]}。
    origin=None 时只判 V1 / V3 / V12 / V13–V16（元数据、图注与契约深提炼，不依赖原文）；
    有 origin 时才判 V2 / V7–V11 / V17（溯源与逐字比对）。
    """
    figs = collect_figures(text)
    issues: list[dict] = []
    for i, f in enumerate(figs, 1):
        attrs = f["attrs"]
        rules: list[str] = []
        reasons: list[str] = []
        rule_reasons: dict[str, list[str]] = {}

        def hit(rule: str, reason: str) -> None:
            rules.append(rule)
            reasons.append(reason)
            rule_reasons.setdefault(rule, []).append(reason)

        missing = [a for a in REQUIRED_ATTRS if not attrs.get(a)]
        if missing:
            hit("V1", "缺少属性 " + ", ".join(missing))

        if not f["has_note"]:
            hit("V3", "缺少 <figcaption>")

        # V12 图注口径（与源文无关 ⇒ 没有 --source 也生效）
        v12 = _check_caption_scope(f)
        if v12:
            hit("V12", v12)

        root = _parse_fragment(f["inner"])
        claims = _extract_claims(f, root)

        # V13 / V14 / V15 / V16 —— 只对**新契约图元**（design 非空）生效
        if _is_new_contract(f):
            v13 = _check_shape_consistency(f)
            if v13:
                hit("V13", v13)
            v14 = _check_relation_quality(attrs.get("data-visual-relation", ""), claims["labels"])
            if v14:
                hit("V14", v14)
            v15 = _check_deep_caption(f, root, require_insight=not recap)
            if v15:
                hit("V15", v15)
            v16 = _check_token_layer(f)
            if v16:
                hit("V16", v16)

        # V21 聚合图元逐项有据（v5.11）—— 只对 role="overview" 的图元生效
        if overview_gate.is_overview(attrs):
            insight_text = ""
            im = re.search(
                r'<div[^>]*class="[^"]*fig-insight[^"]*"[^>]*>(.*?)</div>', f["inner"], re.S | re.I
            )
            if im:
                insight_text = html.unescape(re.sub(r"<[^>]+>", "", im.group(1))).strip()
            for reason in overview_gate.audit_overview_figure(
                attrs, f.get("note_text", ""), insight_text, origin
            ):
                hit("V21", reason)

        if origin is not None:
            source = attrs.get("data-visual-source", "")
            ok, detail = source_trace_ok(source, origin)
            if not ok:
                hit("V2", "溯源不是原文逐字子串")
                # V17：逐段溯源（整串不中才拆段）—— 与 V2 同源，但给出**哪一段**不中
                hit("V17", "溯源逐段比对未通过：" + "；".join(detail))

            v_rules, v_reasons = _check_content_claims(claims, origin)
            for r, reason in zip(v_rules, v_reasons):
                hit(r, reason)

        if rules:
            issues.append(
                {
                    "index": i,
                    "id": attrs.get("data-visual-id", ""),
                    "type": attrs.get("data-visual-type", "?"),
                    "source": attrs.get("data-visual-source", ""),
                    "rules": rules,
                    "reasons": reasons,
                    "rule_reasons": rule_reasons,
                }
            )
    return issues


# ---------------------------------------------------------------------------
# V18 图号引用一致性（文档级，v5.2 K2）
# ---------------------------------------------------------------------------

_FIG_NUM_RE = re.compile(r'data-figure-number="(\d+)"', re.I)
_FIG_ID_RE = re.compile(r'\bid="fig-(\d+)"', re.I)
_FIG_TAG_RE = re.compile(r"<[^>]+>")
_REF_LINK_RE = re.compile(r'href="#fig-(\d+)"', re.I)
_TEXT_REF_RE = re.compile(r"图\s*(\d+)")
_REF_SKIP_TAGS = ("a", "code", "pre", "script", "style", "svg", "figure")


def audit_figure_refs(text: str) -> tuple[list[str], list[str]]:
    """V18 图号引用一致性（文档级）。返回 (issues, detail_lines)。

    仅当文档里存在**编号图元**（``data-figure-number`` / ``id="fig-N"``）时生效；
    老产物（无编号）直接豁免。规则：

    1. 编号图元按文档序必须是连续 1..M，且 ``data-figure-number`` 与
       ``id="fig-N"`` 一致；一旦有编号，所有图元都必须编号（不许混编）；
    2. 正文链接 ``href="#fig-N"`` 必须指向存在的编号图；
    3. 正文（非链接 / 非图元 / 非代码）里出现的「图N」必须指向存在的编号图；
    4. 每个编号图至少被正文引用一次（图号不能是孤儿）。
    """
    figs = list(FIG_RE.finditer(text))
    entries: list[tuple[int, int | None, int | None]] = []
    fig_infos: list[dict] = []
    for pos, m in enumerate(figs, 1):
        opening = m.group(1)
        nm = _FIG_NUM_RE.search(opening)
        im = _FIG_ID_RE.search(opening)
        entries.append(
            (pos, int(nm.group(1)) if nm else None, int(im.group(1)) if im else None)
        )
        fig_infos.append(
            {
                "start": m.start(),
                "attrs": {
                    k.lower(): html.unescape(v) for k, v in ATTR_RE.findall(opening)
                },
            }
        )
    # v5.11：概览图元（role="overview"）**不占图号** ⇒ 豁免「未编号图元」与
    #   「必须被正文引用」两条；反向约束（全文仅 1 个 + 必须在第一个 <h2> 之前）
    #   由 overview_gate 判定（豁免口子必须窄，否则等于放开混编）。
    overview_positions = {
        pos
        for pos, info in enumerate(fig_infos, 1)
        if overview_gate.is_overview(info["attrs"])
    }
    placement_issues = overview_gate.audit_overview_placement(fig_infos, text)
    numbered = [e for e in entries if e[1] is not None or e[2] is not None]
    if not numbered:
        if placement_issues:
            return placement_issues, [
                "V18 figure refs: SKIPPED (no numbered figures)",
                "V18 overview placement: FAIL (%d issue(s))" % len(placement_issues),
            ]
        return [], ["V18 figure refs: SKIPPED (no numbered figures)"]

    issues: list[str] = []
    unnumbered = [
        pos for pos, n, i in entries if n is None and i is None and pos not in overview_positions
    ]
    if unnumbered:
        issues.append(
            "V18: 存在未编号图元 "
            + ", ".join(f"figure#{p}" for p in unnumbered)
            + "（编号模式要求全部图元编号）"
        )
    seq: list[int] = []
    for pos, n, i in entries:
        if n is None and i is None:
            continue
        if n is None or i is None:
            issues.append(
                f"V18: figure#{pos} 编号属性不完整（data-figure-number={n}, id={i}）"
            )
            continue
        if n != i:
            issues.append(
                f"V18: figure#{pos} 编号不一致（data-figure-number={n} vs id=fig-{i}）"
            )
        seq.append(n)
    if seq and seq != list(range(1, len(seq) + 1)):
        issues.append(f"V18: 图号不是按文档序连续 1..{len(seq)}：{seq}")
    valid = set(seq)

    body = FIG_RE.sub("", text)
    refs: list[int] = []
    plain: list[int] = []
    depth = {t: 0 for t in _REF_SKIP_TAGS}
    in_ref_link = False
    pos = 0
    for m in _FIG_TAG_RE.finditer(body):
        seg = body[pos:m.start()]
        if seg and not any(depth.values()) and not in_ref_link:
            plain.extend(int(x) for x in _TEXT_REF_RE.findall(seg))
        tag = m.group(0)
        tm = re.match(r"<\s*(/?)\s*([a-zA-Z][a-zA-Z0-9-]*)", tag)
        if tm:
            closing, name = tm.group(1) == "/", tm.group(2).lower()
            if name == "a":
                if closing:
                    in_ref_link = False
                else:
                    hm = _REF_LINK_RE.search(tag)
                    if hm:
                        refs.append(int(hm.group(1)))
                        in_ref_link = True
            elif name in depth:
                if closing:
                    depth[name] = max(0, depth[name] - 1)
                elif not tag.rstrip().endswith("/>"):
                    depth[name] += 1
        pos = m.end()
    seg = body[pos:]
    if seg and not any(depth.values()) and not in_ref_link:
        plain.extend(int(x) for x in _TEXT_REF_RE.findall(seg))

    dangling_links = sorted({n for n in refs if n not in valid})
    if dangling_links:
        issues.append(
            "V18: 正文链接指向不存在的图号：" + ", ".join(f"图{n}" for n in dangling_links)
        )
    dangling_plain = sorted({n for n in plain if n not in valid})
    if dangling_plain:
        issues.append(
            "V18: 正文出现未编号的图号（悬空引用）："
            + ", ".join(f"图{n}" for n in dangling_plain)
        )
    unreferenced = sorted(valid - set(refs))
    if unreferenced:
        issues.append(
            "V18: 编号图元未被正文引用：" + ", ".join(f"图{n}" for n in unreferenced)
        )
    issues.extend(placement_issues)
    if issues:
        return issues, [f"V18 figure refs: FAIL ({len(issues)} issue(s), {len(refs)} refs)"]
    return [], [
        f"V18 figure refs: OK ({len(valid)}/{len(entries)} numbered, {len(refs)} refs)"
    ]


# V19 备注去过程化（v5.5，v5.7 升级）—— 图注 / 结论段不得写「笔记处理过程」的话术
# 判定规则统一在 fig_note_policy（与生成器 prompt / render validate_spec 同源）
_META_NOTE_PATTERNS = tuple(BAD_NOTE_PATTERNS)


def audit_meta_notes(text: str) -> tuple[list[str], list[str]]:
    """V19 备注去过程化（文档级）。返回 (issues, detail_lines)。

    图注（figcaption）与结论段（fig-insight）是给读者看的笔记内容，
    不得写「口径：…正文披露的约数或确切值」「文字均取自原文」「把原文原句拆成可视化结构」
    这类笔记处理过程 / 溯源口吻；没有可写的就留空（caption="" ⇒ 隐藏图注）。
    规则单一来源：scripts/fig_note_policy.py。
    """
    bad: list[str] = []
    for i, f in enumerate(collect_figures(text), 1):
        chunks: list[str] = []
        note = (f.get("note_text") or "").strip()
        if note:
            chunks.append(note)
        for m in re.finditer(
            r'<div[^>]*class="[^"]*fig-insight[^"]*"[^>]*>(.*?)</div>', f["inner"], re.S | re.I
        ):
            t = re.sub(r"<[^>]+>", "", m.group(1))
            t = html.unescape(t).strip()
            if t:
                chunks.append(t)
        for c in chunks:
            probs = note_problems(c)
            if probs:
                bad.append(f"figure#{i}({probs[0]})")
                break
    if bad:
        return (
            ["V19: 图注 / 结论段出现笔记处理过程话术：" + ", ".join(bad[:8])],
            [f"V19 meta note: FAIL ({len(bad)} figure(s))"],
        )
    return [], ["V19 meta note: OK (no process-meta wording)"]


# V20 图元版式溢出 / 重叠（v5.7）—— 文本 bbox 出画布或同图文本相交即判红
_SVG_RE = re.compile(r"<svg\b([^>]*)>(.*?)</svg>", re.S | re.I)
_TEXT_RE = re.compile(r"<text\b([^>]*)>(.*?)</text>", re.S | re.I)
_ATTR_ONE_RE = re.compile(r'([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*"([^"]*)"')


def _parse_svg_texts(inner: str) -> list[tuple[str, float, float, float, str]]:
    out: list[tuple[str, float, float, float, str]] = []
    for m in _TEXT_RE.finditer(inner):
        attrs = {k.lower(): html.unescape(v) for k, v in _ATTR_ONE_RE.findall(m.group(1))}
        txt = re.sub(r"<[^>]+>", "", m.group(2))
        txt = html.unescape(txt).strip()
        if not txt:
            continue
        try:
            x = float(attrs.get("x", "0").split()[0])
            y = float(attrs.get("y", "0").split()[0])
            fs = float((attrs.get("font-size", "14") or "14").replace("px", "").strip())
        except ValueError:
            continue
        anchor = (attrs.get("text-anchor", "start") or "start").strip().lower()
        out.append((txt, x, y, fs, anchor))
    return out


def audit_layout_overflow(text: str) -> tuple[list[str], list[str]]:
    """V20 图元版式：SVG 内文本 bbox 超出 viewBox，或同图文本互相重叠 ⇒ 判红。"""
    figs = collect_figures(text)
    raw_issues: list[str] = []
    bad = 0
    for i, f in enumerate(figs, 1):
        inner = f["inner"]
        ftype = (f["attrs"].get("data-visual-type") or "").split("｜")[0].strip()
        m = _SVG_RE.search(inner)
        if not m:
            continue
        vb = re.search(r'viewBox\s*=\s*"([^"]+)"', m.group(1), re.I)
        if not vb:
            continue
        try:
            nums = [float(x) for x in vb.group(1).replace(",", " ").split()[:4]]
            vx, vy, vw, vh = nums
        except Exception:
            continue
        els = _parse_svg_texts(m.group(2))
        boxes: list[tuple[str, tuple[float, float, float, float]]] = []
        fig_bad = False
        for txt, x, y, fs, anchor in els:
            b = text_bbox(txt, x, y, fs, anchor)
            boxes.append((txt, b))
            if b[0] < vx - 1 or b[1] < vy - 1 or b[2] > vx + vw + 1 or b[3] > vy + vh + 1:
                raw_issues.append(
                    f"V20: figure#{i} 文本出画布（x0={b[0]:.0f},x1={b[2]:.0f},viewBox={vw:.0f}）：{txt[:18]!r}"
                )
                fig_bad = True
        for a in range(len(boxes)):
            for b in range(a + 1, len(boxes)):
                if boxes_overlap(boxes[a][1], boxes[b][1]):
                    raw_issues.append(
                        f"V20: figure#{i} 文本重叠：{boxes[a][0][:12]!r} × {boxes[b][0][:12]!r}"
                    )
                    fig_bad = True
                    break
            if fig_bad:
                break
        if ftype == "时间线":
            for txt, _x, _y, _fs, _anchor in els:
                if re.search(r"[。？！?!；;]", txt):
                    raw_issues.append(f"V20: figure#{i} 时间线文字含整句标点：{txt[:18]!r}")
                    fig_bad = True
                    break
        if fig_bad:
            bad += 1
    if bad:
        uniq = list(dict.fromkeys(raw_issues))
        return uniq[:15], [f"V20 figure layout: FAIL ({bad} figure(s) overflow/overlap)"]
    return [], [f"V20 figure layout: OK ({len(figs)} figure(s), no overflow/overlap)"]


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

    per_fig = audit_figures(text, origin, recap=args.recap)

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
            ok, _ = source_trace_ok(s, origin)
            if not ok:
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

    # V4 类型多样性（v5.2：按族名统计 —— 新契约 data-visual-type 为「族名｜形态说明」，形态变体不另立族）
    families = Counter(
        (f["attrs"].get("data-visual-type", "?") or "?").split("｜")[0].strip() or "?"
        for f in figs
    )
    total = sum(families.values())
    over = [(t, c) for t, c in families.items() if c / total > MAX_TYPE_RATIO]
    if over:
        detail = ", ".join(f"{t}={c}/{total}" for t, c in over)
        issues.append(f"V4: single visual type exceeds {int(MAX_TYPE_RATIO * 100)}%: {detail}")
    else:
        lines.append("V4 type diversity: OK (" + ", ".join(f"{t}={c}" for t, c in families.items()) + ")")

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

    # V7–V17 图元错误清单（V7–V11 / V17 只在有 --source 时生效；V12–V16 与源文无关）
    figure_errors = [
        p for p in per_fig
        if any(r in FIGURE_ERROR_RULES for r in p["rules"])
    ]
    if figure_errors:
        for p in figure_errors:
            issues.append(
                f"{'/'.join(sorted(set(p['rules'])))}: figure#{p['index']} "
                f"(type={p['type']}) " + "; ".join(p["reasons"])
            )
        lines.append(
            f"V7–V21 figure fidelity: {len(figure_errors)}/{len(figs)} figure(s) "
            "judged wrong (see 图元错误清单)"
        )
    else:
        lines.append(f"V7–V21 figure fidelity: OK ({len(figs)}/{len(figs)})")
    if origin is None:
        lines.append("V2 / V7–V11 / V17 figure fidelity: SKIPPED (no --source)")

    # V18 图号引用一致性（文档级；仅对存在编号图元的文档生效，老产物豁免）
    v18_issues, v18_lines = audit_figure_refs(text)
    issues.extend(v18_issues)
    lines.extend(v18_lines)

    # V19 备注去过程化（文档级，v5.5，v5.7 策略升级）
    v19_issues, v19_lines = audit_meta_notes(text)
    issues.extend(v19_issues)
    lines.extend(v19_lines)

    # V20 图元版式溢出 / 重叠（v5.7）
    v20_issues, v20_lines = audit_layout_overflow(text)
    issues.extend(v20_issues)
    lines.extend(v20_lines)

    # V21 聚合图元逐项有据（v5.11；逐图判定在 audit_figures 内，这里只汇总报告行）
    lines.append(overview_gate.overview_summary(figs))

    # V22 页面级暗色 token 层（v5.11 · P2 方案①；文档级，只对 HTML 页面生效）
    if "<style" in text.lower():
        issues.extend(dark_token_gate.audit_dark_theme(text))
        lines.append(dark_token_gate.dark_summary(text))
    else:
        lines.append("V22 dark token layer: SKIPPED (no <style> in input)")

    report = ["# check_visual_diversity 报告", "", f"- 输入：`{src}`", ""]
    if args.source:
        report.append(f"- 溯源基准：`{args.source}`")
    report.append("")
    report.append("## 明细")
    report.append("")
    for line in lines:
        report.append(f"- {line}")
    report.append("")
    report.append("## 图元错误清单（V7–V21）")
    report.append("")
    report.append(
        "> 旧标题「## 图元错误清单（V7–V12）」与「## 图元错误清单（V7–V17）」已并入本段"
        "（V13–V17 为 v5.1 P9 深度门禁新增项；V21 为 v5.11 聚合图元逐项有据）。"
    )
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
        print(f"[{'FAIL' if 'FAIL' in line else 'OK'}] {line}")
    if issues:
        for issue in issues:
            print(f"[FAIL] {issue}")
        return 1
    print("[OK] check_visual_diversity passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
