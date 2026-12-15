# long-doc-processor 优化方案 v4.28 提案（2026-12-15）

> 依据：微信输入法 AI 录音笔「智能转写 recap」4 例产物的深度取证 + 本技能现状核对。
> 取证样本（已抓取原文落盘）：
> - `https://r.qq.com/wetype/voicerecorder?share_token=shr-1V7c…`（王振：从欠债六个多亿，到分文不欠）
> - `…shr-4PqYNlC…`（磁悬浮装备企业：融资与政策成长账本）
> - `…shr-2y8wm6a…`（机场照明巡检机器人合作洽谈纪要）
> - `…shr-WUYRbK9…`（派欧云：从 PPTV 到 Token 工厂）
>
> 抓取手法（可复现）：分享页 HTML 里的 `<iframe src="/wetype/api/getVoiceRecorderFrame?share_token=…">`
> → 带上 `Referer: https://r.qq.com/wetype/voicerecorder` 请求该接口 → 得到 38–66 KB 的**自包含 recap HTML**
> （正文、样式、图表、交互脚本全在这一份里）。

---

## 0. 结论先行

微信输入法这 4 份 recap 证明了一件事：**「录音 → 图文并茂」这条路，不需要一张位图就能成立。**

- 4 份产物共 **58 个 figure**，`<img>` 数量为 **0**；其中 **27 个是 inline SVG 真图表**
  （折线 / 柱条 / 环形 / 分层 / 节点连线），其余是 CSS 组件（时间线、对照卡、账本铭牌、比例条）。
- **100% 的 figure 都带 `data-visual-source`（依据哪句原话）+ `data-visual-type`（图是哪一类）**
  + `data-visual-relation`（图在表达什么关系）+ `data-visual-title`。
- 页面骨架高度一致：hero（kicker / h1 / lede / chips）→ PART（part-no / h2 / part-sub）→
  module（h3 / 正文 / figure / 洞察块）→ 收尾。
- 正文有一套**编辑语义层**：`.q` 引述块、`.dim` 降级旁注、`.k` 关键词高亮、`.ins` 洞察块、
  三级导语（kicker / lede / part-sub）。

对 long-doc-processor 的意义：本技能**图的部分只有一个来源**（视频关键帧截图，8 张硬上限、
单图 ≤200KB），并且渲染器**根本不渲染 SVG**（见 §2 缺陷 D1）。要达到 recap 那个完成度，
缺的不是"再多找几张图"，而是**一整套矢量图元体系 + 图↔原话溯源 + 编辑语法**。

本提案给 4 个方案（A/B/C/D），建议 **P0 = A1 + D1（当天可完成）**，**P1 = B（2–3 天）**，
**P2 = C（3–5 天）**。

---

## 1. 取证：recap 产物的形态解剖

### 1.1 硬指标（4 页统计）

| 页面 | 字符数 | figure | inline SVG | 位图 `<img>` | 带 `data-visual-source` | 交互组件 |
|---|---|---|---|---|---|---|
| 王振（分享会） | 38.6 K | 10 | 1 | **0** | 10/10 | 1（对话重放） |
| 磁悬浮（科委课题） | 65.8 K | 19 | 10 | **0** | 19/19 | 2（试算 + 切换） |
| 机场机器人（纪要） | 54.1 K | 16 | 14 | **0** | 16/16 | 0 |
| 派欧云（到访交流） | 48.4 K | 13 | 2 | **0** | 13/13 | 0 |
| **合计** | — | **58** | **27** | **0** | **58/58** | 3 |

### 1.2 骨架（4 页一致）

```html
<header class="hero">
  <p class="kicker">线下分享 · 实录整理</p>          <!-- 场景标签 -->
  <h1>从欠债六个多亿，到<span class="hl">分文不欠</span></h1>
  <p class="lede">讲述人王振：……这场边吃边聊的分享，从「债务用什么方式收场」开始。</p>
  <div class="chips">…</div>                          <!-- 受访 / 组织 / 形式 -->
</header>
<section class="part">
  <div class="part-head"><span class="part-no">PART A</span>
    <div><h2>从破产到还清</h2><p class="part-sub">债怎么压垮人，又怎么翻篇。</p></div>
  </div>
  <article class="module">
    <h3>五年，还清六个多亿</h3>
    <p>正文…<span class="k">化整为零</span>…</p>
    <p class="dim">次要细节（视觉降级）</p>
    <div class="q">「引述金句，<b>关键词加粗</b>」</div>
    <figure class="figbox" data-visual-id="…" data-visual-type="时间线"
            data-visual-relation="…" data-visual-source="原话片段" data-visual-title="…">
      …图元…
      <p class="fig-note">图注：…</p>
    </figure>
    <p class="ins"><span class="ins-tag">提示</span>洞察一句话</p>
  </article>
</section>
```

### 1.3 图元族谱（跨 4 页归纳，≈ 30 个标签 → 8 个可复用族）

| 族 | 出现过的类型标签 | 实现方式 | 是否需要数值数据 |
|---|---|---|---|
| **时间线族** | 时间线 / 刻度式横向时间线 / 时间线对比图 / 流程时间线 / 竖排里程碑 | CSS（竖排刻度 + 节点）或 SVG | 否（节点 + 年份 + 一句话） |
| **对照族** | 对比图 / 对照关系图 / 对应关系图 / 双卡对照 / 双栏对照 / 双景对比 / 对比条形图 / 成本对比 | CSS 双栏 或 SVG 条形 | 少量（比值/金额） |
| **流程族** | 流程图 / 步骤图 / 闭环流程图 / 演进流程图 / 联锁流程图 / 机制连线图 | CSS 步骤条 或 SVG 连线 | 否 |
| **账本/铭牌族** | 政策账本卡 / 条款铭牌卡 / 数字铭牌卡 / 启动铭牌 / 融资刻度 / 阶梯图 | CSS 表格化卡片 | 是（金额/期限） |
| **分层/架构族** | 架构分层图 / 架构示意图 / 生态关系图 / 角色分工图 | SVG 分层/节点图 | 否 |
| **关系/机制族** | 关系示意图 / 机制示意插画 / 机制对比图 | SVG | 否 |
| **交互族** | 交互试算组件 / 交互切换组件 / 交互对话重放 | `<template>` + `<script>` + button | 是 |
| **叙事块** | 引述块 / 旁注 / 洞察块 / 题记 | CSS | 否 |

### 1.4 三条值得抄的"产品判断"

1. **图必须有出处**：`data-visual-source` 存的是**原话片段**，不是 LLM 的转述。
   → 机器可校验（与 cleaned.md 的原句做子串匹配），人可复核。
2. **零位图也成立**：没有一张 `<img>`。矢量图 = 体积小、可 diff、可打印、可再加工。
3. **信息密度靠"版面语法"而不是靠"图多"**：`dim` 旁注降级、`ins` 洞察块提级、
   `part-sub` 一句话导语 —— 这些是纯 CSS/排版层面的事，成本极低。

---

## 2. 现状核对：long-doc-processor 缺什么

| 维度 | 本技能现状（取证） | recap 水平 | 差距 |
|---|---|---|---|
| 渲染器 | `scripts/markdown_to_html.py` 256 行，正则级 Markdown→HTML，内嵌 CSS | 单文件自包含 + 27 个 inline SVG | **缺陷 D1**：原始 HTML/SVG 不透传 |
| 图的来源 | 只有视频关键帧截图（8 张上限、≤200KB）+ `generate_image.py` 配图 | 全部矢量，无位图 | 缺"矢量图元体系" |
| 图 ↔ 原话 | 无任何机制 | 100% 带 source | 缺**溯源字段** |
| 编辑语法 | 只有 Markdown 标准语法 + `**加粗**`/表格/多行 blockquote | kicker/lede/part-sub/q/dim/ins/figure | 缺**语义层** |
| 门禁 | 52 条规约，**全是文本质量**（标点/结构/守恒/目录） | 无 | 缺**视觉/信息密度门禁** |
| 交互 | 无 | 3 个交互组件 | 可选，不急 |

### 缺陷 D1（实锤，本轮已复现）

`markdown_to_html.py` 对每一行做 `render_inline(escape(line))` ⇒ **Markdown 里的 `<svg>` 被转义成可见文本**：

```
$ printf '# T\n\n<svg width="100" …><rect …/></svg>\n' > svgtest.md
$ python scripts/markdown_to_html.py svgtest.md svgtest.html
OK: wrote svgtest.html (1389 bytes)
$ grep -c "<svg" svgtest.html
0
$ grep -o "&lt;svg[^<]*" svgtest.html
&lt;svg width=&quot;100&quot; …&gt;
```

⇒ `references/path-g-typography-fallback.md` §4.4 宣传的「SVG inline 流程图」**在渲染层根本渲染不出来**，
Path G 的"排版强化"实际退化成了"转义后的文本垃圾"。这是本提案所有矢量路线的**前置阻塞项**。

---

## 3. 方案

### 方案 A · 编辑语法下沉（P0，0.5 天）

**A1（阻塞项）渲染器支持原始 HTML/SVG 透传**
- `markdown_to_html.py` 新增 `render_raw_block()`：整行以 allowlist 标签开头（`svg` / `figure` /
  `figcaption` / `details` / `summary` / `div` / `p` / `table`）且该行**独立成块**时，原样透传不转义；
  其余行维持现状（全部转义）。
- allowlist + 独立成块 = 最小开口，不引入任意脚本注入（`<script>` 不在 allowlist）。
- 配套：`verify_html.py` 新增第 25 项「inline SVG 可解析且未被转义」。

**A2 编辑语法（Markdown 方言 → CSS 类）**
新增 `references/editorial-grammar.md`，规定 6 类语义块及其写法（沿用现有 Markdown + 有限 HTML）：

| 语义 | 写法 | 渲染类 | 用途 |
|---|---|---|---|
| 场景标签 | 首行 `> 线下分享 · 实录整理`（或 HTML 注释指令） | `.kicker` | 交代体裁 |
| 导语 | H1 后第一段 | `.lede` | 3 句以内总述 |
| PART | `## PART A · 标题` | `.part-no/.part-sub` | 章级导航 |
| 引述块 | 多行 blockquote | `.q` | 金句 |
| 旁注 | `> 注：` 或行尾 `(旁注)` | `.dim` | 细节降级 |
| 洞察块 | `> 提示：` | `.ins` | 编辑者视角的一句话提炼 |

> 注意：与现有规约 `NO-SINGLE-LINE-BLOCKQUOTE-CALLOUT`（v4.18）冲突 ⇒ 必须用**不同标记**
> （如 `> [!note]` / `> [!quote]` / `> [!insight]`），或给 blockquote 加 class 区分。

**A3 门禁**：每章 ≥1 个视觉块（figure/表/代码块三选一即算），Keynote 式密度上限。

---

### 方案 B · 图元库 + 图生成器（P1，2–3 天）★ 最核心

**B1 `references/figure-grammar.md`**
把 §1.3 的 8 个族固化为 **8 个可复用图元**，每个给出：
- 数据契约（YAML/JSON）：`{"type": "timeline", "title": …, "source": "…", "items": [...]}`；
- 渲染实现：CSS 模板 或 inline SVG 模板（纯字符串拼装，零依赖）；
- 何时**不**用（超过 7 节点改用表格 —— 与 Path G §7「SVG 迷宫图」教训一致）；
- 反例（不要为了"看起来有图"硬塞）。

**B2 `scripts/render_figures.py`**
- 输入：`cleaned.md` + 抽取出的结构化图数据（由 LLM 或规则产出）→ 输出：回插 Markdown 的 figure 块；
- 两种数据来源：
  1. **提升**：Markdown 里已有的表格（→ 对照卡 / 条形图）、有序列表（→ 步骤流）、
     含年份的句子（→ 时间线）、两栏优缺点段落（→ 双卡对照）；
  2. **新造**：LLM 按契约产出图数据（受守恒校验约束）。
- **溯源自动填**：脚本从 cleaned.md 里 grep 匹配到的原句写进 `data-visual-source`；
  匹配不上就**拒绝生成该图**（守恒优先于好看）。

**B3 视觉元数据成为一等公民**
每个 figure 携带：
```
data-visual-id    唯一 slug
data-visual-type  图元类型（8 族枚举）
data-visual-title 图标题
data-visual-relation 这张图在表达什么关系（一句话）
data-visual-source 依据的原话（必须是 cleaned.md 的子串）
```
→ 与 recap 完全对齐，且**机器可校验**。

**B4 `scripts/check_visual_diversity.py`**
统计图元类型分布，判红条件：
- 单一类型占比 > 60% 且图数 ≥ 5（避免"30 张全是同一个时间线"）；
- 每图必须有 `data-visual-source` 且能在源文中定位；
- 图注覆盖率 100%（每 figure 有 figcaption/fig-note）。

---

### 方案 C · 双产物（P2，3–5 天）★ 差异化最大

新增 **Phase 3.5「可视化纪要」**：同一份 `cleaned.md` 渲染出两份 HTML：

| 产物 | 目标读者 | 形态 | 门禁 |
|---|---|---|---|
| `_final.html`（现有） | 完整阅读 / 归档 | 长文讲义，长段落 + 表格 + 截图 | 现有 24 项 verify_html |
| `_recap.html`（新增） | 分享 / 快速回顾 | hero + PART + module + 密集 figure + 零位图 + 单文件自包含 | 新增视觉门禁组 |

recap 产物的骨架直接对标 §1.2（hero / PART / module / figure / 洞察块），
**图全部来自 B 的图元库**（与长文共用同一份图数据，不重复生成）。

- 冲突处理：recap 是**提炼**，与本技能的"六重守恒"直接冲突 ⇒
  **recap 是独立产物、独立门禁**，绝不能拿 `_recap.html` 冒充 `_final.html` 交付。
- 附加收益：`_recap.html` 自包含、零位图 ⇒ 微信/邮件转发、PDF 导出、移动端阅读都友好。

---

### 方案 D · 交互组件（P3，可选，风险自担）

recap 4 页里有 3 个交互组件（试算滑杆、有无执行订单切换、对话逐句重放）：
- 实现：`<template>` + `<button>` + 一小段 JS（无框架）；
- 风险：HTML 产物里出现可执行脚本 ⇒ 需要 (1) 脚本白名单（只允许数据驱动的重绘）、
  (2) `verify_html` 增加"script 数量与内容审计"项；
- **建议**：先不做。等 P1/P2 稳定、且明确有"读者要自己算"的场景再上。

---

## 4. 执行顺序（建议）

| 优先级 | 内容 | 预估 | 产出物 |
|---|---|---|---|
| **P0** | A1（SVG/HTML 透传）+ verify_html 第 25 项 + A2 编辑语法文档骨架 | 0.5 天 | `references/editorial-grammar.md`、`markdown_to_html.py` 改动 |
| **P1** | B1 图元契约 + B2 `render_figures.py` + B3 元数据 + B4 `check_visual_diversity.py` | 2–3 天 | `references/figure-grammar.md`、2 个新脚本、规约 53–56 |
| **P2** | C 双产物（`_recap.html`） | 3–5 天 | `scripts/render_recap.py`、`references/recap-render.md` |
| **P3** | D 交互组件 | 按需 | — |

**P0 的验收**：把 §1 里抓下来的 recap HTML 里任意一个 SVG 片段塞进 Markdown，
渲染后 `grep -c "<svg"` ≥ 1 且浏览器可见 ⇒ Path G 的 SVG 路线正式打通。

---

## 5. 不做的事（明确划线）

1. ❌ 不引入位图依赖（不新增图片管线、不放宽 8 张/200KB 限制 —— 矢量路线不需要）。
2. ❌ 不用 LLM 直接吐 HTML（ recap 的图是"数据 + 契约"生成的，不是模型自由发挥的）。
3. ❌ 不把 `_recap.html` 和 `_final.html` 混为一谈（提炼 ≠ 守恒）。
4. ❌ 不为了"图多"硬塞（沿用 Path G §6 反模式：宁可少图，不要勉强图）。
5. ❌ 不引入第三方渲染依赖（保持"纯 Python + 标准库"，与现技能一致）。

---

## 6. 本轮已顺手修掉的东西（与提案相关）

| 项 | 说明 |
|---|---|
| 缺陷 D1 | `markdown_to_html.py` 增加 allowlist 原始 HTML/SVG 透传 + `verify_html.py` 第 25 项（原样转义的 SVG 判红） |
| README | 补记 v4.27 两处修复（edge_interactive_check 假阳性 / check_html_anchors GBK 兼容），版本历史与当前状态表对齐 |

---

## 7. 必读顺序

1. 本文件
2. `references/path-g-typography-fallback.md`（Path G 六模式与"SVG 迷宫图"教训）
3. `references/qa-gates.md`（现有门禁清单，新增项挂在这里）
4. `scripts/markdown_to_html.py`（渲染器本体）
5. `scripts/verify_html.py`（门禁本体）
6. `references/image-pipeline.md` + `references/image-style.md`（现存的位图路线，与矢量路线并存）
