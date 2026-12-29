#!/usr/bin/env python3
"""markdown_to_html.py — 把合并后的 Markdown 渲染为可独立打开的单文件 HTML。

Usage:
    python markdown_to_html.py <input.md> <output.html>

特点：
- 内嵌 CSS，无外部依赖；
- 图片相对路径以 img/xxx 形式写入；
- 标题层级映射为 h1/h2/h3/h4；
- 自动生成简易目录（来自 H1/H2）；
- 目录锚点跳转平滑（scroll-behavior: smooth）且标题留白
  （scroll-margin-top），避免标题被吸顶栏遮住（v4.27 新增）；
- 原始 HTML/SVG 块透传（v4.28 新增）：allowlist 标签独占成块时原样输出，
  解决「Markdown 里的 <svg> 被 escape 成可见文本」的缺陷（Path G 的 SVG 路线此前根本渲染不出来）；
- recap 模式（v4.30 新增）：`--recap` 打开「智能转写 recap」骨架
  （kicker / hero / lede / chips / PART / module + 4 种正文语义块），
  默认关闭 ⇒ 长文 `_final.html` 的现有行为完全不变。
- 窄屏图元可读性（v5.14 新增）：recap 页窄屏（≤768px）图元横向滚动 + SVG 宽度下限 900px；
"""
from __future__ import annotations

import re
import sys
from html import escape
from pathlib import Path


# v5.1 P9 · W1：主题预设名（token 层取值的差异只落在这几套预设里）
THEME_NAMES = ("default", "industrial", "aviation", "warm")


CSS = """
body { font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif; max-width: 920px; margin: 2rem auto; padding: 0 1rem; line-height: 1.7; color: #222; }
h1 { color: #003070; border-bottom: 2px solid #003070; padding-bottom: .3em; }
h2 { color: #003070; margin-top: 2em; }
h3 { color: #1a4480; }
h4 { color: #2a5490; }
code { background: #f4f4f4; padding: .1em .3em; border-radius: 3px; }
pre { background: #f4f4f4; padding: 1em; border-radius: 4px; overflow-x: auto; }
blockquote { border-left: 4px solid #003070; padding-left: 1em; color: #555; margin-left: 0; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; }
th, td { border: 1px solid #ccc; padding: .5em; }
th { background: #f0f4f8; }
img { max-width: 100%; height: auto; }
.toc { background: #f7f9fc; border: 1px solid #d0d8e0; padding: 1em 1.5em; margin-bottom: 2em; }
.toc ul { list-style: none; padding-left: 1em; }
html { scroll-behavior: smooth; }
h1, h2, h3, h4 { scroll-margin-top: 1rem; }

/* --- 图元（v4.28 P1 · references/figure-grammar.md）---
   颜色一律走 P9 L0 主题 token 层（--ldp-*）⇒ 换主题只改 token，不改版式。 */
.figbox { margin: 1.6em 0; padding: 1em 1.1em; border: 1px solid var(--ldp-line); border-radius: 10px; background: var(--ldp-surface-2); }
/* v5.2 K2：图号徽标（CSS 生成，不写进正文逐字口径）+ 正文图号引用链接 */
.figbox[data-figure-number] { position: relative; }
.figbox[data-figure-number]::before { content: "图" attr(data-figure-number); position: absolute; top: .55em; right: .7em; padding: .04em .55em; border: 1px solid var(--ldp-line-accent); border-radius: 999px; background: var(--ldp-accent-soft); color: var(--ldp-accent-strong); font-size: .74rem; font-weight: 700; line-height: 1.6; }
a.fig-ref { color: var(--ldp-accent-strong); font-weight: 600; text-decoration: none; border-bottom: 1px dashed var(--ldp-accent); }
a.fig-ref:hover { border-bottom-style: solid; }
.figbox .figsvg { width: 100%; height: auto; display: block; }
.fig-note { margin-top: .7em; font-size: .86em; color: var(--ldp-muted); border-top: 1px dashed var(--ldp-line); padding-top: .5em; }
/* fig-insight / fig-note 是**分析性散文**（口径句 / 结论句），不是逐字标签载体 */
.fig-insight { margin-top: .8em; padding: .55em .85em; border-left: 4px solid var(--ldp-steel); background: var(--ldp-steel-soft); border-radius: 0 8px 8px 0; color: var(--ldp-text-mid); font-size: .92em; line-height: 1.7; }
.fig-two { display: flex; flex-wrap: wrap; gap: 1em; }
.fig-two > div { flex: 1 1 240px; border: 1px solid var(--ldp-line); border-radius: 8px; padding: .8em .9em; background: var(--ldp-surface); }
.fig-two h4 { margin: 0 0 .5em; font-size: 1rem; color: var(--ldp-accent-strong); }
.fig-two .it { font-size: .92em; color: var(--ldp-text-soft); padding: .22em 0; border-bottom: 1px dotted var(--ldp-line-soft); }
.fig-two .it:last-child { border-bottom: 0; }
.fig-ledger { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .8em; }
.fig-plaque { border: 1px solid var(--ldp-line-plaque); border-radius: 10px; padding: .9em .6em; background: linear-gradient(180deg, var(--ldp-tint-b), var(--ldp-surface)); text-align: center; }
.fig-plaque .v { font-size: 1.55rem; font-weight: 700; color: var(--ldp-accent-strong); line-height: 1.25; }
.fig-plaque .l { font-size: .82rem; color: var(--ldp-muted); margin-top: .15em; }
.fig-plaque .n { font-size: .76rem; color: var(--ldp-faint); margin-top: .2em; }
.fig-layers { display: flex; flex-direction: column; gap: .5em; }
.fig-layer { border: 1px solid var(--ldp-line); border-left: 5px solid var(--ldp-accent); border-radius: 8px; padding: .65em .9em; background: var(--ldp-surface); }
.fig-layer .nm { font-weight: 700; color: var(--ldp-accent-strong); }
.fig-layer .it { font-size: .9em; color: var(--ldp-text-soft); margin-top: .15em; }
/* --- v4.33 新增图族（对标 AI 录音笔 recap 版式：卡片化 / 语义色 / 高密度）--- */
.fig-pace { display: flex; height: 58px; border-radius: 10px; overflow: hidden; border: 1px solid var(--ldp-line); }
.fig-pace-seg { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; line-height: 1.25; background: var(--ldp-accent-soft); color: var(--ldp-accent-strong); }
.fig-pace-seg + .fig-pace-seg { border-left: 1px solid var(--ldp-surface); }
.fig-pace-seg .sv { font-size: 1.12rem; font-weight: 700; }
.fig-pace-seg .sl { font-size: .78rem; opacity: .82; }
.fig-pace-seg.hot { background: var(--ldp-accent); color: var(--ldp-on-accent); }
.fig-pace-seg.warm { background: var(--ldp-steel); color: var(--ldp-on-accent); }
.fig-pace-why { margin: .7em 0 0; padding-left: 1.1em; }
.fig-pace-why li { font-size: .9em; color: var(--ldp-text-soft); line-height: 1.7; }
.fig-para { display: flex; align-items: stretch; gap: .6em; flex-wrap: wrap; }
.fig-para-card { flex: 1 1 140px; border: 1px solid var(--ldp-line); border-radius: 10px; padding: .8em .6em; text-align: center; background: var(--ldp-surface); }
.fig-para-card .pa { font-size: .78rem; color: var(--ldp-faint); font-weight: 700; }
.fig-para-card .pb { font-size: 1.32rem; font-weight: 700; color: var(--ldp-accent-strong); margin-top: .15em; }
.fig-para-card .pn { font-size: .76rem; color: var(--ldp-faint); margin-top: .2em; }
.fig-para-card.good { border-color: var(--ldp-steel); background: var(--ldp-steel-soft); }
.fig-para-card.good .pb { color: var(--ldp-steel); }
.fig-para-card.bad { border-color: var(--ldp-steel); background: var(--ldp-tint-w2); }
.fig-para-vs { align-self: center; font-size: .72rem; font-weight: 700; color: var(--ldp-faint); letter-spacing: .18em; }
.fig-ms { display: flex; align-items: stretch; gap: .7em; flex-wrap: wrap; }
.fig-ms-col { flex: 1 1 200px; border: 1px solid var(--ldp-line); border-radius: 10px; padding: .8em .9em; background: var(--ldp-surface); }
.fig-ms-col.new { border-color: var(--ldp-accent); background: var(--ldp-tint-b); }
.fig-ms-tag { font-size: .72rem; font-weight: 700; letter-spacing: .08em; color: var(--ldp-faint); margin-bottom: .45em; }
.fig-ms-col.new .fig-ms-tag { color: var(--ldp-accent); }
.fig-ms-col ul { list-style: none; margin: 0; padding: 0; }
.fig-ms-col li { font-size: .9em; color: var(--ldp-text-soft); padding: .25em 0; border-top: 1px dashed var(--ldp-line-soft); line-height: 1.6; }
.fig-ms-col li:first-child { border-top: 0; }
.fig-ms-verdict { margin-top: .55em; font-size: .84rem; font-weight: 700; }
.fig-ms-verdict.good { color: var(--ldp-accent); }
.fig-ms-verdict.bad { color: var(--ldp-steel); }
.fig-ms-arrow { align-self: center; font-size: 1.3rem; font-weight: 700; color: var(--ldp-accent); }
.fig-cbars { display: flex; align-items: flex-end; justify-content: center; gap: 1.4em; padding: .4em 0 .2em; }
.fig-cbar { width: 74px; border-radius: 6px 6px 3px 3px; background: var(--ldp-accent); }
.fig-cbar.low { height: 34px; background: var(--ldp-surface); border: 1px solid var(--ldp-line-plaque); }
.fig-cbar.mid { height: 74px; background: var(--ldp-steel); }
.fig-cbar.high { height: 116px; background: var(--ldp-accent); }
.fig-cbar-lbl { text-align: center; font-size: .8rem; color: var(--ldp-text-soft); margin-top: .35em; }
.fig-cbar-val { text-align: center; font-size: .82rem; font-weight: 700; color: var(--ldp-accent-strong); margin-top: .15em; }
.fig-steps { list-style: none; margin: .2em 0 0; padding: 0; counter-reset: fs; }
.fig-steps li { counter-increment: fs; position: relative; padding: 0 0 .7em 2.1em; font-size: .95em; color: var(--ldp-text-mid); line-height: 1.65; }
.fig-steps li::before { content: counter(fs); position: absolute; left: 0; top: .1em; width: 1.55em; height: 1.55em; border-radius: 50%; background: var(--ldp-accent); color: var(--ldp-on-accent); font-size: .78em; font-weight: 700; display: flex; align-items: center; justify-content: center; }
.fig-steps .st { font-weight: 700; color: var(--ldp-accent-strong); }
.fig-steps .sd { font-size: .9em; color: var(--ldp-text-soft); }
.fig-rev { display: flex; flex-direction: column; gap: .55em; }
.fig-rev-row { border: 1px solid var(--ldp-line); border-radius: 10px; padding: .65em .85em; background: var(--ldp-surface); }
.fig-rev-lit { font-size: .95em; font-weight: 700; color: var(--ldp-text-mid); line-height: 1.6; }
.fig-rev-arrow { font-size: .72rem; font-weight: 700; color: var(--ldp-accent); letter-spacing: .08em; margin: .35em 0 .2em; }
.fig-rev-true { font-size: .9em; color: var(--ldp-text-soft); line-height: 1.65; }
.fig-ctx { display: flex; flex-wrap: wrap; gap: .6em; }
.fig-ctx-chip { flex: 1 1 180px; border: 1px solid var(--ldp-line); border-radius: 9px; padding: .55em .7em; font-size: .88em; color: var(--ldp-text-mid); line-height: 1.6; background: var(--ldp-surface); }
.fig-ctx-chip .cl { display: block; font-size: .74rem; color: var(--ldp-faint); margin-bottom: .12em; font-weight: 700; }
.fig-ctx-chip.hi { border-color: var(--ldp-accent); background: var(--ldp-tint-b); }
.fig-br { display: flex; flex-wrap: wrap; gap: .7em; }
.fig-br-card { flex: 1 1 190px; border: 1px solid var(--ldp-line); border-radius: 10px; padding: .75em .85em; background: var(--ldp-surface); }
.fig-br-h { font-weight: 700; font-size: .98em; color: var(--ldp-accent-strong); }
.fig-br-d { font-size: .87em; color: var(--ldp-text-soft); margin-top: .3em; line-height: 1.6; }
.fig-br-tag { display: inline-block; margin-top: .5em; font-size: .74rem; font-weight: 700; padding: .12em .6em; border-radius: 999px; background: var(--ldp-tint-n); color: var(--ldp-muted); }
.fig-br-tag.ok { background: var(--ldp-tint-b); color: var(--ldp-accent); }
.fig-br-tag.no { background: var(--ldp-tint-w); color: var(--ldp-steel); }
.fig-narrative { border-left: 4px solid var(--ldp-steel); padding: .6em 1em; background: var(--ldp-steel-soft); border-radius: 0 8px 8px 0; }
.fig-narrative .qt { font-size: 1.02em; color: var(--ldp-text-mid); }
.fig-narrative .at { font-size: .85em; color: var(--ldp-faint); margin-top: .3em; }
.fig-narrative .pt { font-size: .9em; color: var(--ldp-text-soft); margin-top: .45em; border-top: 1px dashed var(--ldp-steel-line); padding-top: .4em; }
/* --- 交互族（v4.29 P4-2 · references/figure-grammar.md §11）
   纯 CSS 零脚本：折叠 = <details>；切换 = checkbox + label + :checked ~ 兄弟选择器；
   提示 = :hover / :focus-within 气泡。
   契约：不得出现 script 标签 / 内联事件 / javascript URL；
   基础 CSS 不使用 has() 组合选择器，类名不复用 recap 的折叠类名
   （长文路径 CSS 契约，见 tests/test_recap_pipeline.py）。 */
.fig-inter { margin: .4em 0; }
.fig-inter-fold { margin: .5em 0; border: 1px solid #dbe4ef; border-radius: 9px; background: #fff; padding: .1em .9em .6em; }
.fig-inter-fold > summary { cursor: pointer; list-style: none; font-weight: 700; color: #003070; }
.fig-inter-fold > summary::-webkit-details-marker { display: none; }
.fig-inter-fold > summary::before { content: "\25B8"; display: inline-block; width: 1em; color: #1a4480; }
.fig-inter-fold[open] > summary::before { content: "\25BE"; }
.fig-inter-body { margin-top: .45em; }
.fig-inter-item { border-top: 1px dashed #e6edf5; padding: .35em 0; }
.fig-inter-item:first-child { border-top: 0; }
.fig-inter-t { font-weight: 700; color: #003070; font-size: .95em; }
.fig-inter-x { font-size: .9em; color: #43556a; line-height: 1.6; }
.fig-inter-toggle { display: flex; flex-wrap: wrap; align-items: center; gap: .6em; }
.fig-inter-switch { position: absolute; width: 1px; height: 1px; opacity: 0; }
.fig-inter-switch-label { cursor: pointer; font-size: .88rem; color: #1a4480; background: #eef4fb; border: 1px solid #d5e3f2; border-radius: 999px; padding: .2em .8em; }
.fig-inter-switch:focus-visible + .fig-inter-switch-label { outline: 2px solid #1a4480; outline-offset: 2px; }
.fig-inter-toggle .tg-off, .fig-inter-toggle .tg-on { font-size: .9em; color: #43556a; line-height: 1.6; }
.fig-inter-toggle .tg-on { display: none; }
.fig-inter-switch:checked ~ .tg-on { display: block; }
.fig-inter-switch:checked ~ .tg-off { display: none; }
.fig-inter-hint { display: flex; flex-wrap: wrap; gap: .5em; }
.fig-inter-tip { position: relative; display: inline-block; cursor: help; border-bottom: 1px dotted #b8860b; color: #1a4480; font-size: .9em; }
.fig-inter-tip-body { position: absolute; left: 0; bottom: 1.5em; z-index: 5; min-width: 12em; max-width: 22em; padding: .5em .7em; border: 1px solid #dbe4ef; border-radius: 8px; background: #fff; color: #2c3e50; font-size: .86em; line-height: 1.55; opacity: 0; visibility: hidden; transition: opacity .15s ease; }
.fig-inter-tip:hover .fig-inter-tip-body, .fig-inter-tip:focus-within .fig-inter-tip-body { opacity: 1; visibility: visible; }
/* G-48：交互族逐图定制（标签页 / 翻面卡 / 自查清单）——纯 CSS、零脚本、token 色 */
.fig-inter-tabs { display: block; }
.fig-inter-tabs .fig-tab-r { position: absolute; width: 1px; height: 1px; opacity: 0; }
.fig-inter-tabs .fig-tab-l { display: inline-block; cursor: pointer; margin: 0 .3em .4em 0; padding: .22em .85em; border: 1px solid var(--ldp-line-strong); border-bottom: 0; border-radius: 8px 8px 0 0; background: var(--ldp-tint-b); color: var(--ldp-text-mid); font-size: .88em; }
.fig-inter-tabs .fig-tab-r:checked + .fig-tab-l { background: var(--ldp-accent); border-color: var(--ldp-accent); color: var(--ldp-on-accent); font-weight: 700; }
.fig-inter-tabs .fig-tab-r:focus-visible + .fig-tab-l { outline: 2px solid var(--ldp-accent); outline-offset: 2px; }
.fig-inter-tabs .fig-tab-panel { display: none; padding: .55em .8em; border: 1px solid var(--ldp-line-strong); border-radius: 0 8px 8px 8px; background: var(--ldp-tint-a); color: var(--ldp-text-soft); font-size: .92em; line-height: 1.6; }
.fig-inter-tabs .fig-tab-r:checked + .fig-tab-l + .fig-tab-panel { display: block; }
.fig-inter-flip .fig-flip-toggle { position: absolute; width: 1px; height: 1px; opacity: 0; }
.fig-inter-flip .fig-flip-card { display: block; cursor: pointer; padding: .55em .85em; border: 1px solid var(--ldp-line-strong); border-radius: 10px; background: var(--ldp-tint-b); color: var(--ldp-text-mid); font-size: .92em; line-height: 1.65; }
.fig-inter-flip .fig-flip-toggle:focus-visible + .fig-flip-card { outline: 2px solid var(--ldp-accent); outline-offset: 2px; }
.fig-inter-flip .fig-flip-tag { display: inline-block; margin-right: .45em; padding: 0 .55em; border: 1px solid var(--ldp-steel-line); border-radius: 999px; background: var(--ldp-steel-soft); color: var(--ldp-steel); font-size: .72rem; font-weight: 700; }
.fig-inter-flip .fig-flip-back { display: none; }
.fig-inter-flip .fig-flip-toggle:checked + .fig-flip-card { background: var(--ldp-tint-a); border-color: var(--ldp-accent); }
.fig-inter-flip .fig-flip-toggle:checked + .fig-flip-card .fig-flip-front { display: none; }
.fig-inter-flip .fig-flip-toggle:checked + .fig-flip-card .fig-flip-back { display: inline; }
.fig-inter-flip .fig-flip-hint { margin-top: .3em; font-size: .78em; color: var(--ldp-muted); }
.fig-inter-check { display: flex; flex-direction: column; gap: .35em; }
.fig-inter-check .fig-check-row { display: flex; align-items: baseline; gap: .5em; cursor: pointer; padding: .28em .1em; border-bottom: 1px dashed var(--ldp-line-soft); }
.fig-inter-check .fig-check-row:last-child { border-bottom: 0; }
.fig-inter-check .fig-check-box { accent-color: var(--ldp-accent); flex: none; }
.fig-inter-check .fig-check-l { font-size: .93em; color: var(--ldp-text-mid); }
.fig-inter-check .fig-check-d { font-size: .82em; color: var(--ldp-muted); }
.fig-inter-check .fig-check-box:checked + .fig-check-l { color: var(--ldp-muted); text-decoration: line-through; }
/* 打印：折叠内容强制展开、两态都显示、提示静态化（不依赖悬停） */
@media print {
  .fig-inter-fold > .fig-inter-body { display: block !important; content-visibility: visible; }
  .fig-inter-switch { display: none !important; }
  .fig-inter-toggle .tg-off, .fig-inter-toggle .tg-on { display: block !important; }
  .fig-inter-tip-body { position: static; opacity: 1 !important; visibility: visible !important; margin-top: .3em; border-style: dashed; }
  .fig-inter-tab-r { display: none !important; }
  .fig-inter-tabs .fig-tab-panel { display: block !important; margin-bottom: .35em; }
  .fig-inter-flip .fig-flip-toggle { display: none !important; }
  .fig-inter-flip .fig-flip-front, .fig-inter-flip .fig-flip-back { display: block !important; }
  .fig-inter-flip .fig-flip-back { margin-top: .35em; }
}
/* 窄屏：提示气泡改静态展开，切换控件换行 */
@media (max-width: 560px) {
  .fig-inter-hint { flex-direction: column; align-items: flex-start; }
  .fig-inter-tip-body { position: static; opacity: 1; visibility: visible; margin-top: .25em; }
  .fig-inter-toggle { flex-direction: column; align-items: flex-start; gap: .4em; }
  .fig-inter-tabs .fig-tab-l { font-size: .82em; padding: .2em .6em; }
  .fig-inter-check .fig-check-row { flex-wrap: wrap; }
}
/* 窄屏（≤768px）图元可读性（v5.13）：概览图是固定 viewBox 的等比缩放 SVG，
   视口越窄图内文字被压得越小（375px 视口实测最小有效字号 ≈5px，不可读）。
   改为「容器横向滚动 + SVG 下限 900px」：下限取最宽图元的固有宽度（概览 900×527 /
   关系机制 900×190）⇒ 任何图元 SVG 都不再被缩小，最小有效字号 ≥12px；页面本身仍不横向溢出。
   口径：① 只作用于长文页（body:not(.recap)），recap 页机制不动；
        ② 只用 screen 媒体查询 ⇒ 打印不受影响；③ 不引入任何 JS。 */
@media screen and (max-width: 768px) {
  body:not(.recap) .fig-v-custom { overflow-x: auto; }
  body:not(.recap) .figbox[data-visual-role="overview"] { overflow-x: auto; }
  body:not(.recap) .figbox .figsvg { min-width: 900px; }
  body:not(.recap) .figbox[data-visual-role="overview"] .figsvg { min-width: 900px; }
}
/* --- 语义色角色体系（v4.34 P3 · G-05）----------------------------------------
   5 个角色（主强调 / 次强调 / 正面 / 负面 / 中性弱化），每个角色一深一浅两档。
   语义：同一篇里多个图元之间必须能分出「焦点 / 另一条线 / 好坏 / 辅助」，
   否则所有图元长得一样（= G-05 未解）。新族每族至少用 2 个角色。 */
:root {
  --fig-accent: #1a4480;        /* 主强调：当前焦点 / 主结论 */
  --fig-accent-soft: #eef4fb;   /* 主强调浅底 */
  --fig-accent-2: #b8860b;      /* 次强调：另一条线 / 另一类信息 */
  --fig-accent-2-soft: #fffdf5; /* 次强调浅底 */
  --fig-ok: #2e7d4f;            /* 正面语义：通过 / 推荐 / 收益 */
  --fig-ok-soft: #e8f4ec;       /* 正面浅底 */
  --fig-bad: #c23a2b;           /* 负面语义：否决 / 风险 / 代价 */
  --fig-bad-soft: #fbe9e5;      /* 负面浅底 */
  --fig-muted: #5a6b7f;         /* 中性 / 弱化：辅助信息 */
}
/* --- 设计 token 层（v5.1 P9 · W1 生成侧）----------------------------------------
   图元的一切颜色都从这层 token 取（页面里不允许裸色值）。
   default 取值 = 改动前的硬编码值 ⇒ 不传主题时与旧版视觉等价。 */
:root {
  --ldp-accent: #1a4480;        /* 主强调 */
  --ldp-accent-strong: #003070; /* 主强调深档 */
  --ldp-accent-soft: #eef4fb;   /* 主强调浅底 */
  --ldp-steel: #b8860b;         /* 次强调 */
  --ldp-steel-soft: #fffdf5;    /* 次强调浅底 */
  --ldp-steel-line: #e6dcc0;    /* 次强调描边 */
  --ldp-ok: #2e7d4f;            /* 正面语义 */
  --ldp-bad: #c23a2b;           /* 负面语义 */
  --ldp-tint-a: #eef4fb;        /* 浅底 A */
  --ldp-tint-b: #f4f8fd;        /* 浅底 B */
  --ldp-tint-g: #e8f4ec;        /* 正面浅底 */
  --ldp-tint-r: #fbe9e5;        /* 负面浅底 */
  --ldp-tint-n: #f0f4f9;        /* 中性浅底 */
  --ldp-tint-w: #fff6e6;        /* 暖浅底 */
  --ldp-tint-w2: #fff8f0;       /* 暖浅底 2 */
  --ldp-line: #dbe4ef;          /* 主描边 */
  --ldp-line-soft: #e6edf5;     /* 弱描边 */
  --ldp-line-strong: #9fb6d0;   /* 强描边 */
  --ldp-line-plaque: #c9d8ea;   /* 铭牌描边 */
  --ldp-line-accent: #d5e3f2;   /* 强调描边 */
  --ldp-axis: #c3d0e0;          /* 坐标轴 */
  --ldp-node-line: #7f9dc4;     /* 节点描边 */
  --ldp-surface: #ffffff;       /* 卡片底 */
  --ldp-surface-2: #fbfdff;     /* 图元底 */
  --ldp-grid: rgba(29,39,51,.045);
  --ldp-text: #222222;
  --ldp-text-mid: #2c3e50;
  --ldp-text-soft: #43556a;
  --ldp-muted: #5a6b7f;
  --ldp-muted-soft: #6b7c90;
  --ldp-faint: #7b8a9b;
  --ldp-ink: #333333;
  --ldp-on-accent: #ffffff;
  --ldp-shadow: 0 1px 0 rgba(16,24,34,.03), 0 10px 26px rgba(16,24,34,.07);
}
/* 主题预设：只改 token 取值，不改版式。
   body 级 = 整篇主题；figure 级 = 逐图主题（写在 body 块之后，优先级更高）。 */
:is(body.ldp-theme-industrial, figure.ldp-theme-industrial) {
  --ldp-accent: #2f4b63; --ldp-accent-strong: #16303f; --ldp-accent-soft: #e8eef2;
  --ldp-steel: #a8620a; --ldp-steel-soft: #fdf6ec; --ldp-steel-line: #e6d6bd;
  --ldp-tint-a: #e8eef2; --ldp-tint-b: #f1f5f8; --ldp-tint-n: #eef1f4; --ldp-tint-w: #fdf3e4;
  --ldp-line: #cfd9e0; --ldp-line-soft: #e2e9ee; --ldp-line-strong: #93a7b5;
  --ldp-line-plaque: #c3d2da; --ldp-line-accent: #cfdde4;
  --ldp-axis: #b9c6ce; --ldp-node-line: #8aa1b0;
  --ldp-surface: #ffffff; --ldp-surface-2: #f7fafb;
  --ldp-text-mid: #26333d; --ldp-text-soft: #3b4a55; --ldp-muted: #55646f;
  --ldp-muted-soft: #6a7883; --ldp-faint: #78868f; --ldp-ink: #2b363d;
  --fig-accent: var(--ldp-accent); --fig-accent-soft: var(--ldp-accent-soft);
  --fig-accent-2: var(--ldp-steel); --fig-accent-2-soft: var(--ldp-steel-soft);
  --fig-muted: var(--ldp-muted);
}
:is(body.ldp-theme-aviation, figure.ldp-theme-aviation) {
  --ldp-accent: #14507a; --ldp-accent-strong: #0b3550; --ldp-accent-soft: #e6f0f7;
  --ldp-steel: #0f8f8f; --ldp-steel-soft: #e9f7f7; --ldp-steel-line: #c3e2e2;
  --ldp-tint-a: #e6f0f7; --ldp-tint-b: #f0f6fa; --ldp-tint-n: #eef3f7; --ldp-tint-w: #eef8f8;
  --ldp-line: #d3e0ea; --ldp-line-soft: #e6eef3; --ldp-line-strong: #8fb0c6;
  --ldp-line-plaque: #c7d9e6; --ldp-line-accent: #d8e6ef;
  --ldp-axis: #bccfdc; --ldp-node-line: #86a8c0;
  --ldp-surface: #ffffff; --ldp-surface-2: #f6fafc;
  --ldp-text-mid: #1f3d4e; --ldp-text-soft: #375567; --ldp-muted: #4f6272;
  --ldp-muted-soft: #64798a; --ldp-faint: #74889a; --ldp-ink: #24404f;
  --fig-accent: var(--ldp-accent); --fig-accent-soft: var(--ldp-accent-soft);
  --fig-accent-2: var(--ldp-steel); --fig-accent-2-soft: var(--ldp-steel-soft);
  --fig-muted: var(--ldp-muted);
}
:is(body.ldp-theme-warm, figure.ldp-theme-warm) {
  --ldp-accent: #9c3d2e; --ldp-accent-strong: #73291d; --ldp-accent-soft: #fbeae5;
  --ldp-steel: #8a6a1f; --ldp-steel-soft: #fbf3e0; --ldp-steel-line: #e8dcc0;
  --ldp-tint-a: #fbeae5; --ldp-tint-b: #fdf5f0; --ldp-tint-n: #f6efea; --ldp-tint-w: #fbf3e0;
  --ldp-line: #e8ddd4; --ldp-line-soft: #f0e8e1; --ldp-line-strong: #c9ab9b;
  --ldp-line-plaque: #e0cfc4; --ldp-line-accent: #f0ded5;
  --ldp-axis: #d3c1b5; --ldp-node-line: #c09284;
  --ldp-surface: #fffefd; --ldp-surface-2: #fdf9f6;
  --ldp-text-mid: #46352e; --ldp-text-soft: #5c4a42; --ldp-muted: #6b5a52;
  --ldp-muted-soft: #7d6b62; --ldp-faint: #8e7b72; --ldp-ink: #3d302b;
  --fig-accent: var(--ldp-accent); --fig-accent-soft: var(--ldp-accent-soft);
  --fig-accent-2: var(--ldp-steel); --fig-accent-2-soft: var(--ldp-steel-soft);
  --fig-muted: var(--ldp-muted);
}
/* --- 暗色 token 层（v5.11 · P2 页面级暗色）--------------------------------------
   作用域 = 长文页（body:not(.recap)）；recap 页有自己的 #rc-theme 手动开关，不受此块影响。
   位置 = 主题预设之后 ⇒ 同特异性下暗色取值胜出（预设的亮色取值不覆盖暗色）。
   依据：图元颜色全部走 var(--ldp-*) / var(--fig-*) ⇒ 暗色自动覆盖，渲染器零改动；
        页面骨架与 .fig-inter-* 交互族原为硬编码色，此处逐条给出暗色取值。 */
body:not(.recap) { color-scheme: light dark; }
@media (prefers-color-scheme: dark) {
  body:not(.recap),
  body:not(.recap) figure[class*="ldp-theme-"] {
    /* ---- 设计 token 层（暗色）----
       第二条选择器同时接管「figure 级主题预设」：预设规则与 body 级同特异性
       （0,1,1），figure 级预设若不被压过，暗色页里会留下浅底图元。 */
    --ldp-accent: #7aa7e3;        /* 主强调 */
    --ldp-accent-strong: #a8c8f5; /* 主强调亮档 */
    --ldp-accent-soft: #1b2a3d;   /* 主强调浅底 */
    --ldp-steel: #d9ab52;         /* 次强调 */
    --ldp-steel-soft: #2a2517;    /* 次强调浅底 */
    --ldp-steel-line: #4a4128;    /* 次强调描边 */
    --ldp-ok: #5fb98a;            /* 正面语义 */
    --ldp-bad: #e0776a;           /* 负面语义 */
    --ldp-tint-a: #1b2a3d;        /* 浅底 A */
    --ldp-tint-b: #1a212b;        /* 浅底 B */
    --ldp-tint-g: #1a2c22;        /* 正面浅底 */
    --ldp-tint-r: #2c1d1a;        /* 负面浅底 */
    --ldp-tint-n: #1c222c;        /* 中性浅底 */
    --ldp-tint-w: #2a2418;        /* 暖浅底 */
    --ldp-tint-w2: #26211a;       /* 暖浅底 2 */
    --ldp-line: #2a3340;          /* 主描边 */
    --ldp-line-soft: #232b36;     /* 弱描边 */
    --ldp-line-strong: #3d4a5c;   /* 强描边 */
    --ldp-line-plaque: #313b49;   /* 铭牌描边 */
    --ldp-line-accent: #2f4560;   /* 强调描边 */
    --ldp-axis: #39434f;          /* 坐标轴 */
    --ldp-node-line: #4a5b70;     /* 节点描边 */
    --ldp-surface: #1c222c;       /* 卡片底 */
    --ldp-surface-2: #171c24;     /* 图元底 */
    --ldp-grid: rgba(255,255,255,.05);
    --ldp-text: #e3e9f0;
    --ldp-text-mid: #cfd8e3;
    --ldp-text-soft: #b3c0cf;
    --ldp-muted: #93a3b5;
    --ldp-muted-soft: #8595a8;
    --ldp-faint: #78889a;
    --ldp-ink: #eef2f7;
    --ldp-on-accent: #0d1117;
    --ldp-shadow: 0 1px 0 rgba(0,0,0,.35), 0 10px 26px rgba(0,0,0,.45);
    /* ---- 语义色角色（暗色）---- */
    --fig-accent: #7aa7e3;
    --fig-accent-soft: #1b2a3d;
    --fig-accent-2: #d9ab52;
    --fig-accent-2-soft: #2a2517;
    --fig-ok: #5fb98a;
    --fig-ok-soft: #1a2c22;
    --fig-bad: #e0776a;
    --fig-bad-soft: #2c1d1a;
    --fig-muted: #93a3b5;
    /* ---- 页面骨架（原为硬编码色）---- */
    background: #14181f;
    color: #dfe6ee;
  }
  body:not(.recap) h1 { color: #a8c8f5; border-bottom-color: #3d4a5c; }
  body:not(.recap) h2 { color: #a8c8f5; }
  body:not(.recap) h3 { color: #7aa7e3; }
  body:not(.recap) h4 { color: #93b8e8; }
  body:not(.recap) code { background: #1c222c; color: #e3e9f0; }
  body:not(.recap) pre { background: #1c222c; color: #e3e9f0; }
  body:not(.recap) blockquote { border-left-color: #3d4a5c; color: #b3c0cf; }
  body:not(.recap) th, body:not(.recap) td { border-color: #2a3340; }
  body:not(.recap) th { background: #1c222c; }
  body:not(.recap) a { color: #7aa7e3; }
  body:not(.recap) hr { border-color: #2a3340; }
  body:not(.recap) .toc { background: #171c24; border-color: #2a3340; }
  body:not(.recap) .toc a { color: #93b8e8; }
  /* ---- 交互族 .fig-inter-*（原为硬编码色）---- */
  body:not(.recap) .fig-inter-fold { background: #171c24; border-color: #2a3340; }
  body:not(.recap) .fig-inter-fold > summary { color: #a8c8f5; }
  body:not(.recap) .fig-inter-fold > summary::before { color: #7aa7e3; }
  body:not(.recap) .fig-inter-item { border-top-color: #232b36; }
  body:not(.recap) .fig-inter-t { color: #a8c8f5; }
  body:not(.recap) .fig-inter-x { color: #b3c0cf; }
  body:not(.recap) .fig-inter-switch-label { color: #7aa7e3; background: #1b2a3d; border-color: #2f4560; }
  body:not(.recap) .fig-inter-switch:focus-visible + .fig-inter-switch-label { outline-color: #7aa7e3; }
  body:not(.recap) .fig-inter-toggle .tg-off, body:not(.recap) .fig-inter-toggle .tg-on { color: #b3c0cf; }
  body:not(.recap) .fig-inter-tip { border-bottom-color: #d9ab52; color: #7aa7e3; }
  body:not(.recap) .fig-inter-tip-body { background: #1c222c; border-color: #2a3340; color: #dfe6ee; }
  /* ---- SVG 族里写死的填色（亮色是 #ffffff，暗色改走 token）---- */
  body:not(.recap) .fig-conf-sink-label { fill: var(--ldp-on-accent); }
  body:not(.recap) .fig-hub-core-label { fill: var(--ldp-on-accent); }
  body:not(.recap) .fig-path-item.node .fig-path-node { fill: var(--ldp-surface); }
}
/* --- 形态变体（shape → 版式差异）------------------------------------------------
   专属变体自带结构（类名见下）；通用变体层保证「任意族给了 shape 就有差异」。 */
.fig-v-twocol .fig-two > div { background: var(--ldp-tint-b); }
.fig-v-twocol .fig-cmp-col ol { margin: 0; padding-left: 1.3em; }
.fig-v-twocol .fig-cmp-col li { font-size: .92em; color: var(--ldp-text-soft); padding: .22em 0; }
.fig-v-group .fig-cmp-groups { display: flex; flex-direction: column; gap: .35em; }
.fig-v-group .fig-cmp-head { display: grid; grid-template-columns: 1fr 1fr; gap: .6em; font-size: .8rem; font-weight: 700; color: var(--ldp-accent-strong); }
.fig-v-group .fig-cmp-row { display: grid; grid-template-columns: 1fr 1fr; gap: .6em; border-top: 1px solid var(--ldp-line-soft); padding: .28em 0; font-size: .92em; color: var(--ldp-text-soft); }
.fig-v-bar .fig-hbars { display: flex; flex-direction: column; gap: .5em; }
.fig-v-bar .fig-hbar { display: grid; grid-template-columns: 7em 1fr 5em; align-items: center; gap: .6em; }
.fig-v-bar .fig-hbar-lbl { font-size: .84em; color: var(--ldp-text-soft); }
.fig-v-bar .fig-hbar-track { display: block; height: 16px; border-radius: 4px; background: var(--ldp-tint-n); overflow: hidden; }
.fig-v-bar .fig-hbar-fill { display: block; height: 100%; background: var(--ldp-accent); border-radius: 4px; }
.fig-v-bar .fig-hbar-val { font-size: .86em; font-weight: 700; color: var(--ldp-accent-strong); text-align: right; }
.fig-v-numbered .fig-steps-num { display: flex; flex-direction: column; gap: .4em; }
.fig-v-numbered .fig-steps-num-row { display: grid; grid-template-columns: 1.8em 1fr; align-items: baseline; gap: .55em; border-bottom: 1px solid var(--ldp-line-soft); padding-bottom: .3em; }
.fig-v-numbered .fig-steps-num-row .no { display: inline-block; text-align: center; border-radius: 999px; background: var(--ldp-accent); color: var(--ldp-on-accent); font-size: .78rem; font-weight: 700; line-height: 1.6em; }
.fig-v-numbered .fig-steps-num-row .tx { font-size: .95em; font-weight: 600; color: var(--ldp-accent-strong); }
.fig-v-numbered .fig-steps-num-row .dt { grid-column: 2; font-size: .84em; color: var(--ldp-muted); }
.fig-v-clause .fig-plaques, .fig-v-policy .fig-plaques { display: flex; flex-direction: column; gap: .45em; }
.fig-v-clause .fig-plaque-clause, .fig-v-policy .fig-plaque-clause { border-left: 3px solid var(--ldp-steel); background: var(--ldp-steel-soft); padding: .5em .8em; border-radius: 0 8px 8px 0; }
.fig-v-clause .fig-plaque-clause .lb, .fig-v-policy .fig-plaque-clause .lb { font-size: .9em; font-weight: 700; color: var(--ldp-text-mid); }
.fig-v-clause .fig-plaque-clause .vl, .fig-v-policy .fig-plaque-clause .vl { font-size: .95em; font-weight: 700; color: var(--ldp-steel); }
.fig-v-clause .fig-plaque-clause .nt, .fig-v-policy .fig-plaque-clause .nt { font-size: .82em; color: var(--ldp-muted); margin-top: .2em; }
.fig-v-numeric .fig-numbers { display: flex; flex-wrap: wrap; gap: 1.1em; }
.fig-v-numeric .fig-num { min-width: 7em; }
.fig-v-numeric .fig-num .v { font-size: 1.5rem; font-weight: 700; color: var(--ldp-accent-strong); line-height: 1.2; }
.fig-v-numeric .fig-num .l { font-size: .8rem; color: var(--ldp-muted); margin-top: .15em; }
/* 通用变体层：竖排 / 横向 / 分组 / 强调 / 并列 / 递进 / 镜像 / 自定义 */
.fig-v-vertical .fig-two, .fig-v-vertical .fig-para, .fig-v-vertical .fig-ms,
.fig-v-vertical .fig-cards, .fig-v-vertical .fig-hbars { flex-direction: column; }
.fig-v-vertical .fig-two > div, .fig-v-vertical .fig-ms-col { flex: 1 1 auto; width: 100%; }
.fig-v-horizontal .fig-two { flex-direction: row; }
.fig-v-parallel .fig-two > div { border-left: 3px solid var(--ldp-accent); padding-left: .7em; }
.fig-v-group .fig-two > div { border-top: 3px solid var(--ldp-steel); }
.fig-v-emphasis { border-left: 4px solid var(--ldp-accent-strong); padding-left: .7em; }
.fig-v-ladder .fig-two > div:nth-child(2) { margin-left: 1em; }
.fig-v-ladder .fig-two > div:nth-child(3) { margin-left: 2em; }
.fig-v-mirror .fig-two { flex-direction: row-reverse; }
.fig-v-custom { border-left: 3px dotted var(--ldp-line-strong); padding-left: .7em; }
/* --- v4.34 P3 新增 8 族（版式补齐 · gap-matrix G-11/12/13/14/15/17/18/19）--- */
/* 阶梯递进（G-11） */
.fig-stair { display: flex; align-items: flex-end; gap: .6em; }
.fig-stair-step { flex: 1 1 0; min-width: 0; }
.fig-stair-val { font-size: .86rem; font-weight: 700; color: var(--fig-accent-2); text-align: center; line-height: 1.4; }
.fig-stair-track { height: 132px; display: flex; align-items: flex-end; margin-top: .25em; }
.fig-stair-bar { background: var(--fig-accent); border-radius: 6px 6px 0 0; min-height: 8px; }
.fig-stair-label { font-size: .82rem; color: var(--fig-muted); text-align: center; margin-top: .35em; }
.fig-stair-note { font-size: .74rem; color: var(--fig-muted); text-align: center; opacity: .78; line-height: 1.5; }
/* 闭环流程（G-12） */
.fig-loop-node { fill: var(--fig-accent-soft); stroke: var(--fig-accent); stroke-width: 1.6; }
.fig-loop-label { fill: var(--fig-accent); font-weight: 600; }
.fig-loop-edge { stroke: var(--fig-accent); stroke-width: 2; fill: none; }
.fig-loop-back { stroke: var(--fig-accent-2); stroke-width: 2.4; stroke-dasharray: 6 4; fill: none; }
.fig-loop-elabel { fill: var(--fig-muted); font-size: 12px; }
.fig-loop-badge { fill: var(--fig-ok); font-size: 12px; font-weight: 700; }
/* 汇流机制（G-13） */
.fig-conf-src { fill: var(--fig-accent-2-soft); stroke: var(--fig-accent-2); stroke-width: 1.6; }
.fig-conf-label { fill: var(--fig-accent-2); font-weight: 600; }
.fig-conf-sink { fill: var(--fig-accent); stroke: var(--fig-accent); stroke-width: 1.8; }
.fig-conf-sink.ok { fill: var(--fig-ok); stroke: var(--fig-ok); }
.fig-conf-sink.bad { fill: var(--fig-bad); stroke: var(--fig-bad); }
.fig-conf-sink-label { fill: #ffffff; font-weight: 700; }
.fig-conf-edge { stroke: var(--fig-accent); stroke-width: 2; fill: none; }
.fig-conf-elabel { fill: var(--fig-muted); font-size: 12px; }
/* 辐射拓扑（G-14） */
.fig-hub-line { stroke: var(--fig-accent); stroke-width: 1.8; }
.fig-hub-spoke { fill: var(--fig-accent-2-soft); stroke: var(--fig-accent-2); stroke-width: 1.6; }
.fig-hub-spoke-label { fill: var(--fig-accent-2); font-weight: 600; }
.fig-hub-tag { fill: var(--fig-muted); font-size: 11px; }
.fig-hub-core { fill: var(--fig-accent); stroke: var(--fig-accent); stroke-width: 1.8; }
.fig-hub-core-label { fill: #ffffff; font-weight: 700; }
/* 卡片矩阵（G-15） */
.fig-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: .7em; }
.fig-card { border: 1px solid var(--fig-accent); border-radius: 10px; padding: .7em .8em; background: var(--fig-accent-soft); }
.fig-card-ico { display: inline-block; min-width: 1.6em; font-size: 1.15rem; color: var(--fig-accent-2); }
.fig-card-title { font-weight: 700; font-size: .95em; color: var(--fig-accent); margin-top: .2em; }
.fig-card-note { font-size: .84em; color: var(--fig-muted); margin-top: .25em; line-height: 1.6; }
.fig-card.ok { border-color: var(--fig-ok); background: var(--fig-ok-soft); }
.fig-card.ok .fig-card-title { color: var(--fig-ok); }
.fig-card.bad { border-color: var(--fig-bad); background: var(--fig-bad-soft); }
.fig-card.bad .fig-card-title { color: var(--fig-bad); }
/* 实比柱（G-17 · 高度 = 数值真实比例） */
.fig-rbars { display: flex; align-items: flex-end; justify-content: center; gap: 1.2em; padding: .4em 0 .2em; }
.fig-rbar { flex: 0 1 150px; text-align: center; }
.fig-rbar-val { font-size: .95rem; font-weight: 700; color: var(--fig-accent); }
.fig-rbar-unit { font-size: .72rem; font-weight: 400; color: var(--fig-muted); margin-left: .15em; }
.fig-rbar-track { height: 132px; display: flex; align-items: flex-end; margin: .3em 0 .2em; }
.fig-rbar-fill { width: 100%; background: var(--fig-accent); border-radius: 6px 6px 0 0; min-height: 6px; }
.fig-rbar.peak .fig-rbar-fill { background: var(--fig-accent-2); }
.fig-rbar-label { font-size: .8rem; color: var(--fig-muted); line-height: 1.5; }
/* 上下文块（G-18 · 宽块=重复上下文，窄块=新增输入） */
.fig-ctxblocks { display: flex; gap: .4em; align-items: stretch; }
.fig-ctxblock { flex: 0 1 auto; box-sizing: border-box; border: 1px solid var(--fig-accent-2); border-radius: 8px; padding: .5em .65em; background: var(--fig-accent-2-soft); }
.fig-ctxblock.new { border-color: var(--fig-accent); background: var(--fig-accent-soft); }
.fig-ctxblock-kind { display: block; font-size: .72rem; font-weight: 700; color: var(--fig-accent-2); }
.fig-ctxblock.new .fig-ctxblock-kind { color: var(--fig-accent); }
.fig-ctxblock-label { display: block; font-size: .86em; color: var(--fig-muted); margin-top: .15em; line-height: 1.55; }
/* 路径链（G-19） */
.fig-path-edge { stroke: var(--fig-accent); stroke-width: 2; fill: none; }
.fig-path-item .fig-path-node { fill: var(--fig-accent-soft); stroke: var(--fig-accent); stroke-width: 1.6; }
.fig-path-item .fig-path-label { fill: var(--fig-accent); font-weight: 600; }
.fig-path-item.case .fig-path-node { fill: var(--fig-accent-2-soft); stroke: var(--fig-accent-2); }
.fig-path-item.case .fig-path-label { fill: var(--fig-accent-2); }
.fig-path-item.node .fig-path-node { fill: #ffffff; stroke: var(--fig-muted); stroke-width: 1.4; }
.fig-path-item.node .fig-path-label { fill: var(--fig-muted); }
.fig-path-kind { fill: var(--fig-muted); font-size: 11px; }
"""


# ---------------------------------------------------------------------------
# recap 模式（v4.30 · references/recap-spec.md）
# ---------------------------------------------------------------------------

RECAP_CSS = """
body.recap { max-width: 780px; }
body.recap .hero { border-bottom: 1px solid #e6edf5; padding-bottom: 1.3em; margin-bottom: 1.8em; }
.kicker { display: inline-block; font-size: .78rem; letter-spacing: .06em; color: #1a4480; background: #eef4fb; border: 1px solid #d5e3f2; border-radius: 999px; padding: .2em .85em; margin-bottom: .75em; }
.hero-title { font-size: 1.85rem; line-height: 1.28; border-bottom: none; margin: 0 0 .45em; }
.lede { font-size: 1.05rem; color: #3c4c5e; line-height: 1.78; margin: .1em 0 .8em; }
.chips { display: flex; flex-wrap: wrap; gap: .45em; margin: .7em 0 0; }
.chip { font-size: .8rem; color: #1a4480; background: #f4f8fd; border: 1px solid #dbe4ef; border-radius: 6px; padding: .22em .7em; }
h2.part { display: flex; align-items: baseline; gap: .6em; border-bottom: 1px solid #e6edf5; padding-bottom: .35em; margin-top: 2.3em; }
.part-no { font-size: .8rem; font-weight: 700; letter-spacing: .05em; color: #fff; background: #1a4480; border-radius: 5px; padding: .16em .55em; white-space: nowrap; }
.part-sub { font-size: 1.22rem; color: #003070; }
h3.module { font-size: 1.05rem; color: #1a4480; margin-top: 1.8em; padding: 0 0 .28em; border-left: none; border-bottom: 1px solid #e6edf5; }
blockquote.q { border-left: 2px solid #cfd8e3; background: transparent; border-radius: 0; padding: .05em 0 .05em .75em; color: #5a6b7f; font-size: .9rem; margin: .75em 0; }
blockquote.q::before { content: "原文"; display: inline-block; margin-right: .45em; font-size: .76rem; letter-spacing: .06em; color: #8a9aac; }
blockquote.dim { border-left: 3px solid #cfd8e3; color: #7b8a9b; font-size: .92rem; }
blockquote.ins { border-left: 4px solid #b8860b; background: #fffdf5; border-radius: 0 8px 8px 0; color: #5a4a1a; font-weight: 600; margin: .9em 0; padding: .7em 1em; }
blockquote.ins::before { content: "洞察"; display: block; margin-bottom: .18em; font-size: .72rem; font-weight: 700; letter-spacing: .1em; color: #b8860b; opacity: .85; }
body.recap .fig-insight { margin-top: .55em; padding: 0; border: 0; background: none; border-radius: 0; color: #5a6b7f; font-size: .88em; line-height: 1.65; }
strong.k { color: #003070; background: linear-gradient(transparent 62%, #ffe9a8 62%); padding: 0 .08em; }
body.recap .toc { background: #fbfdff; }
body.recap .figbox { margin: 1.3em 0; }

/* --- P3 纯 CSS 交互（v4.31 · references/recap-spec.md §6）---
   零脚本：折叠用 <details>，切换用 :checked + :has()，主题用 :has() 换变量。
   本段只出现在 recap 模式（RECAP_CSS 仅在 --recap 时拼进 <style>），
   ⇒ 长文 _final.html 的输出逐字节不变。 */
.rc-theme-input { position: fixed; top: 0; left: 0; width: 1px; height: 1px; opacity: 0; pointer-events: none; }
.rc-theme-btn { position: fixed; top: .7rem; right: .8rem; z-index: 9; width: 2rem; height: 2rem; line-height: 2rem; text-align: center; border: 1px solid #dbe4ef; border-radius: 50%; background: #fbfdff; color: #1a4480; cursor: pointer; user-select: none; font-size: .9rem; }
.rc-theme-btn::after { content: "☀"; }
.rc-theme-input:checked ~ .rc-theme-btn::after { content: "☾"; }

details.fig-fold { margin: 1.1em 0; border: 1px solid #dbe4ef; border-radius: 10px; background: #fbfdff; padding: .15em .95em .75em; }
details.fig-fold > summary { cursor: pointer; list-style: none; }
details.fig-fold > summary::-webkit-details-marker { display: none; }
details.fig-fold > summary::before { content: "▸"; display: inline-block; width: 1em; color: #1a4480; }
details.fig-fold[open] > summary::before { content: "▾"; }
details.fig-fold > summary > h3.module { display: inline; margin: .3em 0 .1em; border-left: none; border-bottom: none; padding-left: 0; }
details.fig-fold > summary > h2.part { display: inline-flex; margin: .3em 0 .1em; border-bottom: none; }

details.toc-fold { margin-bottom: 2em; }
details.toc-fold > summary { cursor: pointer; font-weight: 700; color: #003070; }
details.toc-fold[open] > summary { margin-bottom: .55em; }

.fig-toggle { border: 1px solid #dbe4ef; border-radius: 10px; background: #fbfdff; padding: .85em .95em; margin: 1.3em 0; }
.fig-toggle-label { display: inline-block; cursor: pointer; font-size: .9rem; color: #1a4480; background: #eef4fb; border: 1px solid #d5e3f2; border-radius: 999px; padding: .22em .8em; }
.fig-toggle .tg-on { display: none; }
.fig-toggle:has(> input:checked) .tg-on { display: block; }
.fig-toggle:has(> input:checked) .tg-off { display: none; }
.fig-toggle .tg-on, .fig-toggle .tg-off { margin-top: .65em; }
.fig-toggle figcaption { font-size: .84em; color: #5a6b7f; border-top: 1px dashed #dbe4ef; padding-top: .45em; margin-top: .7em; }

/* 明暗变量层：默认亮色；勾选主题开关后由 :has() 换成暗色 */
body.recap {
  --rc-bg: #ffffff; --rc-fg: #222222; --rc-h1: #003070; --rc-h2: #1a4480;
  --rc-soft: #f4f8fd; --rc-soft2: #f7fafd; --rc-card: #fbfdff; --rc-line: #dbe4ef;
  --rc-line2: #d0d8e0; --rc-muted: #5a6b7f; --rc-faint: #7b8a9b; --rc-code: #f4f4f4;
  --rc-th: #f0f4f8; --rc-bd: #cccccc; --rc-kicker: #eef4fb; --rc-kline: #d5e3f2;
  --rc-gold: #b8860b; --rc-goldbg: #fffdf5; --rc-goldline: #e6dcc0;
  /* 图元语义色角色（G-05）· recap 亮色 */
  --fig-accent: #1a4480; --fig-accent-soft: #eef4fb;
  --fig-accent-2: #b8860b; --fig-accent-2-soft: #fffdf5;
  --fig-ok: #2e7d4f; --fig-ok-soft: #e8f4ec;
  --fig-bad: #c23a2b; --fig-bad-soft: #fbe9e5;
  --fig-muted: #5a6b7f;
}
body.recap:has(.rc-theme-input:checked) {
  --rc-bg: #10161f; --rc-fg: #d7e3f0; --rc-h1: #a8c8f5; --rc-h2: #8fb8ef;
  --rc-soft: #16202c; --rc-soft2: #16202c; --rc-card: #141d28; --rc-line: #2a3949;
  --rc-line2: #2a3949; --rc-muted: #9fb2c6; --rc-faint: #8496a8; --rc-code: #16202c;
  --rc-th: #1b2632; --rc-bd: #2a3949; --rc-kicker: #16202c; --rc-kline: #2a3949;
  --rc-gold: #d9b45a; --rc-goldbg: #201d13; --rc-goldline: #4a4128;
  /* 图元语义色角色（G-05）· recap 暗色 */
  --fig-accent: #8fb8ef; --fig-accent-soft: #16202c;
  --fig-accent-2: #d9b45a; --fig-accent-2-soft: #201d13;
  --fig-ok: #6cc08c; --fig-ok-soft: #14261c;
  --fig-bad: #e08576; --fig-bad-soft: #2a1917;
  --fig-muted: #9fb2c6;
}
body.recap { background: var(--rc-bg); color: var(--rc-fg); }
body.recap h1 { color: var(--rc-h1); border-bottom-color: var(--rc-h1); }
body.recap h2, body.recap h3, body.recap h4 { color: var(--rc-h2); }
body.recap code, body.recap pre { background: var(--rc-code); }
body.recap blockquote { color: var(--rc-muted); border-left-color: var(--rc-h2); }
body.recap th, body.recap td { border-color: var(--rc-bd); }
body.recap th { background: var(--rc-th); }
body.recap .toc { background: var(--rc-soft2); border-color: var(--rc-line2); }
body.recap .hero { border-bottom-color: var(--rc-line); }
body.recap .kicker { color: var(--rc-h2); background: var(--rc-kicker); border-color: var(--rc-kline); }
body.recap .chip { color: var(--rc-h2); background: var(--rc-soft); border-color: var(--rc-line); }
body.recap .lede { color: var(--rc-muted); }
body.recap .part-sub { color: var(--rc-h1); }
body.recap .part-no { background: var(--rc-h2); }
body.recap h3.module { border-bottom-color: var(--rc-line); }
body.recap blockquote.q { color: var(--rc-faint); background: transparent; border-left-color: var(--rc-line2); }
body.recap blockquote.q::before { color: var(--rc-faint); }
body.recap blockquote.dim { color: var(--rc-faint); border-left-color: var(--rc-line); }
body.recap blockquote.ins { color: var(--rc-gold); background: var(--rc-goldbg); border-left-color: var(--rc-gold); }
body.recap blockquote.ins::before { color: var(--rc-gold); }
body.recap .fig-insight { color: var(--rc-muted); background: none; border: 0; }
body.recap strong.k { color: var(--rc-h1); background: linear-gradient(transparent 62%, var(--rc-goldbg) 62%); }
body.recap .figbox, body.recap .fig-toggle { background: var(--rc-card); border-color: var(--rc-line); }
body.recap .fig-note, body.recap .fig-toggle figcaption { color: var(--rc-muted); border-top-color: var(--rc-line); }
body.recap .fig-two > div { background: var(--rc-card); border-color: var(--rc-line); }
body.recap .fig-two h4 { color: var(--rc-h1); }
body.recap .fig-two .it { color: var(--rc-muted); border-bottom-color: var(--rc-line); }
body.recap .fig-plaque { background: var(--rc-soft); border-color: var(--rc-line); }
body.recap .fig-plaque .v { color: var(--rc-h1); }
body.recap .fig-plaque .l, body.recap .fig-plaque .n { color: var(--rc-muted); }
body.recap .fig-layer { background: var(--rc-card); border-color: var(--rc-line); border-left-color: var(--rc-h2); }
body.recap .fig-layer .nm { color: var(--rc-h1); }
body.recap .fig-layer .it { color: var(--rc-muted); }
body.recap .fig-narrative { background: var(--rc-goldbg); border-left-color: var(--rc-gold); }
body.recap .fig-narrative .qt { color: var(--rc-fg); }
body.recap .fig-narrative .at { color: var(--rc-faint); }
body.recap .fig-narrative .pt { color: var(--rc-muted); border-top-color: var(--rc-goldline); }
body.recap details.fig-fold { background: var(--rc-card); border-color: var(--rc-line); }
body.recap details.fig-fold > summary::before { color: var(--rc-h2); }
body.recap details.toc-fold > summary { color: var(--rc-h1); }
body.recap .fig-toggle-label { color: var(--rc-h2); background: var(--rc-kicker); border-color: var(--rc-kline); }
body.recap .rc-theme-btn { background: var(--rc-card); border-color: var(--rc-line); color: var(--rc-h2); }
/* 交互族（v4.29 P4-2）暗色变量适配 */
body.recap .fig-inter-fold { background: var(--rc-card); border-color: var(--rc-line); }
body.recap .fig-inter-fold > summary { color: var(--rc-h1); }
body.recap .fig-inter-fold > summary::before { color: var(--rc-h2); }
body.recap .fig-inter-item { border-top-color: var(--rc-line); }
body.recap .fig-inter-t { color: var(--rc-h1); }
body.recap .fig-inter-x { color: var(--rc-muted); }
body.recap .fig-inter-switch-label { color: var(--rc-h2); background: var(--rc-kicker); border-color: var(--rc-kline); }
body.recap .fig-inter-toggle .tg-off, body.recap .fig-inter-toggle .tg-on { color: var(--rc-muted); }
body.recap .fig-inter-tip { color: var(--rc-h2); border-bottom-color: var(--rc-gold); }
body.recap .fig-inter-tip-body { background: var(--rc-card); border-color: var(--rc-line); color: var(--rc-fg); }
/* G-48 交互定制形态暗色变量适配 */
body.recap .fig-inter-tabs .fig-tab-l { background: var(--rc-kicker); border-color: var(--rc-kline); color: var(--rc-h2); }
body.recap .fig-inter-tabs .fig-tab-r:checked + .fig-tab-l { background: var(--rc-goldbg); border-color: var(--rc-gold); color: var(--rc-h1); }
body.recap .fig-inter-tabs .fig-tab-panel { background: var(--rc-card); border-color: var(--rc-line); color: var(--rc-fg); }
body.recap .fig-inter-flip .fig-flip-card { background: var(--rc-card); border-color: var(--rc-line); color: var(--rc-fg); }
body.recap .fig-inter-flip .fig-flip-toggle:checked + .fig-flip-card { background: var(--rc-soft); border-color: var(--rc-gold); }
body.recap .fig-inter-flip .fig-flip-tag { background: var(--rc-goldbg); border-color: var(--rc-goldline); color: var(--rc-gold); }
body.recap .fig-inter-flip .fig-flip-hint { color: var(--rc-muted); }
body.recap .fig-inter-check .fig-check-row { border-bottom-color: var(--rc-line); }
body.recap .fig-inter-check .fig-check-l { color: var(--rc-h1); }
body.recap .fig-inter-check .fig-check-d { color: var(--rc-muted); }
body.recap .fig-inter-check .fig-check-box:checked + .fig-check-l { color: var(--rc-muted); }

/* --- 窄屏（≤768px）图元可读性（v5.14 · 棒7）---
   recap 页的两个 SVG 图元（rc-01 866×140 / rc-05 900×190）随容器等比缩小：
   375px 视口下有效字号仅 3.7–4.8px ⇒ 人眼不可读。
   修法与长文页一致：容器横向滚动 + SVG 宽度下限 900px（= 最宽图元固有宽 ⇒ 缩放 ≥1）。
   口径：① 只作用于 recap 页（body.recap），长文页窄屏规则不动；
        ② 只用 screen 媒体查询 ⇒ 打印不受影响；③ 不引入任何 JS；
        ④ 不触碰 #rc-theme 手动开关与任何 --rc-* 颜色变量（约束 B 解除边界）。 */
@media screen and (max-width: 768px) {
  body.recap .fig-v-custom { overflow-x: auto; }
  body.recap .figbox .figsvg { min-width: 900px; }
}
"""


RAW_ALLOWED_TAGS = (
    "svg", "figure", "figcaption", "details", "summary",
    "div", "section", "article", "table", "thead", "tbody", "tr", "ul", "ol", "li",
)


def collect_raw_block(lines: list[str], start: int) -> tuple[str, int] | None:
    """若 lines[start] 起是一个「独占成块」的原始 HTML 块，原样收集。

    返回 (原始 HTML, 结束行索引)；不是原始块则返回 None。

    规则（v4.28）：
    - 起始行必须以 allowlist 标签开头（<svg> <figure> <div> …）；
    - 块内不允许出现 <script（防注入）；
    - 块直到同标签闭合（或标签自闭合）为止，整块原样透传，不做 HTML 转义。
    """
    first = lines[start].strip()
    m = re.match(r"^<([a-zA-Z][a-zA-Z0-9-]*)", first)
    if not m:
        return None
    tag = m.group(1).lower()
    if tag not in RAW_ALLOWED_TAGS:
        return None
    buf: list[str] = []
    # 单行自闭合块（如 <svg width="10" height="10"/>）
    if first.endswith("/>") and first.count("<") == first.count(">"):
        return lines[start], start + 1
    depth = 0
    seen_open = False
    i = start
    while i < len(lines):
        line = lines[i]
        buf.append(line)
        if "<script" in line.lower():
            return None  # 含脚本 → 不透传，回退为普通转义段落
        opens = len(re.findall(r"<%s[\s/>]" % re.escape(tag), line, re.I))
        closes = len(re.findall(r"</%s\s*>" % re.escape(tag), line, re.I))
        depth += opens - closes
        seen_open = seen_open or opens > 0
        if seen_open and depth <= 0:
            return "\n".join(buf), i + 1
        if i > start and not line.strip() and opens == 0 and closes == 0:
            # 空行且没有闭合迹象 → 放弃，避免吞掉整篇文档
            return None
        i += 1
    return None


def slugify(text: str) -> str:
    s = re.sub(r"\s+", "-", text.strip())
    s = re.sub(r"[^\w\u4e00-\u9fff\-]+", "", s)
    return s or "section"


# --- recap 模式语法（v4.30）-------------------------------------------------
PART_RE = re.compile(r"^PART\s+([A-Za-z0-9]+)\s*[·.、:：]\s*(.+)$")
CHIPS_RE = re.compile(r"^<!--\s*chips\s*:\s*(.*?)\s*-->$", re.I)
# v4.31 · P3 纯 CSS 交互：折叠指令（标题下一行）——「<!-- fold -->」默认展开，
# 「<!-- fold closed -->」默认收起。纯 <details>，零脚本。
FOLD_RE = re.compile(r"^<!--\s*fold(?:\s+closed)?\s*-->$", re.I)
CALLOUT_RE = re.compile(r"^\[!(quote|note|insight)\]\s*(.*)$", re.I)

CALLOUT_CLASS = {"quote": "q", "note": "dim", "insight": "ins"}


def compute_fold_regions(lines: list[str]) -> dict[int, dict]:
    """预扫描：找出被 `<!-- fold -->` 标记的标题及其折叠区间。

    返回 {标题行号: {"end": 区间结束行号(不含), "closed": bool}}。
    区间 = 标题之后、下一个同级或更高级标题之前的全部内容；
    模块(h3)的区间自然嵌在 PART(h2) 的区间里 ⇒ 折叠可嵌套。
    """
    levels: dict[int, int] = {}
    for idx, line in enumerate(lines):
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            levels[idx] = len(m.group(1))
    order = sorted(levels)
    regions: dict[int, dict] = {}
    for idx in order:
        lvl = levels[idx]
        if lvl not in (2, 3):
            continue
        j = idx + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines):
            continue
        fm = FOLD_RE.match(lines[j].strip())
        if not fm:
            continue
        end = len(lines)
        for k in order:
            if k > idx and levels[k] <= lvl:
                end = k
                break
        regions[idx] = {"end": end, "closed": fm.group(0).lower().count("closed") > 0}
    return regions


def render_inline(text: str, recap: bool = False) -> str:
    """处理行内元素：加粗、斜体、代码、图片、链接。"""
    # 图片
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        r'<img src="\2" alt="\1" data-source="original">',
        text,
    )
    # 链接
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        r'<a href="\2">\1</a>',
        text,
    )
    # 加粗
    if recap:
        # recap：加粗即关键词高亮（references/editorial-grammar.md §2）
        text = re.sub(r"\*\*([^*]+)\*\*", r'<strong class="k">\1</strong>', text)
    else:
        text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    # 斜体
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    # 行内代码
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


_FIG_TAG_RE = re.compile(r"<[^>]+>")
_FIG_REF_TEXT_RE = re.compile(r"图(\d+)")
_REF_SKIP_TAGS = ("a", "code", "pre", "script", "style", "svg", "figure")


def _link_fig_text(text: str, nums: set[int]) -> str:
    def repl(m: re.Match) -> str:
        n = int(m.group(1))
        if n in nums:
            return f'<a class="fig-ref" href="#fig-{n}">图{n}</a>'
        return m.group(0)

    return _FIG_REF_TEXT_RE.sub(repl, text)


def link_figure_refs(body: str) -> str:
    """v5.2 K2：把正文里的「图N」转成指向编号图元的锚链接。

    仅当 body 里存在编号图元（``data-figure-number``）时生效；否则逐字返回。
    跳过 <a>/<code>/<pre>/<script>/<style>/<svg>/<figure> 内部文本，且只链接
    实际存在的图号（悬空号留给 V18 门禁报红，不在这里静默改写）。
    """
    nums = {int(n) for n in re.findall(r'data-figure-number="(\d+)"', body)}
    if not nums:
        return body
    out: list[str] = []
    depth = {t: 0 for t in _REF_SKIP_TAGS}
    pos = 0
    for m in _FIG_TAG_RE.finditer(body):
        seg = body[pos : m.start()]
        if seg:
            out.append(seg if any(depth.values()) else _link_fig_text(seg, nums))
        tag = m.group(0)
        out.append(tag)
        tm = re.match(r"<\s*(/?)\s*([a-zA-Z][a-zA-Z0-9-]*)", tag)
        if tm:
            closing, name = tm.group(1) == "/", tm.group(2).lower()
            if name in depth:
                if closing:
                    depth[name] = max(0, depth[name] - 1)
                elif not tag.rstrip().endswith("/>"):
                    depth[name] += 1
        pos = m.end()
    tail = body[pos:]
    if tail:
        out.append(tail if any(depth.values()) else _link_fig_text(tail, nums))
    return "".join(out)


def render_table(lines: list[str], start: int, recap: bool = False) -> tuple[str, int]:
    """渲染 Markdown 表格块。返回 HTML 与结束行索引。"""
    rows = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
        i += 1
    if len(rows) < 2:
        return "", start
    header, *body = rows
    if not all(set(c.replace(":", "").strip()) <= set("- ") for c in rows[1]):
        body = rows[1:]
        header_row = header
    else:
        body = rows[2:]
        header_row = header
    html = ["<table>", "<thead><tr>"]
    for c in header_row:
        html.append(f"<th>{render_inline(escape(c), recap)}</th>")
    html.append("</tr></thead><tbody>")
    for row in body:
        html.append("<tr>")
        for c in row:
            html.append(f"<td>{render_inline(escape(c), recap)}</td>")
        html.append("</tr>")
    html.append("</tbody></table>")
    return "".join(html), i


def render(
    md: str,
    title: str,
    recap: bool = False,
    theme: str = "",
    design_direction: str = "",
) -> str:
    lines = md.splitlines()
    # v5.1 W1：主题预设（token 层作用域）与设计方向（head meta）
    theme_cls = ""
    if theme and theme in THEME_NAMES and theme != "default":
        theme_cls = f" ldp-theme-{theme}"
    out: list[str] = []
    toc: list[str] = []
    in_code = False
    code_buf: list[str] = []
    in_list: str | None = None
    list_buf: list[str] = []
    # recap 骨架状态（v4.30）
    hero_buf: list[str] = []
    hero_html = ""
    hero_open = recap
    hero_pos = 0
    seen_h1 = False
    pending_lede = False
    # v4.31 · P3 折叠：`<!-- fold -->` 标记的标题，其正文进 <details>。
    fold_regions = compute_fold_regions(lines) if recap else {}
    fold_stack: list[dict] = []

    def hero_add(html: str) -> None:
        """recap：归入 hero 区（kicker / 标题 / 导语 / chips）。"""
        if hero_open:
            hero_buf.append(html)
        else:
            out.append(html)

    def emit(html: str) -> None:
        """recap：正文内容，先把 hero 区落盘再写正文。

        v4.31：若正处于折叠区间内，内容先进最内层折叠块的缓冲，
        折叠块关闭时整体写成 <details> 挂到父级容器。
        """
        nonlocal hero_open, hero_pos, hero_html
        if hero_open:
            hero_open = False
            hero_pos = len(out)
            if hero_buf:
                hero_html = '<div class="hero">' + "\n".join(hero_buf) + "</div>"
        if fold_stack:
            fold_stack[-1]["buf"].append(html)
        else:
            out.append(html)

    def close_fold() -> None:
        """关闭最内层折叠块：整体写成 <details> 挂到父级。"""
        region = fold_stack.pop()
        open_attr = "" if region["closed"] else " open"
        inner = "\n".join(region["buf"])
        emit(
            f'<details class="fig-fold"{open_attr}><summary>{region["summary"]}</summary>\n'
            f"{inner}\n</details>"
        )

    def flush_list() -> None:
        nonlocal in_list, list_buf
        if in_list is not None and list_buf:
            tag = "ul" if in_list == "ul" else "ol"
            items = "\n".join(
                f"<li>{render_inline(escape(item), recap)}</li>" for item in list_buf
            )
            emit(f"<{tag}>\n{items}\n</{tag}>")
        in_list = None
        list_buf = []

    i = 0
    while i < len(lines):
        while fold_stack and fold_stack[-1]["end"] <= i:
            close_fold()
        line = lines[i]
        if in_code:
            if line.strip().startswith("```"):
                emit(f"<pre><code>{escape(chr(10).join(code_buf))}</code></pre>")
                code_buf = []
                in_code = False
            else:
                code_buf.append(line)
            i += 1
            continue
        if line.strip().startswith("```"):
            flush_list()
            in_code = True
            i += 1
            continue
        if recap:
            cm = CHIPS_RE.match(line.strip())
            if cm:
                flush_list()
                chips = [
                    c.strip()
                    for c in cm.group(1).split("|")
                    if c.strip()
                ]
                spans = "".join(f'<span class="chip">{escape(c)}</span>' for c in chips)
                hero_add(f'<div class="chips">{spans}</div>')
                i += 1
                continue
            # v4.31 · P3 折叠指令：本身不产出内容（效果由被标记的标题承接）
            if FOLD_RE.match(line.strip()):
                i += 1
                continue
        if line.lstrip().startswith("<"):
            # v4.28: 原始 HTML/SVG 块透传（inline SVG 图表 / figure 组件）
            raw = collect_raw_block(lines, i)
            if raw is not None:
                flush_list()
                block, nxt_i = raw
                emit(block)
                i = nxt_i
                continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            flush_list()
            level = len(m.group(1))
            text = m.group(2).strip()
            anchor = slugify(text)
            if recap and level == 1:
                # hero 标题
                hero_add(f'<h1 class="hero-title" id="{anchor}">{render_inline(escape(text), recap)}</h1>')
                seen_h1 = True
                pending_lede = True
                i += 1
                continue
            if recap and level == 2:
                pm = PART_RE.match(text)
                if pm:
                    part_no, part_sub = pm.group(1), pm.group(2).strip()
                    inner = (
                        f'<span class="part-no">PART {escape(part_no)}</span>'
                        f'<span class="part-sub">{render_inline(escape(part_sub), recap)}</span>'
                    )
                    h2_html = f'<h2 class="part" id="{anchor}">{inner}</h2>'
                    toc.append(f'<li><a href="#{anchor}">{escape(part_sub)}</a></li>')
                    reg = fold_regions.get(i)
                    if reg:
                        fold_stack.append(
                            {"summary": h2_html, "buf": [], "closed": reg["closed"], "end": reg["end"]}
                        )
                    else:
                        emit(h2_html)
                    i += 1
                    continue
            if recap and level == 3:
                h3_html = f'<h3 class="module" id="{anchor}">{render_inline(escape(text), recap)}</h3>'
                reg = fold_regions.get(i)
                if reg:
                    fold_stack.append(
                        {"summary": h3_html, "buf": [], "closed": reg["closed"], "end": reg["end"]}
                    )
                else:
                    emit(h3_html)
                i += 1
                continue
            tag = f"h{level}"
            emit(f'<{tag} id="{anchor}">{render_inline(escape(text), recap)}</{tag}>')
            if level <= 2:
                toc.append(f'<li><a href="#{anchor}">{escape(text)}</a></li>')
            i += 1
            continue
        if line.strip().startswith("|"):
            flush_list()
            table_html, i = render_table(lines, i, recap)
            if not table_html:
                # 只有一行的「伪表格」：render_table 会原样返回 start，
                # 若不推进 i 就会死循环（v4.28 P1 实测复现）。
                # 退化为普通段落，并强制前进一行。
                emit(f"<p>{render_inline(escape(line), recap)}</p>")
                i += 1
            else:
                emit(table_html)
            continue
        if line.startswith("> "):
            flush_list()
            if recap:
                # 收集连续引用行，按 [!quote] / [!note] / [!insight] 分组渲染
                group: list[str] = []
                j = i
                while j < len(lines) and lines[j].startswith("> "):
                    group.append(lines[j][2:].strip())
                    j += 1
                segs: list[tuple[str | None, list[str]]] = []
                for gl in group:
                    gm = CALLOUT_RE.match(gl)
                    if gm:
                        mk, body_txt = gm.group(1).lower(), gm.group(2)
                    else:
                        mk, body_txt = None, gl
                    if segs and segs[-1][0] == mk:
                        segs[-1][1].append(body_txt)
                    else:
                        segs.append((mk, [body_txt]))
                for idx, (mk, texts) in enumerate(segs):
                    inner = "<br>".join(render_inline(escape(t), recap) for t in texts)
                    if mk is None and idx == 0 and not out and not hero_buf:
                        # 文档首行的纯引用 = kicker（场景标签）
                        hero_add(f'<div class="kicker">{inner}</div>')
                        continue
                    cls = f' class="{CALLOUT_CLASS[mk]}"' if mk else ""
                    emit(f"<blockquote{cls}>{inner}</blockquote>")
                i = j
                continue
            emit(f"<blockquote>{render_inline(escape(line[2:].strip()))}</blockquote>")
            i += 1
            continue
        ol_m = re.match(r"^(\d+)\.\s+(.*)$", line)
        ul_m = re.match(r"^[-*]\s+(.*)$", line)
        if ol_m or ul_m:
            new_kind = "ol" if ol_m else "ul"
            # ol 正则 group(2) 是内容；ul 正则 group(1) 是内容（group 索引不同）
            item = ol_m.group(2) if ol_m else ul_m.group(1)
            if in_list is not None and in_list != new_kind:
                flush_list()
            in_list = new_kind
            list_buf.append(item)
            i += 1
            continue
        if line.strip() == "":
            # 空行不必然结束列表：若下一个非空行仍是**同类**列表项，列表继续
            # （CommonMark 允许列表项之间有空行；旧实现在这里无条件 flush，
            #  会把 "1./空行/2." 拆成两个 <ol>，渲染出来每项都从 1 重新编号）
            j = i + 1
            while j < len(lines) and lines[j].strip() == "":
                j += 1
            nxt = lines[j] if j < len(lines) else ""
            nxt_kind = None
            if re.match(r"^(\d+)\.\s+(.*)$", nxt):
                nxt_kind = "ol"
            elif re.match(r"^[-*]\s+(.*)$", nxt):
                nxt_kind = "ul"
            if in_list is not None and nxt_kind == in_list:
                i = j  # 跳过空行，列表继续
                continue
            flush_list()
            i += 1
            continue
        flush_list()
        if recap and pending_lede and seen_h1:
            # H1 之后的第一个段落 = 导语
            pending_lede = False
            hero_add(f'<p class="lede">{render_inline(escape(line), recap)}</p>')
            i += 1
            continue
        pending_lede = False
        emit(f"<p>{render_inline(escape(line), recap)}</p>")
        i += 1

    flush_list()
    if in_code and code_buf:
        emit(f"<pre><code>{escape(chr(10).join(code_buf))}</code></pre>")
    while fold_stack:
        close_fold()

    toc_html = ""
    if toc:
        if recap:
            # v4.31 · P3：目录可折叠（<details> 包住 <div class="toc">，
            # 内层 div 保留 ⇒ check_recap 的 R4 正则照旧命中）
            toc_html = (
                '<details class="toc-fold" open><summary>目录</summary>'
                '<div class="toc"><ul>' + "\n".join(toc) + "</ul></div></details>"
            )
        else:
            toc_html = '<div class="toc"><strong>目录</strong><ul>' + "\n".join(toc) + "</ul></div>"
    if recap:
        # recap：hero 区在最前，目录紧随其后
        if hero_open and hero_buf:
            hero_html = '<div class="hero">' + "\n".join(hero_buf) + "</div>"
            hero_pos = 0
        parts = list(out)
        idx = hero_pos + (1 if hero_html else 0)
        if hero_html:
            parts.insert(hero_pos, hero_html)
        if toc_html:
            parts.insert(idx, toc_html)
        # v4.31 · P3：明暗主题开关（纯 CSS：checkbox + :has()）
        parts.insert(
            0,
            '<input type="checkbox" id="rc-theme" class="rc-theme-input">'
            '<label class="rc-theme-btn" for="rc-theme" title="切换明暗"></label>',
        )
        body = "\n".join(parts)
        body = link_figure_refs(body)
        head_css = CSS + RECAP_CSS
        body_cls = f' class="recap{theme_cls}"'
        # v5.11 P2：recap 页**不声明** color-scheme —— 它有 #rc-theme 手动开关，
        # 交给 UA 自动适配会与手动切换打架。
        meta_color_scheme = ""
    else:
        body = "\n".join(out)
        head_css = CSS
        body_cls = f' class="{theme_cls.strip()}"' if theme_cls.strip() else ""
        if toc_html:
            body = toc_html + body
        body = link_figure_refs(body)
        # v5.11 P2：长文页声明「明暗两态」⇒ 浏览器停止自动反色，
        # 由页面自身的 prefers-color-scheme 暗色层接管。
        meta_color_scheme = '<meta name="color-scheme" content="light dark">\n'
    meta_tag = ""
    if design_direction:
        meta_tag = (
            '<meta name="design-direction" content="'
            f'{escape(design_direction)}">\n'
        )
    return (
        "<!doctype html>\n"
        f"<html lang=\"zh-CN\"><head><meta charset=\"utf-8\">\n"
        f"<title>{escape(title)}</title>\n"
        f"{meta_tag}"
        f"{meta_color_scheme}"
        f"<style>{head_css}</style></head>\n"
        f"<body{body_cls}>{body}</body></html>"
    )


def read_frontmatter_keys(md: str) -> dict:
    """读文档开头 YAML frontmatter 里的标量键（theme / design_direction 等）。

    只解析 ``key: value`` 形态的标量（够用即可，不引入 YAML 依赖）。
    """
    if not md.startswith("---"):
        return {}
    lines = md.splitlines()
    end = None
    for i in range(1, len(lines)):
        if lines[i].startswith("---"):
            end = i
            break
    if end is None:
        return {}
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, _, val = stripped.partition(":")
        key = key.strip()
        if key:
            meta[key] = val.strip().strip('"').strip("'")
    return meta


def strip_yaml_frontmatter(md: str) -> tuple[str, bool]:
    """剥离文档开头的 YAML frontmatter（--- 包裹的元数据块）。

    返回 (处理后文本, 是否剥离成功)。
    """
    if not md.startswith("---"):
        return md, False
    # 找第二个 --- 作为结束标记
    lines = md.splitlines(keepends=True)
    if len(lines) < 2 or not lines[0].startswith("---"):
        return md, False
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].startswith("---"):
            end_idx = i
            break
    if end_idx is None:
        return md, False
    body = "".join(lines[end_idx + 1 :])
    return body.lstrip("\n"), True


def main(argv: list[str]) -> int:
    # v4.30: 支持可选的 --recap（recap 骨架模式）；默认行为与旧版完全一致
    # v5.1 W1: 新增 --theme <预设名> / --design-direction <文案>
    raw = argv[1:]
    recap = "--recap" in raw
    theme_cli = ""
    direction_cli = ""
    positional: list[str] = []
    i = 0
    while i < len(raw):
        token = raw[i]
        if token == "--recap":
            i += 1
            continue
        if token == "--theme" and i + 1 < len(raw):
            theme_cli = raw[i + 1]
            i += 2
            continue
        if token == "--design-direction" and i + 1 < len(raw):
            direction_cli = raw[i + 1]
            i += 2
            continue
        positional.append(token)
        i += 1
    args = positional
    if len(args) != 2:
        print(
            "Usage: python markdown_to_html.py <input.md> <output.html> "
            "[--recap] [--theme <预设名>] [--design-direction <文案>]",
            file=sys.stderr,
        )
        return 2
    src = Path(args[0])
    dst = Path(args[1])
    if not src.exists():
        print(f"ERROR: input not found: {src}", file=sys.stderr)
        return 1
    md = src.read_text(encoding="utf-8")
    # frontmatter 里的 theme / design_direction（CLI 优先 > frontmatter > 无）
    front = read_frontmatter_keys(md)
    md, stripped = strip_yaml_frontmatter(md)
    if stripped:
        print(f"INFO: stripped YAML frontmatter from {src.name}")
    theme = theme_cli or front.get("theme", "")
    direction = direction_cli or front.get("design_direction", "")
    title_match = re.search(r"^#\s+(.+)$", md, re.M)
    title = title_match.group(1).strip() if title_match else dst.stem
    html = render(md, title, recap=recap, theme=theme, design_direction=direction)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(html, encoding="utf-8", newline="\n")
    mode = "recap" if recap else "long-form"
    print(f"OK: wrote {dst} ({len(html)} bytes, mode={mode})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))