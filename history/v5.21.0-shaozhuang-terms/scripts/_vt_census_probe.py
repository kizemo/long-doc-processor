#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P0-1 取证：4 份 AI 录音笔 recap 样本的图元/版式/密度/语义色 census。
只读样本，落盘 JSON 供后续汇总。不修改任何样本文件。
"""
import re
import json
import os
import collections

SAMPLES = [
    r"C:\Temp\vt1_frame.html",
    r"C:\Temp\vt2_frame.html",
    r"C:\Temp\vt3_frame.html",
    r"C:\Temp\vt4_frame.html",
]
OUT = r"F:\soft\00selfmade\long-doc-processor\docs\evidence\_vt_census_raw.json"

TAG_RE = re.compile(r"<([a-zA-Z][\w-]*)")
CLASS_RE = re.compile(r'class="([^"]*)"')
ID_RE = re.compile(r'\sid="([^"]*)"')
STYLE_BLOCK_RE = re.compile(r"<style[^>]*>(.*?)</style>", re.S | re.I)
SVG_RE = re.compile(r"<svg\b.*?</svg>", re.S | re.I)
FIG_RE = re.compile(r"<figure\b.*?</figure>", re.S | re.I)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
SCRIPT_RE = re.compile(r"<script\b.*?</script>", re.S | re.I)
HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
RGB_RE = re.compile(r"rgba?\([^)]*\)")
VARDEF_RE = re.compile(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;}]+)")
VARUSE_RE = re.compile(r"var\(\s*(--[a-zA-Z0-9_-]+)")


def strip_noise(s):
    s = COMMENT_RE.sub(" ", s)
    s = SCRIPT_RE.sub(" ", s)
    return s


def context_of(html, pos, width=90):
    lo = max(0, pos - width)
    return re.sub(r"\s+", " ", html[lo:pos + width]).strip()


def analyze(path):
    raw = open(path, encoding="utf-8", errors="replace").read()
    html = strip_noise(raw)

    cls_counter = collections.Counter()
    class_by_sample = collections.defaultdict(set)
    for c in CLASS_RE.findall(html):
        for k in c.split():
            cls_counter[k] += 1
    for m in CLASS_RE.finditer(html):
        for k in m.group(1).split():
            class_by_sample[k].add(os.path.basename(path))

    tags = collections.Counter(TAG_RE.findall(html))
    ids = collections.Counter(ID_RE.findall(html))

    style_blocks = STYLE_BLOCK_RE.findall(raw)
    css = "\n".join(style_blocks)

    var_defs = collections.OrderedDict()
    for name, val in VARDEF_RE.findall(css):
        var_defs.setdefault(name, re.sub(r"\s+", " ", val).strip())
    var_use = collections.Counter(VARUSE_RE.findall(css))

    colors = collections.Counter()
    for m in HEX_RE.findall(css):
        colors[m.lower()] += 1
    for m in RGB_RE.findall(css):
        colors[re.sub(r"\s+", "", m)] += 1

    svgs = SVG_RE.findall(html)
    svg_detail = []
    for s in svgs:
        svg_detail.append({
            "len": len(s),
            "tags": sorted(set(TAG_RE.findall(s))),
            "has_fill": bool(re.search(r'fill\s*=', s)),
            "has_path_d": bool(re.search(r'\bd\s*=', s)),
            "viewbox": (re.search(r'viewBox="([^"]*)"', s) or [None, None])[1],
            "context": context_of(html, html.find(s)),
        })

    figs = FIG_RE.findall(html)
    fig_detail = []
    for f in figs:
        fig_cls = set()
        for c in CLASS_RE.findall(f):
            fig_cls.update(c.split())
        cap = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", f, re.S)
        cap_txt = re.sub(r"<[^>]+>", " ", cap.group(1)) if cap else ""
        cap_txt = re.sub(r"\s+", " ", cap_txt).strip()
        svg_in = len(SVG_RE.findall(f))
        img_in = len(re.findall(r"<img\b", f))
        fig_detail.append({
            "classes": sorted(fig_cls),
            "has_svg": svg_in,
            "has_img": img_in,
            "caption": cap_txt[:160],
            "caption_len": len(cap_txt),
            "inner_tags": sorted(set(TAG_RE.findall(f))),
            "context": context_of(html, html.find(f)),
        })

    # 模块 / 页 划分：优先 module / page / section 语义类
    def count_class(c):
        return sum(1 for m in CLASS_RE.finditer(html)
                   if c in m.group(1).split())

    modules = count_class("module")
    pages = count_class("page")
    sections = len(re.findall(r"<section\b", html))
    h2 = len(re.findall(r"<h2\b", html))
    h3 = len(re.findall(r"<h3\b", html))
    articles = len(re.findall(r"<article\b", html))

    # 语义色：把 hex 颜色按 hue 分桶太粗，这里改为记录「哪条 CSS 规则用了哪个色」
    rule_colors = collections.Counter()
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sel = m.group(1).strip().replace("\n", " ")
        sel = re.sub(r"\s+", " ", sel)[-70:]
        body = m.group(2)
        cols = [c.lower() for c in HEX_RE.findall(body)] + [re.sub(r"\s+", "", c) for c in RGB_RE.findall(body)]
        for c in cols:
            rule_colors[(sel, c)] += 1

    # 版式类分组：按前缀语义
    groups = collections.defaultdict(list)
    for k in cls_counter:
        head = k.split("-")[0]
        groups[head].append(k)

    return {
        "file": os.path.basename(path),
        "bytes": len(raw),
        "css_bytes": len(css),
        "tags": dict(tags),
        "classes": dict(cls_counter),
        "class_count": len(cls_counter),
        "ids": dict(ids),
        "var_defs": var_defs,
        "var_use": dict(var_use),
        "colors": dict(colors),
        "svg_count": len(svgs),
        "svg_detail": svg_detail,
        "figure_count": len(figs),
        "figure_detail": fig_detail,
        "counts": {
            "module": modules, "page": pages, "section": sections,
            "h2": h2, "h3": h3, "article": articles,
            "figure": len(figs), "svg": len(svgs),
            "img": len(re.findall(r"<img\b", html)),
            "script": len(re.findall(r"<script\b", raw)),
            "table": len(re.findall(r"<table\b", html)),
        },
        "rule_colors": [[s, c, n] for (s, c), n in rule_colors.most_common(200)],
        "class_groups": {g: sorted(v) for g, v in groups.items()},
    }


def main():
    data = [analyze(p) for p in SAMPLES]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

    # 控制台摘要（简短）
    print("=== 每份样本摘要 ===")
    for d in data:
        c = d["counts"]
        print(f"{d['file']}: {d['bytes']}B css={d['css_bytes']}B "
              f"fig={c['figure']} svg={c['svg']} module={c['module']} page={c['page']} "
              f"h2={c['h2']} h3={c['h3']} article={c['article']} script={c['script']} "
              f"cls={d['class_count']} img={c['img']}")
    allcls = collections.Counter()
    for d in data:
        for k, v in d["classes"].items():
            allcls[k] += v
    print(f"\n=== 全样本去重版式类: {len(allcls)} 种 ===")
    for k, v in allcls.most_common():
        where = "+".join(x["file"][2] for x in data if k in x["classes"])
        print(f"{v:4d}  {k:28s} [{where}]")
    print(f"\nJSON -> {OUT}")


if __name__ == "__main__":
    main()
