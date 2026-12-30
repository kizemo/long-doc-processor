#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dark_token_gate.py — V22「页面级暗色 token 层」判定（v5.11 · P2 方案①）。

背景
----
全文版笔记页面此前**没有**暗色层：浏览器「强制暗色」时 HTML 结构元素被自动反色，
内联 SVG 族（头部总览图）**不参与反色** ⇒ 深色页面上是一块刺眼白底。

v5.11 采用**方案① 页面级暗色 token 层**：长文页 CSS 里加一段
``@media (prefers-color-scheme: dark)``，作用域 ``body:not(.recap)``
（recap 页有 ``#rc-theme`` 手动开关，**必须不受影响**），
把 ``--ldp-*`` / ``--fig-*`` 两套 token 换成暗色取值，并逐条给出页面骨架与
``.fig-inter-*`` 交互族的暗色取值。图元颜色全部走 token ⇒ **渲染器零改动**。

判定（V22 · 四条）
-----------------
1. **声明两态** —— 长文页有 ``<meta name="color-scheme" content="light dark">``；
   recap 页**不得**有（它用手动开关，交给 UA 自动适配会与手动切换打架）；
   CSS 里必须有 ``color-scheme: light dark``。
2. **作用域隔离** —— 存在 ``prefers-color-scheme: dark`` 块，且块内**每条规则的每个
   选择器**都带 ``body:not(.recap)`` ⇒ recap 页绝不会被媒体查询抢走主题。
   另外要求：暗色块在源序上**晚于**主题预设（``ldp-theme-*``）⇒ 预设亮值被暗色压过；
   且暗色 token 规则要同时命中 **figure 级**主题预设。
3. **token 齐套** —— 暗色块里声明的 token 集合与亮色 ``:root`` **完全一致**（不缺、不多），
   且不得出现 token 层之外的自造变量。
4. **硬编码色覆盖** —— 亮色 CSS 里所有**带硬编码色**、且不是 token 定义
   （``:root`` 变量块 / ``ldp-theme-*`` 预设 / ``@media print``）的规则，
   暗色块必须**逐条**给出暗色取值（选择器归一化后一一对应）。

红线：暗色层**只加不减** —— 亮色 CSS 一行不动；V22 只保证暗色层与亮色层**齐套且不漏覆盖**。

Usage:
    python dark_token_gate.py <page.html> [--report <report.md>]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DARK_MEDIA = "prefers-color-scheme: dark"
SCOPE = "body:not(.recap)"

COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\s*\(|\bhsla?\s*\(")
TOKEN_RE = re.compile(r"(--[A-Za-z0-9_-]+)\s*:")
META_RE = re.compile(r"<meta\b[^>]*>", re.I)
BODY_RE = re.compile(r"<body\b([^>]*)>", re.I)
STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.I | re.S)
SCOPE_RE = re.compile(r"body:not\(\s*\.recap\s*\)")
TOKEN_FAMILIES = ("--ldp-", "--fig-")


# ----------------------------------------------------------------- 基础解析
def extract_css(html: str) -> str:
    """取页面里所有 <style> 段（长文页 1 段；recap 页 CSS + RECAP_CSS）。"""
    return "\n".join(STYLE_RE.findall(html or ""))


def is_recap_page(html: str) -> bool:
    """页面是不是 recap 页（<body class="recap…">）。"""
    m = BODY_RE.search(html or "")
    if not m:
        return False
    cls = re.search(r'class="([^"]*)"', m.group(1) or "")
    return bool(cls and re.search(r"(^|\s)recap(\s|$)", cls.group(1)))


def _strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css or "", flags=re.S)


def _match_brace(css: str, i: int) -> int:
    depth = 0
    n = len(css)
    while i < n:
        c = css[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return n - 1


def parse_rules(css: str, contexts: tuple = (), counter: list | None = None) -> list[dict]:
    """把 CSS 拆成规则列表（contexts + 选择器 + 声明体），忽略注释与 @keyframes。"""
    counter = counter if counter is not None else [0]
    out: list[dict] = []
    i = 0
    n = len(css)
    buf: list[str] = []
    while i < n:
        ch = css[i]
        if ch == "{":
            sel = "".join(buf).strip()
            buf = []
            j = _match_brace(css, i)
            body = css[i + 1:j]
            counter[0] += 1
            low = sel.lower()
            if low.startswith(("@media", "@supports")):
                out.extend(parse_rules(body, tuple(contexts) + (sel,), counter))
            elif sel.startswith("@"):
                pass  # @keyframes / @font-face 等：不产出普通规则
            else:
                out.append({"order": counter[0], "contexts": tuple(contexts),
                            "selector": sel, "decls": body})
            i = j + 1
            continue
        if ch in "};":
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    return out


def parse_css(css: str) -> list[dict]:
    """解析一段 CSS（自动去注释）⇒ 规则列表。"""
    return parse_rules(_strip_comments(css or ""))


def _split_selectors(sel: str) -> list[str]:
    return [s.strip() for s in (sel or "").split(",") if s.strip()]


def _normalize(sel: str) -> str:
    """归一化选择器：去掉长文页作用域前缀（body:not(.recap)），压缩空白。"""
    s = SCOPE_RE.sub("", sel or "")
    s = re.sub(r"\s+", " ", s).strip()
    return s or "body"


# ----------------------------------------------------------------- 分类
def _is_dark(rule: dict) -> bool:
    return any(DARK_MEDIA in c for c in rule["contexts"])


def _is_print(rule: dict) -> bool:
    return any("print" in c for c in rule["contexts"])


def _is_token_def(rule: dict) -> bool:
    """token 定义规则（:root 变量块 / ldp-theme-* 主题预设）—— 不参与硬编码覆盖判定。"""
    sel = rule["selector"].strip()
    if sel == ":root":
        return True
    return "ldp-theme-" in sel


def light_root_tokens(rules: list[dict]) -> set:
    """亮色 ``:root`` 里声明的 token。"""
    out: set = set()
    for r in rules:
        if _is_dark(r):
            continue
        if r["selector"].strip() == ":root":
            out |= set(TOKEN_RE.findall(r["decls"]))
    return out


def dark_tokens(rules: list[dict]) -> set:
    """暗色块里声明的 token。"""
    out: set = set()
    for r in rules:
        if _is_dark(r):
            out |= set(TOKEN_RE.findall(r["decls"]))
    return out


def hardcoded_selectors(rules: list[dict]) -> set:
    """亮色 CSS 里带硬编码色、且不是 token 定义的选择器集合（已归一化）。"""
    out: set = set()
    for r in rules:
        if _is_dark(r) or _is_print(r) or _is_token_def(r):
            continue
        if not COLOR_RE.search(r["decls"]):
            continue
        for s in _split_selectors(r["selector"]):
            out.add(_normalize(s))
    return out


def dark_covered_selectors(rules: list[dict]) -> set:
    """暗色块覆盖到的选择器集合（已归一化）。"""
    out: set = set()
    for r in rules:
        if not _is_dark(r):
            continue
        for s in _split_selectors(r["selector"]):
            out.add(_normalize(s))
    return out


# ----------------------------------------------------------------- 判定
def audit_dark_theme(html: str) -> list[str]:
    """V22：判定一个页面的暗色层。返回原因列表（空 = 通过）。"""
    reasons: list[str] = []
    html = html or ""
    css = extract_css(html)
    if not css.strip():
        return ["页面没有 <style> 段（无法判定暗色层）"]

    rules = parse_rules(_strip_comments(css))
    recap = is_recap_page(html)

    # ① 声明两态
    metas = [m for m in META_RE.findall(html) if re.search(r"color-scheme", m, re.I)]
    has_meta = any(re.search(r"content\s*=\s*[\"'][^\"']*light\s+dark", m, re.I)
                   for m in metas)
    if recap:
        if metas:
            reasons.append("recap 页不该声明 color-scheme（它有 #rc-theme 手动开关）")
    elif not has_meta:
        reasons.append('长文页缺少 <meta name="color-scheme" content="light dark">')
    if not re.search(r"color-scheme\s*:\s*light\s+dark", css):
        reasons.append("CSS 里没有 color-scheme: light dark 声明")

    # ② 暗色块存在 + 作用域隔离 + 源序
    dark_rules = [r for r in rules if _is_dark(r)]
    if not dark_rules:
        reasons.append(f"没有 @media ({DARK_MEDIA}) 暗色块")
        return reasons
    for r in dark_rules:
        for s in _split_selectors(r["selector"]):
            if not SCOPE_RE.search(s):
                reasons.append(f"暗色块里的选择器未隔离到长文页：{s}")
                break
    preset_orders = [r["order"] for r in rules
                     if "ldp-theme-" in r["selector"] and not _is_dark(r)]
    if preset_orders and min(r["order"] for r in dark_rules) <= max(preset_orders):
        reasons.append("暗色块在源序上必须晚于主题预设（否则预设的亮值会压过暗色）")
    token_sel = " ".join(s for r in dark_rules for s in _split_selectors(r["selector"]))
    if "figure" not in token_sel or "ldp-theme-" not in token_sel:
        reasons.append("暗色 token 规则必须同时命中 figure 级主题预设（figure.ldp-theme-*）")

    # ③ token 齐套
    dark_t = dark_tokens(rules)
    odd = sorted(t for t in dark_t if not t.startswith(TOKEN_FAMILIES))
    if odd:
        reasons.append("暗色块里出现 token 层之外的自造变量：" + "、".join(odd))
    light_t = {t for t in light_root_tokens(rules) if t.startswith(TOKEN_FAMILIES)}
    dk_t = {t for t in dark_t if t.startswith(TOKEN_FAMILIES)}
    missing = sorted(light_t - dk_t)
    extra = sorted(dk_t - light_t)
    if missing:
        reasons.append("暗色块缺 token：" + "、".join(missing))
    if extra:
        reasons.append("暗色块多 token（亮色 :root 里没有）：" + "、".join(extra))

    # ④ 硬编码色覆盖（recap 页跳过：recap 有自己的主题体系）
    if not recap:
        need = hardcoded_selectors(rules)
        have = dark_covered_selectors(rules)
        miss = sorted(need - have)
        if miss:
            reasons.append("暗色块未覆盖的硬编码色选择器：" + "、".join(miss))
    return reasons


def dark_summary(html: str) -> str:
    """报告行：本次判定了多少 token、覆盖了多少硬编码选择器。"""
    reasons = audit_dark_theme(html)
    css = extract_css(html or "")
    rules = parse_rules(_strip_comments(css)) if css.strip() else []
    dk = {t for t in dark_tokens(rules) if t.startswith(TOKEN_FAMILIES)}
    if reasons:
        return "V22 dark token layer: FAIL (" + reasons[0] + ")"
    return (f"V22 dark token layer: OK ({len(dk)} tokens, "
            f"{len(hardcoded_selectors(rules))} hardcoded selectors covered)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="V22 页面级暗色 token 层门禁")
    ap.add_argument("html", help="待判定的 HTML 页面")
    ap.add_argument("--report", help="报告输出路径（可选）")
    args = ap.parse_args(argv)

    path = Path(args.html)
    if not path.exists():
        print(f"[V22] 找不到文件：{path}", file=sys.stderr)
        return 2
    html = path.read_text(encoding="utf-8", errors="replace")
    reasons = audit_dark_theme(html)
    lines = [f"# V22 暗色层门禁报告 · {path.name}", "", dark_summary(html), ""]
    if reasons:
        lines.append("## 不通过项")
        for r in reasons:
            lines.append(f"- {r}")
    else:
        lines.append("## 结论")
        lines.append("PASS：暗色层齐套、作用域隔离到长文页、硬编码色全覆盖。")
    text = "\n".join(lines) + "\n"
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8", newline="\n")
    print(text.rstrip())
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main())
