#!/usr/bin/env python3
"""check_recap.py — v4.30：recap 产物的**独立门禁**。

Usage:
    python check_recap.py <recap.html> --source <origin.md> [--input-md <recap.md>]
                            [--report <report.md>]

为什么要有独立门禁（而不是复用 refine 的守恒门禁）：
    recap 是**提炼**产物 —— 允许删减、允许改写叙述，因此与 v4.26「六重守恒
    （数值/术语零丢失）」在语义上**直接冲突**。拿守恒门禁去卡 recap 会把
    recap 逼回长文；拿图元门禁去卡长文又会误伤。
    ⇒ recap 走**自己的**门禁，与长文门禁互不干涉。

按 references/qa-gates.md「Phase 4 · recap 产物（v4.30）」验收：

R1. 零位图       —— 全文不得出现 <img>（recap 坚持矢量/HTML 组件，零位图）；
R2. 图元多样性   —— ≥1 个图元，且单一 data-visual-type 占比不得 > 60%；
R3. 溯源有效性   —— 每个图元带齐 5 个 data-visual-* 属性 + 图注，
                     且 data-visual-source 必须是**原始长文**的逐字子串
                     （v5.1 P9：**整串优先**；整串不中才按 " / " 拆段，
                      每段各自须是原文逐字子串 ⇒ 任一段不中即判红；
                      语义仍是「逐字有据」，**不放宽为「非空即过」**）；
R4. 目录锚点     —— 目录里每个 href 都有对应 id，且全文 id 不重复；
R5. 单文件自包含 —— 不得引用任何外部资源，不得含 <script>；
R6. 骨架完整     —— kicker / 唯一 H1 / lede / PART / module 五者齐备；
R7. 语义块密度   —— 每个 module 内洞察 ≤1 条、关键词 ≤3 处；
R8. 零脚本纪律   —— 不得含内联事件属性（onclick= 等）、不得含 javascript: URL
                    （v4.31 · P3 走纯 CSS 交互：<details> / :checked / :has()）。
R9. 图元密度     —— 每个 module 至少 1 个图元（v4.33 · P2-1）；
                    缺图的 module 序号写进报告（与 R2 独立判定）。
R10. 图元保真     —— 图元错误清单（V7–V11）必须零命中（v4.34 · D3）：
                    图元里的数字 / 标签 / 归属 / 单位都要能在原文逐字命中；
                    recap 允许改写叙述，但**不允许图元说原文没说的话**。
R11. 溯源边界     —— 溯源字段不得在句中截断（v4.34 · D3）：
                    长片段（≥40 字符）若在原文里的每一处出现都被词内字符切断 ⇒ 判红。
R12. 流水线可复现 —— recap 必须能从「流水线输入骨架 md」端到端重建（v4.35 · F2）：
                    ① 输入 md 每个 module 至少 1 个 `> [!quote]` 逐字引述块；
                    ② 每个图元的 data-visual-source 必须是**输入 md**的逐字子串；
                    ③ 每个引述块必须是**原始长文**的逐字子串（须带 --source）；
                    ④ HTML 的 module 数与输入 md 一致，且每个 module 都渲染出引述块。
                    未传 --input-md ⇒ SKIPPED（向后兼容，既有基线不受影响）。
R13. 引文质量     —— 骨架 md 的 `> [!quote]` 引述块不得是「坏引文」（v5.4 · P1-4）：
                    已知 ASR/领域错词（默认库 references/asr_corrections.yaml 与
                    scripts/safe_replacements_2.json，可加 --quote-terms）、过短/过长、
                    悬空标点或悬空连接词结尾的破碎句、口癖碎片、未配对引号/括号 ⇒ 判红，
                    并点名 module 与引文。须传 --input-md（与 R12 同开关；未传 ⇒ SKIPPED）。
R14. 强调密度     —— 强调块（引述 / 洞察 / 图下结论）字数不得超过叙述正文的 55%（v5.10）：
                    口径与阈值见 scripts/recap_density_gate.py（按成品实测标定：
                    改前 60.4% 判红、改后 48.0% 通过）。
R15. 重复度       —— 强调块之间、强调块与同 module 叙述之间不得出现字符级近重复
                    （SequenceMatcher ≥ 0.75 或 bigram Jaccard ≥ 0.60，v5.10）。
R16. 同步门禁     —— 正文 md（--main-md）的 mtime 晚于 recap.html ⇒ 判红（v5.18 · P2-1）。
                    改过正文未重生成 recap 视为陈旧产物，不靠人记。

任一项不过 ⇒ 退出码 1。
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_visual_diversity import (  # noqa: E402
    MAX_TYPE_RATIO,
    REQUIRED_ATTRS,
    audit_figures,
    collect_figures,
    source_trace_ok,
)
from recap_quote_guard import (  # noqa: E402
    load_bad_terms,
    scan_recap_quotes,
)
from recap_density_gate import (  # noqa: E402
    r14_errors,
    r15_errors,
)

ID_RE = re.compile(r'\bid="([^"]+)"', re.I)
TOC_HREF_RE = re.compile(r'<div class="toc">.*?</div>', re.S | re.I)
ANCHOR_RE = re.compile(r'href="#([^"]+)"', re.I)
IMG_RE = re.compile(r"<img\b", re.I)
SCRIPT_RE = re.compile(r"<script\b", re.I)
# v4.31 · R8 零脚本纪律：内联事件属性 / javascript: URL
# （" on" 必须是空白分隔的属性名开头，避免命中 data-visual-* 这类属性）
EVENT_ATTR_RE = re.compile(r"\son[a-z]+\s*=\s*[\"']", re.I)
JS_URL_RE = re.compile(r"(?:src|href|action|data)\s*=\s*[\"']\s*javascript\s*:", re.I)
EXT_REF_RE = re.compile(r'(?:src|href)\s*=\s*"(https?:)?//', re.I)
URL_CSS_RE = re.compile(r"url\(\s*['\"]?(https?:)?//", re.I)
KICKER_RE = re.compile(r'<div class="kicker">', re.I)
H1_RE = re.compile(r"<h1\b", re.I)
LEDE_RE = re.compile(r'<p class="lede">', re.I)
PART_RE = re.compile(r'<h2 class="part"', re.I)
MODULE_RE = re.compile(r'<h3 class="module"', re.I)
INS_RE = re.compile(r'<blockquote class="ins">', re.I)
KW_RE = re.compile(r'<strong class="k">', re.I)

MAX_INSIGHT_PER_MODULE = 1
MAX_KEYWORD_PER_MODULE = 3

# ---------------------------------------------------------------------------
# v4.34 · D3：R10（图元保真）与 R11（溯源边界）的判定参数
# ---------------------------------------------------------------------------
# 图元错误清单里参与「保真」判定的规则（V12 只看图注口径，由图元门禁自查）
FIDELITY_RULES = ("V7", "V8", "V9", "V10", "V11")
# 长溯源片段（≥40 字符）才算「可能被截断」—— 短引述（如「靠人力巡检」）是合法用法。
MIN_LONG_SOURCE = 40
# 词内字符：汉字 / 字母 / 数字 ⇒ 切片停在这里说明切到了半个词。
WORD_CHAR_RE = re.compile(r"[\u4e00-\u9fff0-9A-Za-z]")


def split_modules(html: str) -> list[str]:
    """按 h3.module 切段：返回每段 module 的 HTML（含标题本身）。"""
    idxs = [m.start() for m in MODULE_RE.finditer(html)]
    if not idxs:
        return []
    bounds = idxs + [len(html)]
    return [html[bounds[i] : bounds[i + 1]] for i in range(len(idxs))]


def figure_fidelity_errors(text: str, origin: str) -> list[str]:
    """R10：图元错误清单（V7–V11）必须零命中。

    「图元说错话」在 recap 上同样判红 —— recap 允许改写**叙述**，
    但图元里的数字 / 标签 / 归属 / 单位仍须能在原文逐字命中：
    图元不是编辑的概括，是对原文结构的**断言**。
    判定复用 check_visual_diversity 的同一套实现（避免两套口径漂移）。
    """
    out: list[str] = []
    for p in audit_figures(text, origin):
        rules = sorted({r for r in p["rules"] if r in FIDELITY_RULES})
        if not rules:
            continue
        # 只列保真规则自己的原因（V13–V17 等契约类问题由图元门禁自查，不混进 R10）
        detail = p.get("rule_reasons") or {}
        reasons = "；".join(r for rule in rules for r in detail.get(rule, []))
        out.append(
            f"figure#{p['index']} (type={p['type']}) {'/'.join(rules)}: " + reasons
        )
    return out


def source_truncation_errors(figs: list[dict], origin: str) -> list[str]:
    """R11：溯源字段不得在句中截断。

    判据：长片段（≥MIN_LONG_SOURCE 字符）在原文里的**每一处**出现都**从词中间被切断**
    （片段末字是词内字符，且紧接着的原文也是词内字符）⇒ 这个溯源串切到了半个词。
    短片段不判 —— 「靠人力巡检」这类短引述是合法用法；
    片段切在标点处（末字是标点）也不判 —— 那是干净的边界。
    """
    out: list[str] = []
    for i, f in enumerate(figs, 1):
        s = (f["attrs"].get("data-visual-source", "") or "").strip()
        if len(s) < MIN_LONG_SOURCE:
            continue
        positions = [m.start() for m in re.finditer(re.escape(s), origin)]
        if not positions:
            continue  # 不在原文里 ⇒ R3 负责报，这里不重复
        if all(
            p + len(s) < len(origin)
            and WORD_CHAR_RE.match(s[-1])
            and WORD_CHAR_RE.match(origin[p + len(s)])
            for p in positions
        ):
            out.append(f"figure#{i} …{s[-10:]}")
    return out


# ---------------------------------------------------------------------------
# v4.35 · F2：R12（流水线可复现）的解析参数与判定
# ---------------------------------------------------------------------------
# recap 骨架 md 里的 module = 一级 `###` 标题；引述块 = `> [!quote] …`
MODULE_HEAD_RE = re.compile(r"^###\s+(.+?)\s*$", re.M)
CALLOUT_MARK_RE = re.compile(r"^\[!(quote|note|insight)\]\s*(.*)$", re.I)
# 引述行里的 markdown 强调 / 代码标记不是「内容」⇒ 比对逐字前先剥掉
MD_MARK_RE = re.compile(r"\*\*|\*|`")
QUOTE_HTML_RE = re.compile(r'<blockquote class="q">', re.I)


def _clean_quote_line(s: str) -> str:
    return MD_MARK_RE.sub("", s).strip()


def extract_quote_texts(chunk: str) -> list[list[str]]:
    """抽出 chunk 内所有 `> [!quote]` 引述块的内容（按行保留逐字原文）。

    口径与 `markdown_to_html.py` 的 CALLOUT_RE 对齐：
    `> [!quote] 正文` ⇒ 正文即引述内容；无标记的续行并入同一引述块；
    `[!note]` / `[!insight]` 是另一种块，不算引述。
    """
    blocks: list[list[str]] = []
    cur: list[str] | None = None
    for line in chunk.splitlines():
        if not line.startswith("> "):
            if cur is not None:
                blocks.append(cur)
                cur = None
            continue
        body = line[2:]
        m = CALLOUT_MARK_RE.match(body)
        if m:
            if cur is not None:
                blocks.append(cur)
            cur = [m.group(2)] if m.group(1).lower() == "quote" else None
        elif cur is not None:
            cur.append(body)
    if cur is not None:
        blocks.append(cur)
    out: list[list[str]] = []
    for b in blocks:
        cleaned = [_clean_quote_line(x) for x in b]
        cleaned = [x for x in cleaned if x]
        if cleaned:
            out.append(cleaned)
    return out


def parse_input_modules(md_text: str) -> list[dict]:
    """把 recap 骨架 md 切成 module：{title, quotes: [[逐字行, …], …]}。"""
    heads = [(m.start(), m.group(1).strip()) for m in MODULE_HEAD_RE.finditer(md_text)]
    mods: list[dict] = []
    for i, (pos, title) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(md_text)
        chunk = md_text[pos:end]
        mods.append({"title": title, "quotes": extract_quote_texts(chunk)})
    return mods


def r12_reproducibility_errors(
    html: str, input_md: str, origin: str | None
) -> tuple[list[str], list[str]]:
    """R12：recap 必须能从「流水线输入骨架 md」端到端重建。

    返回 (issues, notes)：issues 非空 ⇒ 判红。
    """
    issues: list[str] = []
    notes: list[str] = []
    mods = parse_input_modules(input_md)
    if not mods:
        return (
            ["R12: input md contains no '###' module — pipeline reproducibility cannot be verified"],
            notes,
        )

    # ① 每个 module 至少 1 个逐字引述块
    bare = [f"module#{i}「{m['title']}」" for i, m in enumerate(mods, 1) if not m["quotes"]]
    if bare:
        issues.append(
            f"R12: modules without a verbatim quote block ({len(bare)}/{len(mods)}): "
            + ", ".join(bare[:6])
        )
    else:
        notes.append(f"R12 quote blocks: OK ({len(mods)}/{len(mods)} modules carry a quote)")

    # ② 每个图元的 data-visual-source 必须是输入 md 的逐字子串
    figs = collect_figures(html)
    bad_src = []
    for i, f in enumerate(figs, 1):
        s = (f["attrs"].get("data-visual-source", "") or "").strip()
        if not s or (s not in input_md and unescape(s) not in input_md):
            bad_src.append(f"figure#{i}")
    if bad_src:
        issues.append(
            f"R12: figure source not verbatim in input md ({len(bad_src)}/{len(figs)}): "
            + ", ".join(bad_src[:6])
        )
    elif figs:
        notes.append(f"R12 figure source: OK ({len(figs)}/{len(figs)} verbatim in input md)")

    # ③ 每个引述块必须是原始长文的逐字子串（须带 --source）
    if origin is not None:
        off = []
        for i, m in enumerate(mods, 1):
            for q in m["quotes"]:
                for line in q:
                    if line not in origin:
                        off.append(f"module#{i}「{m['title']}」…{line[:14]}")
        if off:
            issues.append(
                f"R12: quote block not verbatim in origin ({len(off)}): " + "; ".join(off[:6])
            )
        else:
            notes.append("R12 quote verbatim in origin: OK")
    else:
        notes.append("R12 quote verbatim in origin: SKIPPED (no --source)")

    # ④ HTML 的 module 数与输入 md 一致，且每个 module 都渲染出引述块
    html_mods = split_modules(html)
    if len(html_mods) != len(mods):
        issues.append(
            f"R12: module count mismatch (html={len(html_mods)}, input md={len(mods)}) "
            "— this HTML was not built from this input md"
        )
    else:
        notes.append(f"R12 module alignment: OK ({len(mods)} modules)")
    no_q = [f"module#{i}" for i, m in enumerate(html_mods, 1) if not QUOTE_HTML_RE.search(m)]
    if no_q:
        issues.append(
            f"R12: modules rendered without a quote block ({len(no_q)}): " + ", ".join(no_q[:6])
        )
    else:
        notes.append(
            f"R12 quote rendering: OK ({len(html_mods)}/{len(html_mods)} modules render a quote)"
        )
    return issues, notes


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("input")
    ap.add_argument("--source", default="")
    ap.add_argument("--input-md", default="")
    ap.add_argument("--quote-terms", action="append", default=[],
                    help="R13 追加错词表（json/yaml/txt，可重复）")
    ap.add_argument("--main-md", default="",
                    help="正文 md（R16 同步门禁：正文 mtime 晚于 recap ⇒ 判红）")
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

    # v4.35 · F2：流水线输入骨架（不传 ⇒ R12 SKIPPED，向后兼容）
    input_md_text = None
    if args.input_md:
        p = Path(args.input_md)
        if not p.exists():
            print(f"[FAIL] input-md not found: {p}")
            return 2
        input_md_text = p.read_text(encoding="utf-8", errors="replace")

    issues: list[str] = []
    lines: list[str] = []

    figs = collect_figures(text)

    # R1 零位图
    n_img = len(IMG_RE.findall(text))
    if n_img:
        issues.append(f"R1: recap forbids bitmaps ({n_img} <img> found)")
    else:
        lines.append("R1 zero-bitmap: OK")

    # R2 图元多样性
    if not figs:
        issues.append("R2: recap must contain at least one figure block")
    else:
        types = Counter(f["attrs"].get("data-visual-type", "?") for f in figs)
        total = sum(types.values())
        over = [(t, c) for t, c in types.items() if c / total > MAX_TYPE_RATIO]
        if over:
            detail = ", ".join(f"{t}={c}/{total}" for t, c in over)
            issues.append(f"R2: single visual type exceeds {int(MAX_TYPE_RATIO * 100)}%: {detail}")
        else:
            lines.append(
                "R2 visual diversity: OK (" + ", ".join(f"{t}={c}" for t, c in types.items()) + ")"
            )

    # R3 溯源有效性（元数据 + 图注 + 原话逐字）
    missing: list[str] = []
    for i, f in enumerate(figs):
        for a in REQUIRED_ATTRS:
            if not f["attrs"].get(a):
                missing.append(f"figure#{i + 1} missing {a}")
        if not f["has_note"]:
            missing.append(f"figure#{i + 1} missing <figcaption>")
    if missing:
        issues.append(f"R3: metadata/caption incomplete ({len(missing)}): " + "; ".join(missing[:5]))
    elif origin is not None:
        bad = []
        for i, f in enumerate(figs):
            s = f["attrs"].get("data-visual-source", "")
            # R3 与 V2 / V17 同口径：整串逐字优先；整串不中才按 " / " 拆段逐段逐字
            ok, _ = source_trace_ok(s, origin)
            if not ok:
                bad.append(f"figure#{i + 1} source not verbatim in origin")
        if bad:
            issues.append(f"R3: source traceability ({len(bad)}/{len(figs)} failed): " + "; ".join(bad[:5]))
        else:
            lines.append(f"R3 source traceability: OK ({len(figs)}/{len(figs)} verbatim in origin)")
    else:
        lines.append("R3 source traceability: SKIPPED (no --source)")

    # R4 目录锚点
    toc_m = TOC_HREF_RE.search(text)
    toc_anchors = ANCHOR_RE.findall(toc_m.group(0)) if toc_m else []
    ids = ID_RE.findall(text)
    id_set = set(ids)
    dup_ids = sorted(k for k, c in Counter(ids).items() if c > 1)
    dead = [a for a in toc_anchors if a not in id_set]
    if dead:
        issues.append(f"R4: dead TOC anchors: {dead[:5]}")
    if dup_ids:
        issues.append(f"R4: duplicate ids: {dup_ids[:5]}")
    if not dead and not dup_ids:
        lines.append(f"R4 TOC anchors: OK ({len(toc_anchors)} anchors, {len(id_set)} unique ids)")

    # R5 单文件自包含
    ext = EXT_REF_RE.findall(text) + URL_CSS_RE.findall(text)
    scripts = len(SCRIPT_RE.findall(text))
    if ext or scripts:
        issues.append(f"R5: recap must be self-contained (external refs={len(ext)}, <script>={scripts})")
    else:
        lines.append("R5 self-contained: OK")

    # R8 零脚本纪律（v4.31 · P3 纯 CSS 交互的守门人）
    events = EVENT_ATTR_RE.findall(text)
    js_urls = JS_URL_RE.findall(text)
    if events or js_urls:
        issues.append(
            f"R8: recap must stay script-free (inline event attrs={len(events)}, "
            f"javascript: URLs={len(js_urls)})"
        )
    else:
        lines.append("R8 zero-script discipline: OK")

    # R6 骨架完整
    n_kicker = len(KICKER_RE.findall(text))
    n_h1 = len(H1_RE.findall(text))
    n_lede = len(LEDE_RE.findall(text))
    n_part = len(PART_RE.findall(text))
    n_module = len(MODULE_RE.findall(text))
    skeleton = []
    if n_kicker < 1:
        skeleton.append("kicker")
    if n_h1 != 1:
        skeleton.append(f"H1={n_h1}(需=1)")
    if n_lede < 1:
        skeleton.append("lede")
    if n_part < 1:
        skeleton.append("PART")
    if n_module < 1:
        skeleton.append("module")
    if skeleton:
        issues.append("R6: recap skeleton incomplete: " + ", ".join(skeleton))
    else:
        lines.append(
            f"R6 skeleton: OK (kicker={n_kicker}, H1={n_h1}, lede={n_lede}, "
            f"PART={n_part}, module={n_module})"
        )

    # R7 语义块密度
    modules = split_modules(text)
    if not modules:
        issues.append("R7: no module section to measure")
    else:
        over_ins = []
        over_kw = []
        for i, mod in enumerate(modules, 1):
            ni = len(INS_RE.findall(mod))
            nk = len(KW_RE.findall(mod))
            if ni > MAX_INSIGHT_PER_MODULE:
                over_ins.append(f"module#{i}={ni}")
            if nk > MAX_KEYWORD_PER_MODULE:
                over_kw.append(f"module#{i}={nk}")
        if over_ins:
            issues.append(
                f"R7: insight per module > {MAX_INSIGHT_PER_MODULE}: " + ", ".join(over_ins[:5])
            )
        if over_kw:
            issues.append(
                f"R7: keyword per module > {MAX_KEYWORD_PER_MODULE}: " + ", ".join(over_kw[:5])
            )
        if not over_ins and not over_kw:
            lines.append(f"R7 semantic density: OK ({len(modules)} modules)")

    # R9 图元密度（v4.33 · P2-1）—— 每个 module 至少 1 个图元
    # （与 R2 **独立判定**：R2 管「图元够不够多样」，R9 管「每个 module 有没有图」）
    if modules:
        bare_modules = [i for i, mod in enumerate(modules, 1) if "<figure" not in mod.lower()]
        if bare_modules:
            issues.append(
                "R9: modules without any figure: "
                + ", ".join(f"module#{i}" for i in bare_modules[:10])
            )
        else:
            lines.append(
                f"R9 figure density: OK ({len(modules)}/{len(modules)} modules have a figure)"
            )

    # R10 图元保真（v4.34 · D3）—— 图元错误清单（V7–V11）必须零命中
    if origin is not None:
        fidelity = figure_fidelity_errors(text, origin)
        if fidelity:
            issues.extend(f"R10: figure fidelity: {f}" for f in fidelity)
        else:
            lines.append(f"R10 figure fidelity: OK ({len(figs)} figures, V7–V11 zero hits)")
    else:
        lines.append("R10 figure fidelity: SKIPPED (no --source)")

    # R11 溯源边界（v4.34 · D3）—— 溯源串不得切到半个词
    if origin is not None:
        cut = source_truncation_errors(figs, origin)
        if cut:
            issues.append(
                f"R11: source truncated mid-word ({len(cut)}): " + "; ".join(cut[:5])
            )
        else:
            lines.append("R11 source boundary: OK (no mid-word truncation)")
    else:
        lines.append("R11 source boundary: SKIPPED (no --source)")

    # R12 流水线可复现（v4.35 · F2）—— recap 必须能从输入骨架 md 端到端重建
    if input_md_text is not None:
        r12_issues, r12_notes = r12_reproducibility_errors(text, input_md_text, origin)
        issues.extend(r12_issues)
        lines.extend(r12_notes)
    else:
        lines.append("R12 pipeline reproducibility: SKIPPED (no --input-md)")

    # R13 引文质量（v5.4 · P1-4）—— 引述块不得是错词 / 破碎句 / 口癖碎片
    if input_md_text is not None:
        try:
            bad_terms = load_bad_terms(extra_paths=args.quote_terms)
        except FileNotFoundError as exc:
            issues.append(f"R13: quote quality: quote terms file not found: {exc}")
            bad_terms = {}
        except Exception:
            bad_terms = {}
        r13_total, r13_quote_issues = scan_recap_quotes(input_md_text, bad_terms)
        if r13_total == 0:
            lines.append("R13 quote quality: SKIPPED (no quote block in input md)")
        elif r13_quote_issues:
            issues.extend(f"R13: quote quality: {x}" for x in r13_quote_issues)
        else:
            lines.append(f"R13 quote quality: OK ({r13_total} quote(s) pass)")
    else:
        lines.append("R13 quote quality: SKIPPED (no --input-md)")

    # R14 强调密度 / R15 重复度（v5.10）—— recap 强调块不得淹没正文、不得互相复读
    r14_issues, r14_notes = r14_errors(text)
    issues.extend(r14_issues)
    lines.extend(r14_notes)
    r15_issues, r15_notes = r15_errors(text)
    issues.extend(r15_issues)
    lines.extend(r15_notes)

    # R16 同步门禁（v5.18 · P2-1）—— 正文 md 比 recap 新 ⇒ 陈旧 recap，判红
    if args.main_md:
        main_md = Path(args.main_md)
        if not main_md.exists():
            print(f"[FAIL] main-md not found: {main_md}")
            return 2
        try:
            recap_mtime = src.stat().st_mtime
            main_mtime = main_md.stat().st_mtime
        except OSError:
            recap_mtime = main_mtime = 0.0
        if main_mtime > recap_mtime:
            issues.append(
                f"R16: stale recap: 正文 `{main_md.name}` 比 `{src.name}` 新 ⇒ 改过正文未重生成 recap"
            )
        else:
            lines.append(f"R16 sync gate: OK (recap 不旧于 {main_md.name})")
    else:
        lines.append("R16 sync gate: SKIPPED (no --main-md)")

    report = ["# check_recap 报告", "", f"- 输入：`{src}`", ""]
    if args.source:
        report.append(f"- 溯源基准：`{args.source}`")
    if args.input_md:
        report.append(f"- 流水线输入骨架：`{args.input_md}`")
    if args.main_md:
        report.append(f"- 正文 md（R16 同步基准）：`{args.main_md}`")
    report += ["", "## 明细", ""]
    report += [f"- {line}" for line in lines]
    report += ["", "## 结论", ""]
    if issues:
        report += [f"- FAIL {issue}" for issue in issues]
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
    print("[OK] check_recap passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
