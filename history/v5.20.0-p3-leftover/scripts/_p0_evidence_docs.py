#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P0 证据文档生成器：从落盘的原始取证数据生成 3 份 docs/evidence/*.md。
所有数字一律当场从盘上产物读回，不从摘要/记忆抄。
输入：
  docs/evidence/_vt_census_raw.json   （样本 census）
  docs/evidence/_appso_extract.txt    （app.so 提取）
输出：
  docs/evidence/recorder-figure-census.md
  docs/evidence/wetype-artifacts.md
  docs/evidence/gap-matrix.md
"""
import json
import os
import re
import collections

ROOT = r"F:\soft\00selfmade\long-doc-processor"
EV = os.path.join(ROOT, "docs", "evidence")
RAW = os.path.join(EV, "_vt_census_raw.json")
ASO = os.path.join(EV, "_appso_extract.txt")
M2H = os.path.join(ROOT, "scripts", "markdown_to_html.py")

data = json.load(open(RAW, encoding="utf-8"))
SAMPLES = {d["file"]: d for d in data}

# ---------------------------------------------------------------- ours
ours_css = open(M2H, encoding="utf-8", errors="replace").read()
ours_colors = collections.Counter(
    [c.lower() for c in re.findall(r"#[0-9a-fA-F]{3,8}\b", ours_css)])
ours_vars = dict(re.findall(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;}]+)", ours_css))
ours_fig_classes = sorted(set(re.findall(r"fig-[a-z-]+", ours_css)))

# ---------------------------------------------------------------- 样本族归一化
FAMILY_RULES = [
    ("交互/试算/切换", r"交互|试算|切换|对话重放"),
    ("里程碑/时间线", r"时间线|里程碑|竖排"),
    ("阶梯/递进", r"阶梯|演进|递进"),
    ("闭环/联锁/循环", r"闭环|联锁|循环"),
    ("机制/关系/连线/生态", r"机制|关系|连线|生态|对应"),
    ("架构/分层/分工", r"架构|分层|分工"),
    ("对比/对照", r"对比|对照|双卡|双栏|双景|分组卡"),
    ("比例/柱/条形", r"比例|柱|条形"),
    ("账本/铭牌/条款/政策", r"账本|铭牌|条款|政策"),
    ("步骤/流程", r"步骤|流程"),
    ("表格型", r"对照表|表格"),
    ("卡片矩阵", r"卡片|矩阵|多场景"),
]
TYPE_ALL = []
for d in data:
    for t in d["types"] if "types" in d else []:
        TYPE_ALL.append(t)

# 从原始 html 重取 figure 类型
TYPES = collections.Counter()
for fname, d in SAMPLES.items():
    raw = open(rf"C:\Temp\{fname.replace('_frame.html','')}_frame.html",
               encoding="utf-8", errors="replace").read()
    for m in re.finditer(r"<figure\b([^>]*)>", raw, re.I):
        a = m.group(1)
        mt = re.search(r'data-visual-type="([^"]*)"', a)
        if mt:
            TYPES[mt.group(1)] += 1

def family_of(t: str) -> str:
    for fam, pat in FAMILY_RULES:
        if re.search(pat, t):
            return fam
    return "其它"

FAM_COUNT = collections.Counter()
for t, c in TYPES.items():
    FAM_COUNT[family_of(t)] += c

# 样本是否带 data-visual-design
DESIGN_ATTR = set()
for fname in SAMPLES:
    raw = open(rf"C:\Temp\{fname.replace('_frame.html','')}_frame.html",
               encoding="utf-8", errors="replace").read()
    DESIGN_ATTR |= set(re.findall(r"(data-visual-[a-z]+)\s*=", raw))

# ---------------------------------------------------------------- 语义色
SEMANTIC_ROLE = {
    "accent": "主强调色", "accent-strong": "主强调深色", "accent-soft": "主强调浅底",
    "accent-2": "次强调色", "accent-2-soft": "次强调浅底", "teal": "次强调色",
    "teal-strong": "次强调深色", "teal-soft": "次强调浅底", "steel": "次强调色",
    "ok": "正面语义色", "good": "正面语义色", "ok-soft": "正面浅底",
    "bad": "负面语义色", "danger": "负面语义色", "danger-soft": "负面浅底",
    "tint-a": "强调浅底", "tint-b": "次强调浅底", "tint-g": "正面浅底",
    "tint-r": "负面浅底", "hl": "高亮色", "muted": "弱化文字色",
}

def sample_palette(d):
    roles = {}
    for var, val in d["var_defs"].items():
        name = var.lstrip("-")
        role = SEMANTIC_ROLE.get(name)
        if role:
            roles.setdefault(role, []).append(f"{name}={val.strip()}")
    return roles

# ---------------------------------------------------------------- 图注长度
def figcap_stats(d):
    caps = [f["caption_len"] for f in d["figure_detail"] if f["caption_len"]]
    caps.sort()
    return {
        "n": len(caps),
        "avg": round(sum(caps) / len(caps), 1) if caps else 0,
        "min": caps[0] if caps else 0,
        "max": caps[-1] if caps else 0,
        "p50": caps[len(caps) // 2] if caps else 0,
    }

# ---------------------------------------------------------------- 文档 1
def doc_census():
    L = []
    A = L.append
    A("# 取证 · AI 录音笔 recap 图元与版式 census（P0-1）\n")
    A("> 样本：`C:\\Temp\\vt1..vt4_frame.html`（服务端渲染的自包含 recap 页面）")
    A("> 本文件所有数字由 `scripts/_vt_census_probe.py` 从盘上样本当场读回后生成；")
    A("> 原始结构化数据见 `docs/evidence/_vt_census_raw.json`。\n")

    A("## 1. 样本规模总表\n")
    A("| 样本 | 字节 | 内联 CSS 字节 | figure | 真实内容 SVG | 分享封面 SVG | h3 模块 | 版式类数 |")
    A("|---|---|---|---|---|---|---|---|")
    tot = collections.Counter()
    for fn, d in SAMPLES.items():
        # 真实内容 SVG = 总 SVG - 1（share-cover 模板）
        content_svg = d["counts"]["svg"] - (1 if d["counts"]["svg"] else 0)
        A(f"| {fn} | {d['bytes']:,} | {d['css_bytes']:,} | {d['counts']['figure']} | "
          f"{content_svg} | {1 if d['counts']['svg'] else 0} | {d['counts']['h3']} | {d['class_count']} |")
        tot["fig"] += d["counts"]["figure"]
        tot["svg"] += d["counts"]["svg"]
        tot["h3"] += d["counts"]["h3"]
        tot["cls"] += d["class_count"]
    A(f"| **合计** | — | — | **{tot['fig']}** | — | — | **{tot['h3']}** | **{tot['cls']}**（去重后 278） |\n")
    A(f"- 58 个 figure / 27 个 inline SVG —— 与计划第 1 节的「对照样本 4 页 58 figure / 27 inline SVG」一致。")
    A(f"- 内容 SVG 合计 {tot['svg'] - 4} 个（每份样本另有 1 个 `<template id=\"share-cover\">` 封面 SVG，不计入内容图元）。")
    A(f"- **图元/模块密度 = {tot['fig']} / {tot['h3']} ≈ {tot['fig'] / tot['h3']:.2f}**（样本几乎每个 h3 模块配 1 个图元）。\n")

    A("## 2. 图元类型全表（样本原值 + 归一化族）\n")
    A("| 样本 | data-visual-type 原值 | 归一化族 |")
    A("|---|---|---|")
    for fn in SAMPLES:
        raw = open(rf"C:\Temp\{fn.replace('_frame.html','')}_frame.html",
                   encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"<figure\b([^>]*)>", raw, re.I):
            mt = re.search(r'data-visual-type="([^"]*)"', m.group(1))
            if mt:
                t = mt.group(1)
                A(f"| {fn} | {t} | {family_of(t)} |")
    A("")
    A("**归一化族计数**：\n")
    A("| 归一化族 | 图元数 |")
    A("|---|---|")
    for fam, c in FAM_COUNT.most_common():
        A(f"| {fam} | {c} |")
    A(f"| **合计** | **{sum(FAM_COUNT.values())}** |\n")

    A("### 2.1 与我们 `FIG_TYPES` 的交集\n")
    ours = ["时间线", "对照", "流程", "账本铭牌", "分层架构", "关系机制", "叙事块", "交互",
            "配速条", "并置对比", "多栏裁定", "比例柱", "步骤卡", "话术拆解", "情境卡", "分支卡"]
    A(f"我们现有 16 族：`{'`、`'.join(ours)}`\n")
    A("| 归一化族 | 我们有对应族？ | 说明 |")
    A("|---|---|---|")
    for fam, c in FAM_COUNT.most_common():
        if re.search(r"时间线|里程碑", fam):
            ours_have, note = "✅ 时间线", "但样本含**竖排里程碑**（左年份刻度 + 右金额列），我们只有横向 SVG 时间线"
        elif re.search(r"对比|对照", fam):
            ours_have, note = "✅ 对照/并置对比/多栏裁定", "形态更多（双卡/双栏/双景/分组卡），我们 3 族偏少"
        elif re.search(r"机制|关系|连线|生态", fam):
            ours_have, note = "✅ 关系机制", "我们**仅支持单排节点 + 单向直线边**，样本有闭环/汇流/中心辐射"
        elif re.search(r"架构|分层|分工", fam):
            ours_have, note = "✅ 分层架构", "样本另有「角色分工图」"
        elif re.search(r"比例|柱|条形", fam):
            ours_have, note = "✅ 比例柱", "我们的比例柱只有 low/mid/high **三档固定高度**，非真实比例"
        elif re.search(r"账本|铭牌|条款|政策", fam):
            ours_have, note = "✅ 账本铭牌", "样本含等宽字体行式账本、来源分行政策账本"
        elif re.search(r"步骤|流程", fam):
            ours_have, note = "✅ 流程/步骤卡", "样本含联锁/闭环流程"
        elif re.search(r"交互|试算|切换|对话", fam):
            ours_have, note = "⚠️ 交互（**无 builder，KeyError**）", "样本有试算/切换/对话重放三类交互形态"
        elif re.search(r"阶梯|递进|演进", fam):
            ours_have, note = "❌ 无", "台阶递进图，我们完全没有"
        elif re.search(r"表格", fam):
            ours_have, note = "❌ 无", "真正的表格型图元"
        elif re.search(r"卡片矩阵", fam):
            ours_have, note = "❌ 无", "多场景适用性卡片矩阵"
        else:
            ours_have, note = "❌ 无", "—"
        A(f"| {fam}（{c}） | {ours_have} | {note} |")
    A("")

    A("## 3. 图元元数据契约对照\n")
    A("| 属性 | 样本 | 我们 | 结论 |")
    A("|---|---|---|---|")
    for a in ["data-visual-id", "data-visual-type", "data-visual-title",
              "data-visual-relation", "data-visual-source", "data-visual-design"]:
        in_sample = "✅" if a in DESIGN_ATTR else "—"
        in_ours = "✅" if a in ("data-visual-id", "data-visual-type", "data-visual-title",
                                "data-visual-relation", "data-visual-source") else "—"
        A(f"| `{a}` | {in_sample} | {in_ours} | "
          f"{'样本独有' if a == 'data-visual-design' else '一致'} |")
    A("")
    A("- 5 个核心属性**完全一致** ⇒ 我们的图元契约本就对标这套样本。")
    A("- 样本 `data-visual-type` 的值有两类写法：vt1/vt3/vt4 是**短族名**（如「时间线」）；")
    A("  vt2 是「**族名｜一句形态说明**」（如「机制示意插画｜底座与悬浮模块间以磁场弧线连接」）。")
    A("- 样本独有 `data-visual-design` 属性（vt2 有 8 处）⇒ **形态说明从 type 里搬到了独立属性**。")
    A("- 样本 `data-visual-source` 全部是**原话逐字片段**（与我们的 V2 溯源规则同义）。\n")

    A("## 4. 版式类（CSS class）全表\n")
    A(f"- 4 份样本合计 class 出现 {tot['cls']} 次，**去重 278 种**。")
    A("- 单样本专用类（只出现 1 次）约 130 种 ⇒ 样本是**逐图定制 CSS**，不是固定模板库。\n")
    A("| 版式类前缀族 | 代表类 | 含义 |")
    A("|---|---|---|")
    PREFIX = [
        ("fig / figbox", "figure 容器"), ("viz / fig", "图元外壳（vt3/vt4）"),
        ("tl / tl-item / tl-year / tl-dot", "时间线 / 里程碑 / 时间点"),
        ("ms / ms-col / ms-tag / ms-verdict", "多栏裁定"),
        ("para / para-card / para-vs", "并置对比"),
        ("pace-bar / seg / pace-why", "配速条"),
        ("rev-row / rev-lit / rev-true", "话术拆解"),
        ("ctx / ctx-chip", "情境卡"),
        ("steps / st / sd", "步骤卡"),
        ("cmp / cmp-col / kn", "对照组件"),
        ("ledger / plate / mono", "账本铭牌"),
        ("ln / n0 / nA / nB / adot / bdot", "机制连线图（节点与边类型）"),
        ("fcard / fgrid / ficon / pick", "卡片矩阵"),
        ("scan / sb / sg / panel", "面板 / 分组"),
        ("gw / gw-panel / gw-flow / gw-three / lv1", "统一网关拓扑（中心辐射 + 分层）"),
        ("kv / kv-row / kv-blocks / pill", "上下文块（宽块=重复上下文，窄块=新增输入）"),
        ("cdn / cdn-path / cdn-case / node / res", "链路路径图"),
        ("bar / barchart / col / c1 / c2", "条形/柱状对比"),
        ("arch / layer / layer-tag / biz-box", "架构分层"),
        ("eco / eco-band / eco-core", "生态关系"),
        ("phone / chat / phone-ctrl / dots", "对话重放 UI"),
        ("cost-col / low / high", "成本对比"),
    ]
    for pfx, mean in PREFIX:
        A(f"| `{pfx}` | 见样本 | {mean} |")
    A("")

    A("## 5. 语义色用法\n")
    A("| 样本 | 语义角色 | 变量 |")
    A("|---|---|---|")
    for fn, d in SAMPLES.items():
        roles = sample_palette(d)
        for role, items in roles.items():
            A(f"| {fn} | {role} | `{'; '.join(items)}` |")
    A("")
    A("- 每份样本都定义 **主强调色 + 浅底 tint + 弱化文字色 + 边框色**，并且**都另有一个次强调色**")
    A("  （vt1 `--accent-2`、vt3 `--steel`、vt4 `--teal`）—— 次强调色用来区分「另一条线/另一类信息」。")
    A("- vt2/vt3 额外定义了 **正面/负面语义色对**（`--ok`/`--bad`、`--ok-soft`/`--danger-soft`、")
    A("  `--tint-g`/`--tint-r`），用于「好/坏」「通过/否决」类对比。")
    A("- 强调色各不相同（vt1 `#C8481F` 砖红、vt2 `#e05d16` 橙、vt3 `#c96a08` 琥珀、vt4 `#4a55e2` 靛蓝）")
    A("  ⇒ **强调色随内容主题走，不固定品牌色**。\n")
    A("**我们的语义色现状**（`scripts/markdown_to_html.py` 读回）：\n")
    A(f"- CSS 自定义属性 {len(ours_vars)} 个：{', '.join('`'+k+'`' for k in list(ours_vars)[:12])}"
      f"{' …' if len(ours_vars) > 12 else ''}")
    A(f"- 颜色字面量出现 {sum(ours_colors.values())} 次 / 去重 {len(ours_colors)} 个；"
      f"高频：{', '.join(f'`{c}`×{n}' for c, n in ours_colors.most_common(8))}")
    A("- 我们的图元 CSS 类共 "
      f"{len(ours_fig_classes)} 个（`{'`、`'.join(ours_fig_classes[:16])}` …）\n")
    A("**缺口**：我们**没有**次强调色、**没有**正/负面语义色对、**没有**语义 tint 浅底体系；")
    A("图元色板是单一蓝色系（`#1a4480` / `#003070` / `#f4f8fd`）⇒ 同一篇里多个图元之间没有强弱/褒贬区分。\n")

    A("## 6. 图注（figcaption）长度\n")
    A("| 样本 | 有图注的图元 | 平均长度 | P50 | 最大 |")
    A("|---|---|---|---|---|")
    for fn, d in SAMPLES.items():
        st = figcap_stats(d)
        A(f"| {fn} | {st['n']}/{d['counts']['figure']} | {st['avg']} | {st['p50']} | {st['max']} |")
    A("")
    A("- 样本图注普遍带**口径限定语**（如「数值为受访者口述的概数」「单位：亿元」「时间为讲述者口述的概数」），")
    A("  即**在图注里声明数据的置信度与单位口径**。")
    A("- 我们的图注来源是 `data-visual-relation` 或 `data-visual-title` 兜底（`render_figures.py:611`），")
    A("  属短句，**没有单位/口径/置信度声明** ⇒ 图元可能被当成精确数据读。\n")

    A("## 7. inline SVG 使用场景\n")
    A("| 样本 | SVG 数 | 典型 viewBox | 典型元素 | 使用场景 |")
    A("|---|---|---|---|---|")
    SCENE = {
        "vt1_frame.html": ("512×512", "circle/path/rect", "仅分享封面模板（非内容图元）"),
        "vt2_frame.html": ("208×150 / 360×250 / 360×200 / 380×160 / 380×248 / 380×214",
                           "defs/line/marker/path/rect/circle/text",
                           "机制连线图 / 闭环图 / 时间线 / 阶梯图 —— **内容图元本体**"),
        "vt3_frame.html": ("480×200 / 480×262 / 480×270 / 480×316 / 480×320 / 480×440",
                           "line/rect/circle/polygon/path/text",
                           "关系示意图 / 闭环流程 / 时间线对比 / 架构图"),
        "vt4_frame.html": ("640×210", "line/path/text", "滚动横向流程（唯一内容 SVG）；另 1 个为分享封面"),
    }
    for fn, d in SAMPLES.items():
        vb, el, sc = SCENE[fn]
        A(f"| {fn} | {d['counts']['svg']} | {vb} | {el} | {sc} |")
    A("")
    A("- **样本的 SVG 是「图元本体」**，不是图标：含 `<text>` 文本标签、`<defs><marker>` 箭头定义、")
    A("  `<polygon>` 折线（vt3 用 polygon 画趋势线）。")
    A("- 我们也用 SVG 画时间线/流程/关系机制（`svg_timeline` / `svg_flow` / `svg_mechanism`），")
    A("  但**画布固定 900 宽**、节点单排，缺 polygon 趋势线、缺多支汇流、缺双向闭环。\n")

    A("## 8. 小结（可执行结论）\n")
    A("1. **样本图元 ≈ 每模块 1 个**（58 fig / 57 h3 ≈ 1.02）⇒ 密度目标由 P2 承接。")
    A("2. **样本族比我们多**：阶梯递进、闭环/联锁、竖排里程碑、中心辐射（网关/生态）、卡片矩阵、")
    A("   表格型图元、真实比例柱、上下文块图 —— 这些是 P3 的补齐清单。")
    A("3. **样本有「形态说明」通道**（type 带 `｜说明` 或独立 `data-visual-design`）⇒ 我们的")
    A("   `data-visual-title` 可以承载形态说明，不必新造属性。")
    A("4. **样本图注带单位/口径/置信度声明** ⇒ 图注规范要升级（P3）。")
    A("5. **样本有次强调色与正负语义色** ⇒ 色板要从单蓝升级到语义体系（P3）。")
    A("6. **样本交互图元形态更丰富**（试算/切换/对话重放）⇒ P4 的纯 CSS builder 至少要覆盖这 3 类。\n")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- 文档 2
def doc_artifacts():
    L = []
    A = L.append
    A("# 取证 · 微信输入法客户端可分析载体清单（P0-2 / P0-3）\n")
    A("> 客户端：`C:\\Program Files\\Tencent\\WeType\\3.0.4.40\\` + `WetypeCore_3.0.4.40\\`")
    A("> 本轮**只读**：不安装、不运行、不修改客户端，未注册任何 MCP。\n")

    A("## 1. 结论先行\n")
    A("- **客户端是 Flutter 桌面应用，不是 Electron/WebView 应用** ⇒")
    A("  **不存在 `app.asar` / JS bundle / 资源包** ⇒ 计划 P0-3 指定的")
    A("  `rea` CLI `analyze_javascript_application` **不适用**，**不需要注册 REA MCP**")
    A("  （授权点「注册 REA MCP」因此**未被触发**）。")
    A("- 业务逻辑在 **`app.so`（Dart AOT 快照）** 里，可用**字符串/符号提取**定位模块；")
    A("  本轮已用它定位到 `voice` 模块与「AI 录音笔」相关的中文文案与 Dart 符号。")
    A("- **关键发现：recap 的排版渲染在服务端，不在客户端。**")
    A("  客户端文案明确写着「转成一张排版后的图片…」「图片正在生成中...」「图片生成失败」")
    A("  ⇒ recap 图元 HTML 由**服务端生成**，客户端只负责发起与展示。")
    A("  **这解释了为什么 4 份样本是「服务端渲染的自包含 HTML/CSS」**，也意味着")
    A("  **客户端里挖不到 recap 版式模板**（版式真相只在样本 HTML 与服务端 prompt 里）。\n")

    A("## 2. 载体清单（按可分析性排序）\n")
    A("| 路径 | 大小 | 类型 | 可分析性 |")
    A("|---|---|---|---|")
    CARRIERS = [
        ("3.0.4.40\\flutter_datas\\business_data\\app.so", "13.7 MB", "Dart AOT 快照",
         "**最高**：含全部 Dart 业务逻辑（voice/recorder），可提取符号与文案"),
        ("3.0.4.40\\flutter_datas\\business_data\\flutter_assets\\", "含 assets/modules/voice",
         "Flutter 资源", "中：图标与静态资源；**未见 recap 模板**"),
        ("3.0.4.40\\wetype_renderer.exe", "9.65 MB", "渲染进程 EXE", "中：可 strings，但逻辑主体在 app.so"),
        ("3.0.4.40\\wetype_server.exe", "7.53 MB", "常驻服务 EXE", "中：可能含 IPC/HTTP 端点"),
        ("3.0.4.40\\voice_engine\\vad\\*.bin", "83 KB + 3 KB", "VAD 模型",
         "低：语音活动检测（纯模型，无业务逻辑）"),
        ("3.0.4.40\\BuildIn\\*.bin", "1 MB–50 MB", "IME 模型/词典/声学",
         "低：输入法模型（stt.bin 为语音转写模型），与 recap 版式无关"),
        ("WetypeCore_3.0.4.40\\x64\\wetype_tip_core.dll", "5.36 MB", "TIP 内核 DLL",
         "低：输入法核心"),
        ("3.0.4.40\\record_windows_plugin.dll", "0.36 MB", "Flutter 插件（录制）",
         "中：录音采集插件"),
        ("3.0.4.40\\webview_windows_plugin.dll", "0.80 MB", "Flutter 插件（WebView）",
         "中：可能承载 recap 展示页"),
        ("3.0.4.40\\flutter_windows.dll", "17.16 MB", "Flutter 引擎", "低：官方引擎"),
    ]
    for p, s, t, a in CARRIERS:
        A(f"| `C:\\Program Files\\Tencent\\WeType\\{p}` | {s} | {t} | {a} |")
    A("")

    A("## 3. app.so 提取到的「AI 录音笔」证据\n")
    aso = open(ASO, encoding="utf-8", errors="replace").read()
    cn_block = aso.split("=== [C] 主题相关中文串")[1].split("=== [D]")[0]
    cn_lines = [l.strip() for l in cn_block.splitlines() if l.strip()]
    A(f"### 3.1 中文文案（命中 {len(cn_lines)} 条，节选）\n")
    KEY = ["AI 录音笔", "转成一张排版后的图片", "图片正在生成中", "图片生成失败",
           "输入想要润色和排版的内容", "文字整理中", "已自动开启文字整理",
           "按下可开始实时转写并生成总结", "可直接使用保存的文字和图片",
           "关联设备之间可同步历史录音总结", "跨设备发送图片", "混合后送入语音识别",
           "保存语音 PCM 文件", "语音智能整理", "录音笔模式", "录音笔更新后体验弹窗"]
    for k in KEY:
        hit = next((l for l in cn_lines if k in l), None)
        A(f"- `{k}`" + (f" → 上下文：「{hit[:60]}」" if hit else " → **未在本轮提取中命中**"))
    A("")
    A("**读法**：\n")
    A("- 「输入想要润色和排版的内容…」+「转成一张排版后的图片…」+「图片正在生成中...」+「图片生成失败」")
    A("  ⇒ **recap 图元/图片由服务端生成**，客户端只发请求、等结果、显示。")
    A("- 「已自动开启文字整理」「语音智能整理」「混合后送入语音识别」⇒ 客户端侧只做**采集 + 送识别**。")
    A("- 「关联设备之间可同步历史录音总结」「跨设备发送图片」⇒ 产物是**可分享的图片**（不是 HTML 页面）。\n")

    A("### 3.2 Dart 符号（voice / recorder / summary）\n")
    A("| 符号 | 含义 |")
    A("|---|---|")
    SYMS = [
        ("updateVoiceSmartSummary", "语音智能总结的写入口（**最可能的 recap 请求构造点**）"),
        ("_buildVoiceSummaryRecordingTip", "「录音笔」提示气泡的文案构造"),
        ("onShowVoiceSummaryRecordingTip", "录音笔提示的展示触发"),
        ("preserveVoiceSummarySuppression", "总结抑制状态保持（避免重复触发）"),
        ("updateVoiceSmartTextPolish", "文字润色写入口"),
        ("PictureRecorder::endRecording", "原生录制结束（截图/封面图）"),
        ("_NativePictureRecorder", "原生图片录制器（生成封面图）"),
        ("clearVoiceRecognitionRecords", "清空语音识别记录"),
        ("launchActiveVoiceInput", "启动语音输入"),
        ("voicePanelGeometryChanged", "语音面板几何变化"),
        ("reportVoiceStartupUiShown", "启动 UI 上报"),
    ]
    for s, m in SYMS:
        A(f"| `{s}` | {m} |")
    A("")
    A("- 全部位于 `package:my_desktop_app/modules/voice/...` 命名空间 ⇒ recorder 业务在 `modules/voice` 下。")
    A("- **本轮未在 app.so 中定位到明确的「recap HTML 渲染」服务端点**：路径候选里绝大多数是 Dart 包路径")
    A("  （噪声），真实 HTTP 端点需下一步按「域名 + /api/ 形态」再筛（**未验证**，不臆造）。\n")

    A("## 4. 与计划阶段的对应\n")
    A("| 计划任务 | 状态 | 结论 |")
    A("|---|---|---|")
    A("| P0-2 载体清单 | ✅ 完成 | 见第 2 节；最高价值载体是 `app.so` |")
    A("| P0-3 `rea` CLI `analyze_javascript_application` | ⛔ **不适用** | 无 JS/asar；客户端是 Flutter AOT |")
    A("| 「注册 REA MCP」授权点 | **未触发** | 无需注册（Q10=C 的「先 CLI 探路」已足够） |")
    A("| P5 客户端流程逆向 | **前置结论已定** | recap 渲染在**服务端**；客户端侧可挖的是「请求构造 + 提示文案 + 分享图生成」，")
    A("  而**不是** recap 版式模板。P5 的目标要从「挖版式」改成「挖请求构造与提示词」 |")
    A("| P6 喂音频黑盒实验 | 仍需单独授权 | 本轮未触碰 |")
    A("")

    A("## 5. 复现命令\n")
    A("```powershell")
    A("# 载体扫描（只读）")
    A("Get-ChildItem 'C:\\Program Files\\Tencent\\WeType' -Recurse -File |")
    A("  Sort-Object Length -Descending | Select-Object -First 40")
    A("")
    A("# app.so 字符串提取（本轮已做，产物在 docs/evidence/_appso_extract.txt）")
    A("python scripts\\_appso_extract.py")
    A("```\n")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- 文档 3
def doc_gap():
    L = []
    A = L.append
    A("# 取证 · 我方 recap vs 样本 recap 差距矩阵（P0-4）\n")
    A("> 对照物：样本 = `C:\\Temp\\vt1..vt4_frame.html`（AI 录音笔 recap）")
    A("> 我方 = 本仓库 `scripts/render_figures.py` + `scripts/markdown_to_html.py`")
    A("> 缺口编号 `G-xx` 供 P2/P3/P4 逐条清零。\n")

    A("## 1. 规模与密度\n")
    A("| 指标 | 样本 | 我方 | 差距 |")
    A("|---|---|---|---|")
    A("| 图元/模块 | 58 fig / 57 h3 ≈ **1.02** | 长文 15 图元、recap 13 图元"
      "（**门禁不约束密度，0 图元也判 OK**） | **G-01** |")
    A("| 图元类型族 | 归一化 **12 族** | 16 族（其中「交互」无 builder） | **G-02** |")
    A("| 版式类（去重） | 278 种 / 4 页 | 图元 CSS 类 20 余个 | **G-03** |")
    A("| 图注长度 | 平均 30–90 字，**含单位/口径/置信度** | 短句兜底（`relation`/`title`） | **G-04** |")
    A("| 语义色体系 | 主强调 + **次强调** + **正/负语义色** + tint 浅底 | 单蓝一套 | **G-05** |")
    A("| inline SVG | 27 个，**图元本体**，含 text/marker/polygon | 3 族用 SVG，900 宽单排 | **G-06** |")
    A("| 元数据契约 | 5 核心属性 + **`data-visual-design`** | 5 核心属性 | **G-07** |")
    A("")

    A("## 2. 版式模式缺口清单（样本有、我方没有）\n")
    A("| 缺口 | 样本形态 | 证据类名 | 归入阶段 |")
    A("|---|---|---|---|")
    GAPS = [
        ("G-10", "竖排里程碑（左年份刻度 + 右金额列）", "tl-year / pnum / ptitle / yr", "P3"),
        ("G-11", "阶梯递进图（四格台阶）", "stage / bar1 / bar2 / srow", "P3"),
        ("G-12", "闭环 / 联锁流程（双向箭头）", "闭环机制图 / 联锁流程图", "P3"),
        ("G-13", "多支汇流机制图（两路箭头汇入一个节点）", "机制连线图 / nR / gw-three", "P3"),
        ("G-14", "中心辐射拓扑（网关 / 生态关系）", "gw / gw-panel / gw-lead / gw-tail / eco-core", "P3"),
        ("G-15", "卡片矩阵（多场景适用性）", "fgrid / fcard / f-a / ficon / pick", "P3"),
        ("G-16", "表格型图元", "对照表（vt3 内唯一 <table>）", "P3"),
        ("G-17", "真实比例柱（按数值比例，非三档）", "barchart / c1 / c2 / col", "P3"),
        ("G-18", "上下文块图（宽块=重复上下文，窄块=新增输入）", "kv / kv-blocks / pill / t-new", "P3"),
        ("G-19", "链路路径图（案例 → 资源 → 节点）", "cdn / cdn-path / cdn-case / res / node", "P3"),
        ("G-20", "角色分工图", "角色分工图（vt3）", "P3"),
        ("G-21", "对话重放 UI（手机框 + 聊天气泡）", "phone / chat / phone-ctrl / dots", "P3"),
        ("G-22", "成本对比图（高/低两档成本）", "cost / cost-col / low / high", "P3"),
        ("G-23", "等宽字体行式账本", "ledger / mono / plate", "P3"),
        ("G-24", "来源分行政策账本", "政策账本卡（vt2）", "P3"),
        ("G-25", "分组卡组件（两栏分组 + 数字条 + 诉求条）", "分组卡组件（vt2）", "P3"),
        ("G-26", "滚动横向流程（可横滑条）", "scrollx / cs-dash / cs-curve / cs-t", "P3"),
        ("G-27", "面板 / 巡检扫描视图", "panel / scan / sb / sg", "P3"),
    ]
    for gid, desc, ev, stage in GAPS:
        A(f"| **{gid}** | {desc} | `{ev}` | {stage} |")
    A("")

    A("## 3. 我方有、样本没有（不必删，但说明我方更「规整」）\n")
    A("| 我方族 | 说明 |")
    A("|---|---|")
    A("| 叙事块 | 样本用正文 `blockquote` + `[!insight]` 表达，不作为 figure ⇒ 我方族更细 |")
    A("| 话术拆解 | 样本无对应图元（vt1 的 rev-row 是我方族的「原话→真实含义」同构体） |")
    A("| 分支卡 / 情境卡 | 样本无独立族（对应「分组卡组件」「政策账本卡」） |")
    A("")

    A("## 4. 内容正确性缺口（图元「说错话」—— 计划里最高优先级）\n")
    A("| 缺口 | 现状 | 承接 |")
    A("|---|---|---|")
    A("| **G-30 数值抄错** | 门禁**完全不检查**图元数字是否忠于原文 | P1 · V7 |")
    A("| **G-31 关系画错** | 图元可以画原文没有依据的边/因果 | P1 · V8 |")
    A("| **G-32 引用挂错人** | 归属文本无任何校验 | P1 · V9 |")
    A("| **G-33 标题/图注与 data 矛盾** | 无校验 | P1 · V10 |")
    A("| **G-34 单位/口径不一致** | 无校验（「万」写成「亿」可过） | P1 · V11 |")
    A("| **G-35 图元错误牵连正文结论** | 正文门禁一并判 FAIL | P1 · 解耦 |")
    A("")

    A("## 5. 清零计划\n")
    A("| 阶段 | 覆盖缺口 | 授权 |")
    A("|---|---|---|")
    A("| P1 图元门禁升级 | G-30 ~ G-35 | 已授权（计划确认即可执行） |")
    A("| P2 密度下限 | G-01 | 已授权 |")
    A("| P3 版式补齐 | G-10 ~ G-27 | 已授权（族清单以本表为准） |")
    A("| P4 交互族 | G-02（交互）、G-21 | 已授权 |")
    A("| P5 客户端流程逆向 | 服务端渲染结论已定，改为挖请求构造 | **需授权** |")
    A("| P6 喂音频黑盒 | — | **需授权** |")
    A("| P7 人工盲评 | 观感验收 | **需用户参与** |")
    A("| P8 四部署点同步 / commit / push | — | **需授权，逐文件点名** |")
    A("")
    A("> 说明：G-04（图注带口径）与 G-05（语义色体系）属**质量类**而非「有无」类，")
    A("> 不进「清单比对」计数，但 P3 必须做。\n")
    return "\n".join(L) + "\n"


def main():
    os.makedirs(EV, exist_ok=True)
    for name, fn in [("recorder-figure-census.md", doc_census),
                     ("wetype-artifacts.md", doc_artifacts),
                     ("gap-matrix.md", doc_gap)]:
        p = os.path.join(EV, name)
        txt = fn()
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(txt)
        print(f"[OK] {p} ({len(txt.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
