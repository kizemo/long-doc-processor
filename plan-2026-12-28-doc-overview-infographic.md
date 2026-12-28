# 全文版 HTML 笔记「头部信息图」实施计划（2026-12-28）

> 主题：在全文版笔记 `_final.html` 的头部新增一张**全文要点速览信息图**，提炼全文重点与核心内容。
> 状态：**棒 1–棒 7 已完成并入库**；棒 7 = recap 窄屏修法 + 长文页窄屏暗态复验（SKILL v5.14.0，工作本体提交 **`6150c3f`**）（recap 窄屏修法 + 长文页窄屏暗态复验；SKILL v5.14.0）（`e8a5bc6` + `a34a0b0` + `3d39ee0` + **`526356b`** + **`1075672`**（棒 6 窄屏修法① + SKILL v5.13.0）；**5 个部署点已同步**（21 文件 sha256 一致）；**已推送 `origin/main`**（本地与远端一致）；棒 6 结论见 **§10.11**；棒 5 见 §10.10，棒 4 见 §10.6–§10.8，收口台账见 `docs/handoff-2026-12-28-doc-overview-infographic.md`（棒 6 结论见其 §11）。
> 前序：`handoff-2026-12-25-ai-recorder-v5.md` §AU（= `plan-2026-12-27-v57-notes-quality.md` §8.16，第二步 recap 质量收口）。
> 本计划**不重做** §AU 已完成的三项（生成器去套话 / R14–R15 门禁 / Edge 肉眼验收）。

---

## 一、背景与目标

### 1.1 用户诉求（2026-12-28 原话）

> 希望输出的全文 html 笔记，能提炼全文的重点、核心内容，制作一张信息图，放在文本笔记的头部。

### 1.2 当前产物形态（盘上实测）

| 产物 | 路径 | 实测 |
|---|---|---|
| 全文版笔记（HTML） | `G:\study\2026-12-26_三胖_全店布局\output\三胖_全店布局_final.html` | 196,289 B（引用 §8.14，**待盘上回读复核**） |
| 全文版笔记（MD） | `output\三胖_全店布局_cleaned.md` | 146,205 B（含 15 个图元 HTML 块 + 图表索引） |
| 净化正文（渲染输入） | `tmp\三胖_全店布局_clean_v57.md` | 1,926 行 / 121,207 B（引用 §8.14） |
| 短摘要 recap | `output\三胖_全店布局_recap.html` | 60,833 B（§AU6 Edge 已验收） |

正文首部实测（本轮直读 `clean_v57.md`）：

```
--- type: long-article / title: 从利润生死到推品转化与规模增长的实战拆解 ---
# 从利润生死到推品转化与规模增长的实战拆解
## 1. 利润生死线：增长质量与经营成果
  过去两天参与了 200 多个品牌的建设……我们的判断标准是：过去一年同时运营的这 200 个品牌中，约 70% 实现了增长。
```

⇒ **正文目前「开门见山就是第一节正文」，没有任何全文级概览**；读者要读完 1,926 行才能拿到全局结论。这是本计划要补的缺口。

### 1.3 目标（可验收）

1. 全文版 `_final.html` 头部出现**一张**信息图（总览卡），读者 15 秒内可拿到：核心结论 / 关键数字 / 核心要点 / 主线路径。
2. 信息图**每一条内容都有原文依据**（逐字 basis），不引入任何编造或改写失真。
3. 不破坏本仓库既有的一切硬承诺：溯源红线、图号闭环、长文渲染逐字节不变、交付目录规范。

### 1.4 明确的「不做」

- ❌ 不给 recap 短摘要加概览（本次只做全文版；recap 形态不同，另议）。
- ❌ 不改 `markdown_to_html.py` 的共享 CSS、不改默认渲染路径（见 §2.2 约束 B）。
- ❌ 不动 v57 已闭环的正文改写、数字口径裁决（442.7 万方案 A 已定稿，见 §8.14）。
- ❌ 不改现有 15 个图元的编号与正文交叉引用（概览**不占图号**）。
- ❌ 不引入新依赖；不引入 JS（保持 R8 零脚本）。

---

## 二、取证与硬约束（本轮盘上实测，不是引用）

### 2.1 全文版渲染链路（`_v57_build.py` 实读）

```
clean_v57.md
  → render_figures.py --spec longfig_spec_v57.json --replace --number-figures   （按 anchor 插图 + 编号）
  → add_fig_index.py --spec longfig_spec_v57.json --title 图表索引                （按 data-figure-number 建索引）
  → copy → output\三胖_全店布局_cleaned.md
  → markdown_to_html.py FIGMD FINAL                                            （纯 md→html 透传）
```

18 步门禁（`_v57_build.py` 内 `sh(..., gate=True)`）：G20–G22 ×2、verify_all、verify_html、long_paragraphs、html_anchors、visual(长文)、summary_schema、check_recap、visual(recap)、quote_guard ×2、regression。

### 2.2 三条不可违反的既有承诺（读盘原文得出）

| # | 约束 | 原文出处 | 对本计划的含义 |
|---|---|---|---|
| A | **溯源红线**：「`data-visual-source` 必须是源文的**逐字子串**，机器校验。填不上就**不出图** —— 不要用「自己总结的一句话」凑数」 | SKILL.md Gotchas v4.29 | 概览的每条要点必须能落到**逐字原文**；落不到就丢弃该条 |
| B | **开关隔离**：「不带 `--recap` 时长文 `_final.html` 输出**逐字节不变**」「暗色模式别改共享 CSS」 | SKILL.md Gotchas v4.30 / v4.31 | **概览在 md 层注入**，`markdown_to_html.py` 与共享 CSS **零改动** |
| C | **图号闭环**：「一旦有编号，所有图元都必须编号（不许混编）」；编号须连续 1..M；每个编号图至少被正文引用一次 | `check_visual_diversity.py:973-1076`（V18） | 概览若不编号会被 V18 判「存在未编号图元」⇒ 需**角色豁免**，且豁免面必须极窄 |

### 2.3 图元契约（`render_figures.py:1932-1997` 实读）

- 族名 + 形态说明：`data-visual-type="族名｜形态说明"`，另出 `data-visual-design`；`split_shape()` 拆族名。
- 族没有 builder ⇒ **安全查表返回空串**（不抛 KeyError），跳过原因写进 `--report`。
- 图注回落链：`caption → note → relation → title`；显式 `caption=""` ⇒ 输出空 `figcaption[hidden]`（V3 仍算有图注）。
- `insight` ⇒ `<div class="fig-insight">`；编号仅在 `--number-figures` 下注入 `_number` ⇒ `id="fig-N" data-figure-number="N"`。
- spec 字段（`longfig_spec_v57.json` 实读）：`id / type / shape / title / relation / caption / insight / source / anchor / data`。

### 2.4 门禁清单（`check_visual_diversity.py` 实读定位）

| 门禁 | 行号 | 对概览图的判定 |
|---|---|---|
| V1 元数据完整 | 904 | 5 个 `data-visual-*` 必填 ⇒ 概览同样要齐 |
| V2 溯源是原文逐字子串 | 934-938 | **冲突点**：概览是聚合图，单串不适配 ⇒ 见 §3.3 V21 |
| V3 有 `<figcaption>` | 908 | 概览必须给 caption（量化图还要单位/时间） |
| V4 类型多样性（按族名） | 1274 | 新增「总览」族占比低，不触发 |
| V12 量化图须写单位/时间/概数 | 677 | 概览含数字 ⇒ caption 必写「单位：…；时间：…」 |
| V13 形态说明双写一致 | 803 | `type` 尾串 == `data-visual-design` |
| V14 关系句质量 | 823 | relation 非空、非过短、非复述标签 |
| V15 深提炼双段 | 838 | 量化图需 caption + `fig-insight` 结论段 |
| V16 token 层 | 867 | 图内**不得硬编码色值**，走 `var(--ldp-*)` |
| V17 溯源逐段比对 | 939 | 与 V2 同源 |
| V18 图号引用一致性 | 973 | **需要角色豁免**（§3.4） |
| V19 备注去过程化 | 1085 | caption/insight 禁「口径/正文/本图/披露/约数…」⇒ 复用 `fig_note_policy.py` |
| V20 版式溢出/重叠 | 1144 | 概览文字多 ⇒ 必须 bbox 自检 |

> `scripts/fig_layout_geom.py` 已存在（bbox 宽度估算），V20 与新 builder 共用。

### 2.5 交付目录规范（SKILL.md v4.25）

- `output/` 根目录**只放**交付物：`<stem>_cleaned.md` / `<stem>_final.html` / `img/`。
- 任何 `.json` / `.py` / `_raw` / `_transcript` / `parts/` 落在 `OUT` 根 ⇒ 违规。
- ⇒ 概览 spec JSON 必须落在 `tmp/`，**不能**进 `output/`。

### 2.6 部署点与版本

- 当前技能版本 **v5.10**（SKILL.md 头部 `long-doc-processor v5.10`）⇒ 本次升 **5.11.0**。
- 五部署点同步脚本 `.tmp_p3\sync_v58.py`（D-claude / E-claude / C-claude / mcode / workbuddy），SRC 194 文件（引用 §AU8，**待盘上回读**）。
- 本轮新增文件须同步到全部 5 点并复核 `mismatch=none`。

---

## 三、方案

### 3.1 总体形态

概览是一张**新图元族「总览」**（inline SVG，`var(--ldp-*)` token 层），以**图元 HTML 块**的形式插进 md 的 H1 标题之后、第一个 `## ` 章节之前；`markdown_to_html.py` 只做透传 ⇒ 约束 B 自动满足。

四层结构（自上而下）：

| 层 | 内容 | 数量上限 | 单项长度上限 |
|---|---|---|---|
| L1 结论条 | 全文一句话核心论点 | 1 | ≤ 60 字 |
| L2 数字带 | 最能代表全文的数字（值 + 标签 + 单位） | 3–5 | 标签 ≤ 8 字 |
| L3 要点卡 | 核心要点（标题 + 一句说明） | 5–8 | 标题 ≤ 10 字 / 说明 ≤ 24 字 |
| L4 主线路径 | 章节主线（箭头链） | 3–5 节点 | 节点 ≤ 12 字 |

SVG 布局：`viewBox="0 0 900 H"`，H 按内容算（预估 520–640）。L2 横排等分、L3 两行网格、L4 底部链。**所有文字宽度用 `fig_layout_geom.py` 估算后再定位**，V20 复检 bbox。

### 3.2 内容生产：`scripts/figspec_overview.py`（新增，技能仓库内）

参照已在库的两支生成器（`figspec_long.py` / `figspec_recap.py`）的成熟模式：**提示词 → 规范化 → 校验 → 回填重试**。

1. **输入**：净化正文 `clean_v57.md`（1,926 行）。
   - 全文提炼不做「盲读 146 KB」——优先复用项目侧已有资产：
     - `tmp/S5_full_read_v57.md`（S5 全篇逐段通读报告，27,276 B / 151 行，含「必须修 26 / 建议修 26 / 待回听 61」及关键定稿项）；
     - `scripts/extract_skeleton.py` 产出的章节骨架；
     - 正文每章 H2 导语 + 各 H3 首段。
   - 三者合成 prompt 上下文，**只读必要切片**（成本与漂移双控）。
2. **输出**：`tmp/overview_spec_v58.json`，结构：

```json
{
  "figures": [{
    "id": "ov-01",
    "role": "overview",
    "placement": "head",
    "type": "总览",
    "shape": "总览｜四层要点卡版式",
    "title": "全文要点速览",
    "relation": "增长质量的判断标准、流量与运营分工、以及从流量到利润的转化链路。",
    "caption": "单位：万人 / 百分比；时间：2026 年 8 月至 10 月",
    "insight": "把规模增长拆成客户数、客单价、转化率三条线，再按利润结果排序接受度。",
    "source": "<L1 结论的逐字依据句>",
    "thesis":  {"text": "<提炼句 ≤60 字>", "basis": "<逐字子串>"},
    "metrics": [{"value": "442.7 万", "label": "总人群规模", "basis": "<逐字子串>"}],
    "items":   [{"title": "<≤10 字>", "text": "<≤24 字>", "basis": "<逐字子串>"}],
    "path":    [{"label": "<≤12 字>", "basis": "<逐字子串>"}]
  }]
}
```

3. **规范化与校验（生成器内）**：
   - 每条 `basis` 必须**逐字命中正文**（用 `in` 检索，取不到 ⇒ 回填重试；仍失败 ⇒ 丢弃该条，**宁缺毋滥**）；
   - `value` / `text` 中出现的**所有数字**必须出现在其 `basis` 内（防止数字漂移）；
   - 命中 `fig_note_policy.BAD_NOTE_PATTERNS` 的 caption / insight ⇒ 丢弃并重试；
   - 数量与长度超上限 ⇒ 截断到上限并记录（不得静默）。
4. **产出 `data-visual-basis` 属性**：渲染时把每条的 `basis` 序列化成 JSON 写进图元属性，供 V21 校验（门禁只看 HTML + `--source`，不读 spec JSON）。

### 3.3 新门禁 **V21「聚合图元逐项有据」**（`check_visual_diversity.py`）

针对 `role="overview"` 的图元逐条判：

1. 每条 `items` / `metrics` / `thesis` / `path` 节点都必须有 `basis`，且 `basis` **逐字命中 origin**（`--source` 原文）；
2. 该条正文里的**数字 token**必须出现在自己的 `basis` 内；
3. `caption` / `insight` 命中 `fig_note_policy.BAD_NOTE_PATTERNS` ⇒ 判红（与 V19 共用策略，不新增词表）；
4. 缺 `data-visual-basis` / 条目数 0 / 超上限 ⇒ 判红。

判定逻辑放独立模块 `scripts/overview_gate.py`（与 `recap_density_gate.py` 同风格：常量集中在顶部、调用点不硬编码），`check_visual_diversity.py` 只负责挂载与报告。

### 3.4 V18 角色豁免（**窄口子**）

- 规则：带 `data-visual-role="overview"` 的图元**豁免**「未编号图元」与「必须被正文引用」两条；
- 同时新增**反向约束**：全文 `role="overview"` 的图元**有且仅有 1 个**，且必须在**第一个 `## ` 章节之前**出现（位置错 ⇒ 判红）；
- 其余 15 个正文图元**编号、顺序、正文引用一律零变化**（这是「概览不占图号」的根本理由：一旦占用，正文 15 处图号与交叉引用全部位移）。

### 3.5 渲染器改动（`render_figures.py`）

1. 新 builder `svg_overview(spec)`（token 层色，`_tokenize_paint` 走 `var(--ldp-*)`）；
2. `BUILDERS` 注册族名「总览」；
3. `build_output` 支持 `placement: "head"`：插到 **H1 标题行之后、第一个 `## ` 之前**；
4. `render_figure()` 输出 `data-visual-role="overview"` 与 `data-visual-basis="<json>"`；
5. 概览图**不分配 `_number`** ⇒ 无 `id="fig-N"` / `data-figure-number`；
6. 族名/形态说明遵循 v5.2 契约：`type="总览｜四层要点卡版式"` + `data-visual-design="四层要点卡版式"`（V13 双写一致）；
7. 概览图主题走 `theme`（`ldp-theme-*`）而非硬编码，兼顾暗色主题（§2.2 遗留：暗色下 HTML 组件白底）。

### 3.6 生成器与门禁的「单一来源」沿用

- 图注/结论禁用词：复用 `scripts/fig_note_policy.py`（**不新增词表**）；
- 套话判定：复用 `scripts/recap_style_policy.py`（概览文案同样禁「这组要点/便于理解/梳理了原文…」）；
- 阈值常量（要点数上限、字数上限、bbox 容差）集中在 `scripts/overview_gate.py` 顶部，改口径须重新标定。

---

## 四、影响文件清单

### 4.1 技能仓库 `F:\soft\00selfmade\long-doc-processor`

| 动作 | 文件 | 说明 |
|---|---|---|
| 新增 | `scripts/figspec_overview.py` | 概览 spec 生成器（提示词 + 规范化 + basis 逐字回搜 + 重试） |
| 新增 | `scripts/overview_gate.py` | V21 判定与阈值常量 |
| 修改 | `scripts/render_figures.py` | 新 builder + `placement: head` + `data-visual-role/basis` 输出 |
| 修改 | `scripts/check_visual_diversity.py` | 挂 V21；V18 角色豁免（窄）+ 概览唯一性/位置约束 |
| 修改 | `scripts/add_fig_index.py` | 概览无 `data-figure-number` ⇒ 天然不进图表索引（**预期零改动**，实测确认即可） |
| 不改 | `scripts/markdown_to_html.py` | **零改动**（约束 B）；README/文档说明概览由 md 层注入 |
| 修改 | `references/qa-gates.md` | V21 条目 + 概览图元说明 |
| 修改 | `references/规约清单.md` | 新增第 85 条（聚合图元逐项有据）+ 概览角色定义 |
| 修改 | `references/figure-grammar.md` | 「总览」族契约 + 四层结构 + 示例（**示例不得含「口径：」**） |
| 修改 | `references/figure-contract.md` | 概览图的 basis 契约 |
| 修改 | `SKILL.md` | version 5.10.0 → **5.11.0**；脚本表 + 2；门禁 V1–V20 → **V1–V21** |
| 新增 | `tests/test_overview_spec.py` | 生成器：basis 逐字校验、数字漂移拦截、套话/过程话术拦截、数量长度上限 |
| 新增 | `tests/test_overview_gate.py` | V21 正反例；V18 角色豁免正反例；概览唯一性与位置约束 |

### 4.2 测试项目 `G:\study\2026-12-26_三胖_全店布局`

| 动作 | 路径 | 说明 |
|---|---|---|
| 新增 | `tmp/overview_spec_v58.json` | 概览 spec（**中间件落 tmp**，不进 output/） |
| 新增 | `tmp/_v58_overview_gen.py` | 生成器调用脚本（项目侧） |
| 修改 | `tmp/_v57_build.py` → 新增 `tmp/_v58_build.py` | 在「长文渲染」前插 overview 生成步；其余 18 步不变 |
| 产出 | `output/三胖_全店布局_final.html` / `..._cleaned.md` | v58 覆盖前先备份到 `tmp/_bak_v58_before_overview/`（沿用既有备份惯例） |
| 报告 | `tmp/overview_report_v58.md`、`tmp/v58_build_report.md` | 概览生成与门禁报告 |
| 记录 | `tmp/S5_pending_v57.md` | 不动（口径已由方案 A 定稿） |

### 4.3 部署点

- `.tmp_p3/sync_v58.py` 重跑 ⇒ 5 点 `mismatch=none`；新增 2 脚本 + 2 测试文件须同源（sha 一致）。

---

## 五、验收标准（全部实测 + 盘上回读）

1. **门禁全绿**：`_v58_build.py` 18 步 `gate_fail=0`；`check_visual_diversity` 报 **V21: OK**、V18 仍 **OK**（编号图元按文档序连续 1..M、每个至少被正文引用一次；图元总数以盘上回读为准）、V1/V3/V12/V13/V14/V15/V16/V19/V20 全 OK。
2. **回归**：V2/V7–V11/V17 对 15 个原图元**逐字不变**；概览自身 basis 全部逐字命中原文。
3. **pytest**：`python -m pytest tests/ -q` ⇒ **≥ 1085 passed / 0 failed**（基线来自 §AU8，**须盘上回读复核**），新增测试全绿。
4. **逐字节不变**：本轮**不动** `markdown_to_html.py` ⇒ 用同一份 `fig_v58.md` 走改动前后两次 `markdown_to_html.py`，输出**逐字节相同**（基线 = 本轮开工前的工作区状态，含 §8.15 已有的 `RECAP_CSS` 改动）。
5. **Edge 肉眼验收**（用 **Edge**，不用 Chrome）：
   - 加载通道：MCode 浏览器扩展禁 `file://` ⇒ `python -m http.server` 托管 `output/`，开 `http://127.0.0.1:<port>/三胖_全店布局_final.html`（**验收对象仍是同一份文件**）；
   - 明色 + 暗色两态：概览在头部、**位于正文第一段之前**；无文字重叠、无出画布；正文字号 ≥ 13px；暗色下背景可读（必要时用 `ldp-theme-*` 主题 token）；
   - 截图存档 `tmp/overview_edge_check_v58.md`（截图路径 + 结论）。
6. **交付目录**：`output/` 根只有 `<stem>_cleaned.md` / `<stem>_final.html` / `img/`（无 `.json` / `.py` 外溢）。
7. **未入库**：本轮改动全部留在工作区，**等用户逐文件点名后再 commit**（禁 `git add -A` / `git add .`）。

---

## 六、风险与未决

| # | 风险 | 处置 |
|---|---|---|
| R1 | 「提炼」与「逐字溯源」天然冲突（约束 A） | 双层结构：提炼句 + **逐字 basis**；basis 取不到 ⇒ 丢弃该条（宁缺毋滥），不做兜底改写 |
| R2 | V18 豁免开口子开太大 | 豁免仅限 `data-visual-role="overview"`，且强制「全文仅 1 个 + 必须在第一个 `## ` 之前」双约束 |
| R3 | 图号位移连带正文引用 | 概览**不编号** ⇒ 正文 15 图号与交叉引用零变化（已设计规避） |
| R4 | LLM 提炼漂移 / 数字编造 | basis 逐字回搜 + 数字须出现在 basis 内 + V21 判红 + 重试回填 |
| R5 | 概览挤爆版面 | 数量与字数硬上限（§3.1）+ `fig_layout_geom` 预估 + V20 bbox 复检 |
| R6 | 暗色主题下 HTML 组件白底（§AU6 已知限制） | 本次**不修**（独立提案）；但概览图必须用主题 token，Edge 暗色验收时确认可读 |
| R7 | 口径分歧（442.7 万 vs 515 万） | 已由 §8.14 方案 A 定稿 ⇒ 概览数字直接取 442.7 万，**不得引入第三种口径** |
| R8 | 既有未入库改动叠加 | 本轮工作区已有 §AU 的 7+ 文件未入库；入库时须**合并逐文件点名**，不得混入 |
| R9 | 概览内容重复正文 | V15 要求 `fig-insight` 必须是**新判断**（不复述要点卡）；概览结论句与要点卡不得逐字重复（复用 R15 的近重复判定思路） |

**未决（不阻塞开工，按推荐默认执行）**

1. 概览是否也给 recap 短摘要做一套？→ **默认不做**（形态不同，另开提案）。
2. 概览点数取 6 还是 8？→ **默认 6**（版面留白与信息密度平衡；上限仍按 8 写死在门禁）。
3. 概览的图注是否显示？→ **默认显示**「单位：…；时间：…」（V12 需要，且读者有用）。

---

## 七、执行顺序（四棒，每棒可独立验收）

| 棒 | 内容 | 产物 | 验收 |
|---|---|---|---|
| **棒 1** | `figspec_overview.py` + `tests/test_overview_spec.py` | 生成器 + 单测 | 单测绿；对真实 `clean_v57.md` 生成 `overview_spec_v58.json`，basis 100% 逐字命中 |
| **棒 2** | `render_figures.py`（builder + head 注入 + role/basis 属性） | 渲染改动 | 用棒 1 的 spec 渲染，`fig_raw` 头部出现概览图元；V1/V13/V16 OK；V20 OK |
| **棒 3** | `overview_gate.py` + `check_visual_diversity.py`（V21 + V18 豁免）+ 文档（qa-gates / 规约清单 / figure-grammar / figure-contract / SKILL 5.11.0） | 门禁 + 文档 | `tests/test_overview_gate.py` 绿；全量 pytest ≥ 1085/0 |
| **棒 4** | 项目侧 `_v58_build.py` + 全链重跑 + Edge 验收 + handoff | v58 产物 | 18 步 `gate_fail=0`；Edge 明暗两态截图确认；产物目录合规 |

**衔接**：棒 4 的产物验收通过后，写 `handoff-2026-12-28-doc-overview.md`（含完整背景/进度/计划/裁决/证据路径/本轮工具坑），并**逐文件点名**给用户过目后再入库。

---

## 八、本轮已验证 / 推断 / 未验证（口径分离）

**已验证（本轮盘上直读）**

- 全文版渲染链路与 18 步门禁构成（`_v57_build.py` 实读）。
- 图元契约与图注回落链、编号注入条件（`render_figures.py:1932-1997` 实读）。
- V1–V20 逐条判定位置与语义（`check_visual_diversity.py` 实读，含 V18「未编号图元」规则原文）。
- 长文 spec 字段结构（`longfig_spec_v57.json` 实读前 60 行）。
- 正文首部形态与首段内容（`clean_v57.md` 实读前 45 行）。
- 三条硬承诺原文（SKILL.md：溯源红线 / 逐字节不变 / 暗色不改共享 CSS）、交付目录规范、当前版本 v5.10。

**推断（本轮未直接验证，实施时须复核）**

- 概览图元插在 md 的 H1 之后 ⇒ HTML 中位于目录之前还是之后，取决于 `markdown_to_html.py` 的 TOC 插入点（`parts.insert(idx, toc_html)`，**未逐行读证**）⇒ 以 Edge 实测为准，允许「目录 → 概览」，但**概览必须在正文第一段之前**。
- `add_fig_index.py` 按 `data-figure-number` 建索引 ⇒ 概览天然不入索引（已读 NUM_RE，**未跑实测**）。

**未验证（引用前序文档，须盘上回读）**

- `clean_v57.md` 1,926 行 / 121,207 B；`cleaned.md` 146,205 B；`final.html` 196,289 B；`recap.html` 60,833 B。
- pytest 基线 1085 passed / 0 failed（§AU8）。
- 部署点 5 处、SRC 194 文件（§AU8）。
- 长文图元 15 个（`longfig_spec_v57.json` 的 `figures` 数量，本轮只读了前 3 条 ⇒ **未数**）。

---

## 九、接力提示（下一棒起手式）

棒 1 起手：读本文件 §2/§3.2 → 新建 `scripts/figspec_overview.py`（照 `scripts/figspec_long.py` 的提示词-规范化-校验-重试四段式）→ 先写 `tests/test_overview_spec.py` 再写实现 → 用 `G:\study\2026-12-26_三胖_全店布局\tmp\三胖_全店布局_clean_v57.md` 跑真实生成，**basis 100% 逐字命中**才算棒 1 收口。改动全部留工作区，**等用户逐文件点名再入库**。

---

## 十、棒次进度与开放项（实测回读，非计划复述）

### 10.1 棒 1（2026-12-28 完成，**已入库**）

**交付物（全部留工作区，等用户逐文件点名后再入库）**

| 位置 | 文件 | 说明 |
|---|---|---|
| 仓库 | `scripts/figspec_overview.py` | 概览 spec 生成器：提示词 → 规范化 → 校验 → 重试四段式，另加 basis 回填接地与确定性兜底 |
| 仓库 | `tests/test_overview_spec.py` | 24 条单测：basis 逐字 / 数字漂移 / 过程话术 / 套话 / 数量与长度上限 / 接地与丢弃 / 兜底 / 端到端（假 LLM，不联网） |
| 项目 | `tmp/_v58_overview_gen.py` | 项目侧调用脚本：复用既有 `_llm_step.py` 凭据注入；仓库版策略模块优先（棒 1 尚未同步到 5 个部署点） |
| 项目 | `tmp/overview_spec_v58.json` | 真实生成产物（3,539 B） |
| 项目 | `tmp/overview_report_v58.md` | 逐条 basis 逐字命中复核报告（2,121 B） |

**实测数字（盘上回读）**

- 单测：`tests/test_overview_spec.py` ⇒ **24 passed / 0 failed**；全量 `python -m pytest tests/ -q` ⇒ **1109 passed / 0 failed**（基线 1085 ＋ 本轮 24，与计划 §五 的 ≥1085 相符）。
- 真实生成：`tmp/三胖_全店布局_clean_v57.md` ⇒ `tmp/overview_spec_v58.json`；**metrics 4 / items 6 / path 4**；**basis 15/15 逐字命中**（用独立复核脚本重算，不采信生成器自报）；**数字漂移 0**。
- 落盘内容（复核后的最终版）：thesis「经营应围绕利润，用人群资产与货品架构持续转化」；metrics 442.7万人（人群资产）/ 66.8万人（待经营人群）/ 3.5%（盈亏平衡转化）/ 1.6（爆发系数）；items 6 条；path 4 节点；caption「单位：万人、%」。

### 10.2 棒 1 期间的三处裁决（与计划正文有出入，**以本节为准**）

1. **图元标题用「全文要点总览」，不用计划 §3.2 示例的「全文要点速览」** —— `recap_style_policy.CLICHE_PATTERNS` 含「速览」「要点速览」，而计划 §3.6 要求概览文案复用该套话词表 ⇒ 用「速览」会被自己的词表判红。
2. **图注只写单位、不写时间窗** —— LLM 给的 caption 为空；改为**按指标值派生单位**（「单位：万人、%」）。计划 §3.2 示例里的「时间：2026 年 8 月至 10 月」在正文里无出处，不采用（宁可缺时间窗，不造时间窗）。派生动作记入 `warnings`，不静默。
3. **阈值常量暂放 `scripts/figspec_overview.py` 的 `LIMITS`** —— 计划 §3.6 说集中在 `scripts/overview_gate.py`，但该文件属棒 3；棒 1 先在生成器内单点定义，**棒 3 建 `overview_gate.py` 时从这里 import**，避免两份阈值漂移。

### 10.3 开放项（棒 2 / 棒 3 必须先处理）

- **V8 风险（已用证据关闭）**：V8 要求图元的「节点标签 / 边标签 / 步骤标签（≥2 字）」在原文命中（标点与空白归一化后比对，`check_visual_diversity.py` §V8）。概览的 `items[].title`（如「利润增长线」）、`path[].label`（如「核算利润与转化」）是**提炼标签**，不在原文 —— 计划 §3.4 只给了 V18 豁免，没提 V8。**实测结论**：V8 的标签抽取是**族特异**的（只对 时间线 / 账本铭牌 / 分层架构 / 步骤卡 / 交互 等族抽取），「总览」族没有标签抽取集 ⇒ 概览的提炼标题**不进 V8 比对**（棒 2 实测 `audit_figures` 对概览图元**零命中**，其中含 V8）。⇒ **不需要 V8 豁免，也不用改渲染类名**；棒 3 只需按计划执行 V18 的窄豁免。
- **V11 复核**：概览正文里的单位（万人 / % / 次）须在原文出现同种单位 —— 当前产物满足（万人、次、% 均在原文），棒 2 渲染后仍要复检。
- **V15**：`总览` 不在 V12/V15 的量化族名单（实比柱 / 阶梯递进 / 账本铭牌）内 ⇒ 图注不强制口径词；但 **fig-insight 结论段必须非空**（当前 insight 非空 ✓）。
- **棒 2 起步提示**：概览图元必须**不分配 `_number`**（无 `id="fig-N"` / `data-figure-number`），否则正文 15 处图号与交叉引用整体位移。

### 10.4 棒 2（2026-12-28 完成，**已入库**）

**交付物（全部留工作区，等用户逐文件点名后再入库）**

| 位置 | 文件 | 说明 |
|---|---|---|
| 仓库 | `scripts/render_figures.py`（改） | 新增「总览」族（FIG_TYPES / REQUIRED_DATA / BUILDERS）+ `svg_overview` builder + `placement:"head"` 注入 + `data-visual-role` / `data-visual-basis` 属性 + `overview_basis_payload` |
| 仓库 | `tests/test_overview_render.py`（新增） | 11 条单测：四层渲染 / 零硬编码色 / role+basis 属性 / 不占图号 / V1·V13·V16·V20 / 头部落位 / 正文图号零位移 / 正文逐字不变 |
| 仓库 | `tests/test_figure_p3_families.py`（改） | 族数守卫 24 → 25（新增「总览」族） |
| 项目 | `tmp/fig_raw_v58.md` | 用棒 1 的 spec 渲染的真实产物 |
| 项目 | `tmp/fig_raw_v58.html` | md→html 透传验证产物（约束 B） |

**实测数字（盘上回读）**

- 单测：`tests/test_overview_render.py` ⇒ **11 passed / 0 failed**；全量 `python -m pytest tests/ -q` ⇒ **1120 passed / 0 failed**（1109 ＋ 11，与 §五 的 ≥1085 相符）。
- 真实渲染：`render_figures.py --spec overview_spec_v58.json --replace --number-figures` ⇒ **figures=1 rejected=0**；图元落在 **H1 行之后、第一个 `## ` 之前**（H1=5 / 图元=6 / `##`=8）；图元块**单行**（7,323 字符）⇒ md→html **逐字透传**（HTML 里 `h1 < figure < h2`，未被转义成文本）⇒ **约束 B 成立**。
- 门禁：`audit_figures`（V1/V2/V3/V7/V11/V12/V13/V14/V15/V16/V17/V19）**零命中**；**V20 OK**（无出画布、无重叠）；`data-visual-basis` 15 条**全部逐字命中原文**；概览图元**未分配图号**（无 `id="fig-N"` / `data-figure-number`）⇒ 正文 15 图号与交叉引用**零位移**。
- **长文渲染逐字节不变（硬承诺）**：把 `HEAD:scripts/render_figures.py`（棒 2 前的版本，棒 2 前该文件无未入库改动）与当前工作区版本各跑一次 `render_figures.py --spec longfig_spec_v57.json --replace --number-figures` ⇒ 两份产物**均 145,530 B，逐字节相同**（各 16 个图元）⇒ 本轮渲染器改动**对既有 15+ 个正文图元零影响**。
- **数字订正**：长文图元**实际是 16 个**（`longfig_spec_v57.json` 的 `figures` 长度，跨 13 个族：关系机制 / 分层架构 / 分支卡 / 卡片矩阵 / 叙事块 / 多栏裁定 / 对照 / 并置对比 / 情境卡 / 步骤卡 / 流程 / 账本铭牌 / 配速条），本节前文沿用计划 §八 的「15 个」（当时标注「未数」）——**以 16 为准**（棒 3 / 棒 4 的「图元总数」口径同样按 16）。

**棒 2 期间的三处裁决**

1. **「总览」族不进 `SHAPE_VARIANTS`** ⇒ `resolve_variant` 落到 `"custom"`（只多一层 `fig-v-custom` 包裹，无样式影响）；形态说明仍是「总览｜四层要点卡版式」，`data-visual-design` 双写一致（V13 ✓）。
2. **`data-visual-basis` 序列化的是「每条的可见文字 + 逐字依据」**（不只 basis）—— 否则 V21 无法判「数字漂移」（数字在可见文字里，依据在 basis 里）。
3. **概览的 data 契约从**顶层** `thesis / metrics / items / path` 收拢进 `data`**（`_build_specs` 兜底）⇒ 其余族的 data 用法**零变化**（`data` 非空时原样透传）。

**棒 3 起步提示**

- `overview_gate.py` 建好后，阈值**从 `scripts/figspec_overview.py` 的 `LIMITS` import**（不要另立一份）；V21 读 `data-visual-basis`（JSON），比对源文 `--source`。
- V18 的角色豁免按计划 §3.4 执行：豁免仅限 `data-visual-role="overview"`，且强制「全文仅 1 个 ＋ 必须在第一个 `## ` 之前」双约束。
- `add_fig_index.py` 预期**零改动**（概览无 `data-figure-number` ⇒ 天然不入图表索引）—— 棒 4 实测确认即可。

### 10.5 棒 3（2026-12-28 完成，**已入库**）

**交付物（全部留工作区，等用户逐文件点名后再入库）**

| 位置 | 文件 | 说明 |
|---|---|---|
| 仓库 | `scripts/overview_gate.py`（新增） | V21 判定库：`audit_overview_figure()`（basis 存在/逐字/换行、数字漂移、条目数区间、caption/insight 过程话术）+ `audit_overview_placement()`（概览唯一 + 必须在首个 `##` 之前）+ `overview_summary()`；阈值 **import** `figspec_overview.LIMITS` |
| 仓库 | `scripts/check_visual_diversity.py`（改） | 挂载 V21（`audit_figures` 内）；V18 窄豁免（`audit_figure_refs` 内，概览图不算「未编号图元」）；报告段标题 `## 图元错误清单（V7–V17）` → `（V7–V21）`；`V7–V17 figure fidelity` → `V7–V21`；`main()` 增概览汇总行 |
| 仓库 | `tests/test_overview_gate.py`（新增） | 20 条单测：V21 各判红路径 + 阈值单一来源 + 概览唯一/落位 + V18 豁免（概览豁免 / 其他未编号图仍判红 / 落位违规在 V18 段报出） |
| 仓库 | `tests/test_figure_depth_gates.py`（改） | 报告段标题断言改 `V7–V21`，**同时保留** `V7–V12` 与 `V7–V17` 两个旧锚点断言（旧脚本 / 旧文档按旧串定位） |
| 仓库 | `SKILL.md`（改） | `version: 5.11.0` + 标题 `# long-doc-processor v5.11` + v5.11 变更块 5 条 + 脚本表增 3 行（`render_figures.py` v5.11 / `figspec_overview.py` / `overview_gate.py`）+ `check_visual_diversity.py` 行 **V1–V20 → V1–V21** |
| 仓库 | `references/qa-gates.md`（改） | Phase 3 图元质量标题补「v5.11 补 V21」；20 → 21 项；`V1–V20` → `V1–V21`；V18 窄豁免说明；V21 条目；迁移原则与 bash 注释补 V21 |
| 仓库 | `references/规约清单.md`（改） | 索引加第 85/86 行；校验入口注释改 `V1–V21`；文末新增「## v5.11 新增规约详细定义」：**85 VISUAL-OVERVIEW-PER-ITEM-BASIS** / **86 VISUAL-OVERVIEW-ROLE-PLACEMENT** |
| 仓库 | `references/figure-grammar.md`（改） | 新增 **§19「总览」族契约**（定位与落位 / 四层数据契约 / basis 溯源层 V21 / 示例 / 禁用场景与反例）；§18.4 门禁落点表补 V19 / V20 / V21 三行；页首 **24 族 → 25 族**；尾部旧引用 `V7–V17` → `V7–V21` |
| 仓库 | `references/figure-contract.md`（改） | §2.1 改 25 族并增「总览」行（必填键 + 最小规模）；§1 补 `role`/`placement`/四层字段；§3 字段准则增 `role`/`placement` 行；§5 自检 16 → **17 条**；§6 门禁表增 V21 行；新增 **§7「概览图的 basis 契约」** |

**实测数字（盘上回读）**

- 单测：概览三组 `tests/test_overview_spec.py` + `tests/test_overview_render.py` + `tests/test_overview_gate.py` ⇒ **55 passed / 0 failed**（24 + 11 + 20）。
- 全量：`python -m pytest tests/ -q` ⇒ **1140 passed / 0 failed**（1120 ＋ 20；与 §五 的 ≥1085 相符）。
- **真实产物复检（棒 2 的 `tmp/fig_raw_v58.html` ＋ 源文 `clean_v57.md`）**：`check_visual_diversity.py` ⇒ **RC=1**，其中
  `[OK] V1 / V2 / V3 / V5 / V7–V21 figure fidelity / V19 / V20 / V21 overview per-item evidence（1 overview figure(s) checked）`，
  **V21 在真实 HTML 上通过**；唯一 FAIL 是 `V4: single visual type exceeds 60%: 总览=1/1` ——
  该 HTML 只含概览一张图（孤立的概览页），全文交付物里概览 1 张 / 正文 16 张 ⇒ 占比 ≈5.9%，不会触发 V4。
  ⇒ **V4 对「只放概览的孤立页」天然判红，是预期行为，不是缺陷。**
- 同一次运行里 `V18 figure refs: SKIPPED (no numbered figures)`（该页无编号图元）；**混编场景（有 16 个编号正文图 + 1 个不编号概览图）由单测覆盖**（`test_overview_is_exempt_from_unnumbered_figure_rule` / `test_other_unnumbered_figure_is_still_red`），棒 4 在真实全文 HTML 上再复检一次。

**棒 3 期间的三处裁决**

1. **阈值单一来源落在生成器侧** —— `LIMITS` 留在 `scripts/figspec_overview.py`，`scripts/overview_gate.py` 用 `from figspec_overview import LIMITS` 取用（计划 §3.6 写的是「集中在 `overview_gate`」——**以本节为准**）；目的是两份阈值永不漂移，单测 `test_thresholds_come_from_generator_single_source` 守住。
2. **报告段标题扩到 V7–V21，但保留旧锚点串** —— 报告段标题改 `## 图元错误清单（V7–V21）`，同时在正文与测试里**保留** `V7–V12` / `V7–V17` 两个旧字符串锚点，避免旧脚本 / 旧文档按旧串定位时失效。
3. **不需要 V8 豁免** —— 沿用 §10.3 已用证据关闭的结论（V8 标签抽取是族特异，「总览」族不在抽取集内）。

**棒 3 未验证项（棒 4 必须补）**

- 真实**全文** HTML（概览 1 张 + 正文 16 张）上的 **V18 混编豁免**实测（棒 3 只到单测级）。
- 真实全文 HTML 上的 **V4 类型占比**（概览计入后仍 <60%）。
- Edge 明暗两态肉眼验收（渲染观感、图注/结论段排版、头部注入位置观感）。
- 5 个部署点同步（新增 `scripts/figspec_overview.py` / `scripts/overview_gate.py` + 2 个新测试文件 + 改动的 `render_figures.py` / `check_visual_diversity.py` / 4 份文档 / SKILL.md ⇒ **sha 一致**）。
- 项目侧 `_v58_build.py` 全链重跑（棒 1 spec → 棒 2 渲染 → 棒 3 门禁 → md→html）⇒ 交付目录三选一规范复核。

**棒 4 起步提示**

- 先做项目侧全链重跑并用**新门禁**复检（`check_visual_diversity.py` V1–V21），再开浏览器做明暗两态肉眼验收（用 **Edge**，不用 Chrome）。
- 同步部署点时**逐文件比对 sha256**，新增文件必须与仓库版本字节一致；不要用 `git add -A` / `git add .`。
- 棒 4 收口前写 `docs/handoff-*.md`（含已验证 / 推断 / 未验证三段口径分离），并给出下一棒一句话 prompt（写在回答正文，不另建文件）。

### 10.6 棒 4 · 第一段（2026-12-28 完成：全链重跑 + V21 门禁实测，**已入库**）

**交付物（全部留工作区，等用户逐文件点名后再入库）**

| 位置 | 文件 | 说明 |
|---|---|---|
| 项目 | `tmp/_v58_build.py`（新增） | v58 全链构建脚本：合成契约 → 渲染 → 索引 → 交付 → md→html → 全套门禁 → 与 v57 逐行差异 + 图号序列比对 |
| 项目 | `tmp/longfig_spec_v58.json`（新增） | 合并契约 = 正文 16 图元 + 概览 1 图元（概览置末尾，见下） |
| 项目 | `tmp/_bak_v57_before_v58/`（新增） | v57 交付物 + 棒 1 概览 spec 的备份 |
| 项目 | `tmp/v58_build_report.md` / `tmp/v58_evidence.md` / `tmp/visual_report_v58.md` | 全链报告 / 落位与图号证据 / V1–V21 明细 |
| 仓库 | `scripts/add_fig_index.py`（改） | **bug 修复**：spec 标题回落只补「文档里已存在」的编号图元，不再凭空引入图号 |
| 仓库 | `tests/test_add_fig_index.py`（改） | 新增 1 条判别性回归测试（spec 多出的不占图号图元 ⇒ 不得造出悬空「图N」） |

**实测数字（盘上回读）**

- **生成重跑**：`python _v58_overview_gen.py` ⇒ metrics 4 / items 6 / path 4、**basis 15/15 逐字命中**、warnings 1（图注按指标单位派生）。
  **LLM 非确定性**：重跑结果与棒 1 的 spec **内容不同**（论点/指标顺序/要点措辞/路径节点全变），但结构与质量门槛一致 ⇒ 棒 1 的「basis 逐字命中」不是一次性侥幸。
- **全链**：`python _v58_build.py` ⇒ **gate_fail = 0**（15 个步骤全 rc=0）。
- **V1–V21 明细**：`V1 17/17`、`V2 17/17`、`V3 17/17`、`V4 OK（总览=1，叙事块=4，其余各 1）`、`V5 17 unique`、
  `V7–V21 figure fidelity OK (17/17)`、**`V18 figure refs: OK (16/17 numbered, 16 refs)`**、
  `V19 OK`、`V20 OK (17 figures, no overflow/overlap)`、**`V21 overview per-item evidence: 1 overview figure(s) checked`**、结论 `PASS 全部通过`。
- **棒 3 的未验证项已闭合**：V18 混编场景（16 个编号正文图 + 1 个不编号概览图）**实测通过**（16/17 numbered，豁免只对概览生效）；V4 占比 **总览 1/17 ≈ 5.9%**，不触发 60% 红线。
- **落位**（`tmp/v58_evidence.md`）：`h1(31892) < 概览 figure(32202) < 首个 h2(39261)` ⇒ **True**；概览 figure **无 `id="fig-N"`、无 `data-figure-number`**；全文档编号图元 **16 个、序列 1..16 连续**；正文 `a.fig-ref` 交叉引用 **16 处**；图表索引 **16 条、最大图号 16**；概览 SVG **25 个文本节点**（7,303 B），含图注（`fig-note`）与结论段（`fig-insight`）。
- **与 v57 的逐行差异**：`added=1 / removed=0`（**只多了概览图元那一行**，正文一行未改）；图号序列 v57 与 v58 **完全相同**。
- **仓库全量回归**：`python -m pytest tests/ -q` ⇒ **1141 passed / 0 failed**（1140 ＋ 新增 1 条回归测试）。

**棒 4 第一段发现并修复的 bug（`add_fig_index.py`，真缺陷）**

- **现象**：首跑全链时 **V18 判红**：`正文出现未编号的图号（悬空引用）：图17`。
- **根因**：`add_fig_index.run()` 的 spec 标题回落按 **spec 序号**映射标题。合并契约里概览图排在**末尾**（第 17 项），
  但它**不占图号**，于是回落逻辑把它当成「图17」写进索引章 ⇒ 索引章多出一行「图17　全文要点总览」⇒ 正文引用不到 ⇒ V18 判红。
- **修法**：回落只补**文档里已存在**的编号图元（`if n in titles and not titles.get(n)`）⇒ 索引章**只收录真实存在的编号图元**，
  不再凭空造号。既有测试 `test_spec_fills_missing_title`（补已有图元缺标题）**仍通过**；新增 1 条判别性测试守住本 bug。
- **代价**：**无**（不改输出格式、不改既有行为；仅少造不存在的图号）。**部署点同步时必须带上这个文件。**

**棒 4 剩余任务（本段未做）**

- Edge **明暗两态肉眼验收**（概览图观感、图注/结论段排版、头部位置观感、跨主题配色）。
- **5 个部署点同步**（D-claude / E-claude / C-claude / mcode / workbuddy）：新增 `figspec_overview.py` / `overview_gate.py` /
  `add_fig_index.py` 改动 + 2 个新测试文件 + `render_figures.py` / `check_visual_diversity.py` / 4 份文档 / SKILL.md ⇒ **逐文件 sha256 一致**。
- `docs/handoff-*.md` 收口（含已验证 / 推断 / 未验证三段口径分离）+ 接力 prompt。

### 10.7 棒 4 · 第二段（2026-12-28 完成：Edge 明暗两态肉眼验收，**已入库**）

**验收记录**：`G:\study\2026-12-26_三胖_全店布局\tmp\v58_edge_acceptance.md`（问题清单全文）
**截图**（项目 `tmp/`）：`v58_edge_light.png`（明态）、`v58_edge_forced_dark.png`（浏览器强制暗态）、`v58_edge_dark_body*.png`（暗态正文区裁剪）
**浏览器**：Microsoft Edge（用户本机 Edge 扩展 + 无头 Edge `--headless=new`）；**未用 Chrome**。
**取页方式**：本地静态服务 `http://127.0.0.1:8765/`（扩展禁 `file://`），验收后已关。

**已验证（截图/实测支撑）**

1. **明态通过**：概览四层（L1 结论条 / L2 4 张数字卡 / L3 6 张要点卡 2×3 / L4 4 步路径链）齐全；留白均匀、无重叠、无出画布、无截断；落位 = H1 之后、第一个 `##` 之前；结论段 + 图注「单位：万人、%」顺序与其它族一致。
2. **P1 缺陷已修**：概览图被套通用兜底变体 `fig-v-custom`（CSS 带**虚线强调边 + 11px 左缩进**）⇒ 头部信息图左侧多出一条贯穿全高的竖虚线。
   - 棒 2 §10.6 记的「只多一层 `fig-v-custom` 包裹，**无样式影响**」与实测**不符**（此处订正）。
   - 修法：新增 `NO_VARIANT_FAMILIES = {"总览"}`（该族有专属 builder，版式差异已由 builder 提供）⇒ 不套通用变体包裹层、不输出 `data-visual-variant`；只命中「总览」族，其它族不变。
   - 证据：修复后重建全链 ⇒ 与 v57 逐行差异仍 `added=1 / removed=0`、图号序列 16→16 完全相同 ⇒ **正文 16 图元零影响**；全量回归 **1143 passed / 0 failed**（+2 条新测试：总览无包裹层 / 其它族仍走变体）。
3. **P2 既有缺陷（待决）**：全文页**没有暗色主题**（无 `prefers-color-scheme`、无明暗开关 —— 实测 `hasDarkMedia=false`、`hasThemeToggle=false`）。浏览器**强制暗色**下：HTML 结构元素被正确反色（结论段底 `rgb(32,29,19)` / 字 `rgb(205,217,230)`），**内联 SVG 族图元不反色** ⇒ 概览在深色页面上是**刺眼白块**。
   - 影响面（实测）：本文 17 图元里内联 SVG 族只有 **3 个**（总览 / 流程 / 关系机制），其余 14 个是 HTML 结构族 ⇒ SVG 族不反色是**既有问题**，概览只是新增第 3 个。
   - **推断**（同机制，未逐图截到 SVG 族正文图元）：流程 / 关系机制同样保持亮色。
   - 修法两条路都**越出本轮范围**：① 页面级暗色 token 层 ⇒ 改 `markdown_to_html.py`，**触碰约束 B**（长文 `_final.html` 逐字节不变）；② SVG 族改 HTML 结构 ⇒ 大改渲染器。⇒ **只记录，不擅自动手**，待裁决。
4. **P3 文档不实已改**：`SKILL.md` v5.11 变更块与 `references/figure-grammar.md` §19.1 原写「暗色主题自适应」，被上述实测证伪 ⇒ 改为「颜色只走 `--ldp-*` token ⇒ **页面一旦提供暗色 token 层即可自适应**；⚠ 当前全文页没有暗色层」。

**观察项（非缺陷，不改）**

- **P4**：概览图**没有可见标题**（「全文要点总览」只在 `data-visual-title` 属性里，供图表索引用）—— 全 25 族通例，非本次新增；若产品希望头部图有名字需单独决策。
- **P5**：只验了 1190px 宽视口，窄屏（<768px）**未验证**。

**棒 4 剩余任务（现状）**

- ☑ **5 个部署点同步**（D-claude / E-claude / C-claude / mcode / workbuddy）：本轮新增改动需同源且 **sha256 一致** ——
  `scripts/figspec_overview.py`（新）、`scripts/overview_gate.py`（新）、`scripts/add_fig_index.py`（改：凭空图号 bug 修复）、
  `scripts/render_figures.py`（改：总览族 + `NO_VARIANT_FAMILIES`）、`scripts/check_visual_diversity.py`（改：V21 + V18 窄豁免）、
  `tests/test_overview_spec.py` / `tests/test_overview_render.py` / `tests/test_overview_gate.py`（新）、
  `tests/test_add_fig_index.py` / `tests/test_figure_depth_gates.py` / `tests/test_figure_p3_families.py`（改）、
  `SKILL.md` + `references/qa-gates.md` / `references/规约清单.md` / `references/figure-grammar.md` / `references/figure-contract.md`（改）。
- ⬜ **P2 裁决**：暗色主题要不要做、做哪条路 —— **裁决材料已备好**（二选一 + 推荐 + 代价），见 `docs/handoff-2026-12-28-doc-overview-infographic.md` §5；等用户拍板（① 触碰约束 B / Gotchas v4.31）。
- ☑ `docs/handoff-*.md` 收口 + 接力 prompt。

### 10.8 棒 4 · 第三段（2026-12-28 完成：5 部署点同步 + 收口，**已入库**）

**5 部署点同步（逐文件 sha256）**

- 同步脚本 `.tmp_p3/sync_v58_final.py`（新增，未入库）：口径 = **只同步本轮 16 个文件**，其它仓库差异只报告、不复制。
- 实测（盘上回读）：5 点复制后 `round_sha_mismatch=none`、`fail=0`、退出码 0 ⇒ **16 文件 × 5 点 sha256 完全一致**。
  各点复制量：D-claude 16 / E-claude 16 / **C-claude 0（复制前已同源）** / mcode 16 / workbuddy 16。
- **mcode 另有 54 个本轮范围外的仓库文件与其不同**（多为 `references/*.md`，属未入库批次）⇒ **未复制、未改**，另议。
- 全量回归（本轮实跑）：`python -m pytest tests/ -q` ⇒ **1143 passed / 8 warnings / 10 subtests passed / 62.98s**，退出码 0。

**P2 裁决材料（已备好，等拍板）**

- 结构性事实（本轮读盘）：`--ldp-*` token 定义在 `scripts/markdown_to_html.py:230` 的 `:root`（约 30 个亮值）；`svg_overview()` 以 `fill="var(--ldp-*)"` 内联上色 ⇒ **页面一旦提供暗色 token，3 个 SVG 族自动跟随，渲染器零改动**；`scripts/` 内**无任何 `prefers-color-scheme`**；recap 页暗色是 `RECAP_CSS` 的 `#rc-theme` **手动开关**（作用域 `body.recap`），**全文页没有**。
- 两条路（① 页面级暗色 token 层 / ② SVG 族改 HTML 结构）的代价与推荐 ⇒ 见 `docs/handoff-2026-12-28-doc-overview-infographic.md` §5。**推荐 ①**，前置是用户解除约束 B 与 SKILL.md Gotchas v4.31「暗色模式别改共享 CSS」两条现行规定。

**收口**：`docs/handoff-2026-12-28-doc-overview-infographic.md`（含已验证 / 推断 / 未验证三段口径分离 + P2 二选一建议 + 本轮工具坑）。

**剩余任务**

- ⬜ **P2 裁决**（等用户拍板，见 handoff §5）
- ⬜ **全部改动入库**（等用户逐文件点名；禁 `git add -A` / `git add .`）
- ⬜ mcode 部署点 54 个范围外文件差异（另议）

### 10.9 暗色① 实施（2026-12-28 完成：页面级暗色 token 层 + V22 门禁 + 三态验收，**已入库**）

**用户拍板**：2026-12-28「走①页面级暗色 token 层」⇒ 同时**解除**约束 B 与 SKILL.md Gotchas v4.31「暗色模式别改共享 CSS」两条现行规定（授权来源已写进 SKILL.md v5.12 变更块）。

**代码改动（8 个文件）**

- `scripts/markdown_to_html.py`：共享 CSS 新增 `@media (prefers-color-scheme: dark)` 暗色层（34 个 `--ldp-*` + 9 个 `--fig-*` 暗色取值 + 页面骨架 + 11 条 `.fig-inter-*` 交互族 + 3 处 SVG 写死填色覆盖）；暗色 token 规则选择器 = `body:not(.recap), body:not(.recap) figure[class*="ldp-theme-"]`（源序晚于主题预设）；装配处新增 `meta_color_scheme`（长文页输出 `color-scheme: light dark`，**recap 页不加**）。**亮色 CSS 一行未改。**
- `scripts/dark_token_gate.py`（**新**）：V22 四判（声明两态 / 作用域隔离 + 源序 / 暗色 token 集合与亮色 `:root` 完全一致 / 亮色硬编码色选择器逐条覆盖），含 CLI。
- `scripts/check_visual_diversity.py`：挂 V22（文档级末尾）；无 `<style>` 的 .md 输入自动 SKIPPED。
- `tests/test_dark_tokens.py`（**新**，17 例）。
- `SKILL.md`（5.11.0 → **5.12.0**，含授权记录）、`references/qa-gates.md`（Phase 3 → · 22 项）、`references/figure-grammar.md` §19.1、`references/规约清单.md` §87 PAGE-DARK-TOKEN-LAYER（V22）。

**实测（盘上回读）**

- V22 门禁（独立 CLI 跑交付物）：`# V22 暗色层门禁报告 · 三胖_全店布局_final.html /  / V22 dark token layer: OK (43 tokens, 26 hardcoded selectors covered) /  / ## 结论 / PASS：暗色层齐套、作用域隔离到长文页、硬编码色全覆盖。`，rc=0。
- 全量回归：`python -m pytest tests/ -q` ⇒ **1160 passed / 8 warnings / 10 subtests passed / 58.84s**（棒 4 的 1143 ⇒ +17），退出码 0。
- 项目侧全链 `python _v58_build.py` ⇒ `gate_fail=0`（17 步全 rc=0）；`[diff] added=1 removed=0 overview_lines=1`；`[nums] v57=16 v58=16 identical=True` ⇒ **正文 16 图元零影响**。
- 交付物新基线：`_final.html` 210,138 B / sha `86b2da8c6059e477`；`_recap.html` 65,764 B / sha `bbb8ea1df34483d9`（暗色前 60,833 B ⇒ 暗色 CSS 增 +4,931 B）；`_cleaned.md` 155,075 B / sha `30c527c3a699433e`。
- Edge 三态（无头、`file://`、1200×1500）：亮态 129,019 B / OS 暗色 129,647 B / 强制暗色 129,647 B，**强制暗色与 OS 暗色整图 sha 相同**（`8d92e1613f5f0414`）⇒ 页面自带暗色层生效；像素：亮态 body (255,255,255)、内容区 (247,249,252)｜暗态 body (20,24,31)=#14181f、内容区 (23,28,36)=#171c24。
- 5 部署点同步：白名单 16 → **19 个文件**（新增 `scripts/markdown_to_html.py`、`scripts/dark_token_gate.py`、`tests/test_dark_tokens.py`）⇒ 复制后盘上回读 sha256 ⇒ `round_sha_mismatch=none`、`fail=0` ⇒ **19 文件 × 5 点 sha256 完全一致**。各点复制量：D-claude 8 / E-claude 8 / C-claude 0（复制前已同源）/ mcode 8 / workbuddy 8；范围外差异仍为 mcode 54 个（另议）。

**过程修的两个问题**

1. V22 首轮报出 3 个未覆盖选择器（`.fig-conf-sink-label` / `.fig-hub-core-label` / `.fig-path-item.node .fig-path-node`）⇒ 在**暗色块**内补 3 条覆盖（**未改亮色 CSS**）。
2. 首轮全链 2 个门禁红（`summary schema` rc=1、`visual recap` rc=1）⇒ 根因是 recap 交付物停在暗色层之前的旧文件，V22 判「CSS 里没有 color-scheme」⇒ 用 `markdown_to_html.py --recap` 重生成（非 CSS 部分与旧文件逐字一致）后覆盖 ⇒ 全链 `gate_fail=0`。

**剩余任务**

- ⬜ **全部改动入库**（等用户逐文件点名；禁 `git add -A` / `git add .`）
- ⬜ mcode 部署点 54 个范围外文件差异（另议）
- ⬜ 窄屏（<768px）暗态验收未做

### 10.10 棒 5（2026-12-28 完成：窄屏验收闭合 P5 + 台账订正；**已入库 e8a5bc6**）

**本棒范围**：只做验收与记录 —— 闭合 handoff §4.3 第 1 条 / §6 第 5 条留下的**窄屏（<768px）未验**。**未改任何交付物、任何仓库代码/文档**（除本节与 handoff §9、验收记录 §五三处文字）。

**实测数字（盘上回读）**

| 视口 | client / scroll | 横向溢出 | 图元盒宽 | SVG 渲染宽 | 缩放(/900) | 文字有效高 |
|---|---|---|---|---|---|---|
| 375 | 360 / 360 | 无 | 328 | 291 | 0.32× | 8px |
| 420 | 405 / 405 | 无 | 373 | 336 | 0.37× | 9px |
| 510 | 510 / 510 | 无 | 478 | 441 | 0.49× | 约 9px |
| 768 | 753 / 753 | 无 | 721 | 684 | 0.76× | 19px |

- **无横向溢出、无裁切**：顶层夹具（交付物副本注入测量脚本，交付物本身不动）读得 `inner=510 client=510 scroll=510 h_overflow=false`、`svgW=441 svgR=475`、`viewBox=0 0 900 527`、`bboxW=840`、`contentRight=461 overSvg=-15`、`clipAncestors=`（无祖先设 `overflow:hidden`）。
- **真限制**：概览 SVG 固定 `viewBox` 等比缩放，`font-size:19px` × 缩放 ⇒ 375px 视口约 **6.1px**、420px 约 **7.1px**、768px 约 **14.4px** ⇒ **≤768px 视口下概览图不可读**（既有设计限制，非本轮回归）。
- **取景假象（已澄清）**：`--window-size=420` 时页面 `innerWidth` 实为 **510**（Windows 最小窗口宽钳位），画布仍按 420 输出 ⇒ 右侧约 90px 被取景裁掉 ⇒ 早前截图里「数字卡被切」不是页面问题；768px 批次四卡完整。

**工具坑（本棒新增）**

1. **Edge 无头窄窗口会被钳到约 510px**（Windows 最小窗口宽），但截图画布仍按 `--window-size` 的请求值输出 ⇒ 取景与布局视口不一致，看起来像「内容被裁」。**量窄屏不要靠 `--window-size` 截图**，改用同源 iframe 真视口探针。
2. 本机 Edge 的 `--dump-dom` **不输出任何内容**（`edge_out_len=0`）⇒ 拿 JS 读数改走「打印成 PDF 再抽文本」（`--print-to-pdf`，注意打印媒体宽度 ≠ 视口宽度）或「注入脚本 + 截图 1:1 读大字号结论行」。

**剩余任务（本棒后）**

- ✅ **全部改动已入库**（2026-12-28，用户逐文件点名授权）：21 个文件本地提交 = **`e8a5bc6`**；入库前全量回归 1160 passed；（棒 5 收口时未推送 ⇒ 已随棒 7 一并推送 `origin/main`）。
- ⬜ **窄屏可读性修法三选一**（CSS-only 横向滚动 / 堆叠版式 / 维持现状）—— 产品决策
- ⬜ mcode 部署点 54 个范围外文件差异（另议）

### 10.11 棒 6（2026-12-28 完成：窄屏可读性修法① CSS-only 横向滚动 + 窄屏守卫 + 部署点同步；**已入库 526356b**）

**本棒范围**：把 §10.10 末尾「窄屏可读性修法三选一」的**选项①**（CSS-only 窄屏横向滚动）落地 ——
改 `scripts/markdown_to_html.py` 共享 CSS → 重新基线交付物 → 重跑 17 步门禁 → 重新同步 5 部署点 → 落台账。
**未改渲染器逻辑、未改任何图元内容、未引入 JS、未引入新依赖。**

**改了什么（仓库 2 个文件）**

1. `scripts/markdown_to_html.py` 共享 CSS 新增一个窄屏块（置于既有 `@media (max-width: 560px)` 块之后）：

```css
@media screen and (max-width: 768px) {
  body:not(.recap) .fig-v-custom { overflow-x: auto; }
  body:not(.recap) .figbox[data-visual-role="overview"] { overflow-x: auto; }
  body:not(.recap) .figbox .figsvg { min-width: 900px; }
  body:not(.recap) .figbox[data-visual-role="overview"] .figsvg { min-width: 900px; }
}
```

2. `tests/test_narrow_figures.py`（**新增**，6 例静态守卫）：窄屏查询存在且 screen-only / 概览 900 /
   通用下限 900 / 规则全部限定 `body:not(.recap)` / 横向滚动只出现在窄屏块内 / 窄屏块无脚本。

**实测数字（盘上回读 · Edge 无头 + 同源 iframe 真视口探针，5 行读数）**

| 视口 | 页面横向溢出 | 越界元素 | 概览 900×527 渲染宽 / 有效字号 | 648×140 族 | 900×190 族 |
|---|---|---|---|---|---|
| 375 | **0**（360/360） | 0 | 900×527 / **13px** | 900×194 / 20.8px | 900×190 / **12px** |
| 420 | **0**（405/405） | 0 | 900×527 / **13px** | 900×194 / 20.8px | 900×190 / **12px** |
| 768 | **0**（753/753） | 0 | 900×527 / **13px** | 900×194 / 20.8px | 900×190 / **12px** |
| 800（宽屏对照） | 0（785/785） | 0 | 715.81×419.14 / 10.3px | 701.63 / 16.2px | 701.63 / 9.4px |
| recap@375 | 0（360/360） | 0 | recap 不受新规则影响（全部 `overflowX=visible`） | — | 276.63 / 4.8px |

- **修复前 → 修复后**（375px 视口）：概览图最小有效字号 **5.4px → 13px**；900×190 族 **5.0px → 12px**；
  648×140 族 8.7px → **20.8px**（下限 900 把它放大到 1.389×）。
- **宽屏 800px 完全未变**（`narrowMQ=False`、`overflowX=visible`、`minWidth=0px`）⇒ 宽屏渲染路径零改动。
- **recap 页零改动**（`<body class="recap">` ⇒ `body:not(.recap)` 不命中）⇒ recap 交付物 sha256 与棒 5 基线完全相同。

**门禁与同步（盘上回读）**

- 项目侧全链 `python _v58_build.py` ⇒ **17 步全 rc=0、`gate_fail=0`**；
  `[diff] added=1 removed=0 overview_lines=1`；`[nums] v57=16 v58=16 identical=True` ⇒ **正文 16 图元零位移**。
- 5 部署点同步：白名单 19 → **20 个文件**（新增 `tests/test_narrow_figures.py`）⇒ `round_sha_mismatch=none`、
  `fail=0` ⇒ **20 文件 × 5 点 sha256 完全一致**（首轮每点复制 2 个；SKILL.md 升 v5.13 后再同步一轮，每点 1 个
  ⇒ 累计 D-claude 3 / E-claude 3 / C-claude 0 / mcode 3 / workbuddy 3）；范围外差异仍 mcode 54 个（另议）。
- 仓库全量回归：**1166 passed / 8 warnings / 10 subtests passed**（rc=0）。
- 交付物新基线（盘上回读）：`_final.html` **211,088 B** / sha `9043d1e5fb3e96f…`（前基线 210,138 B，+950 = 窄屏 CSS）；
  `_recap.html` **65,764 B** / sha `bbb8ea1df34483d9…`（与前基线**逐字节相同**）；
  `_cleaned.md` **155,075 B** / sha `30c527c3a699433e…`（与前基线相同 ⇒ 正文未动）。

**决策与取舍（本棒裁决）**

1. **修法①**：CSS-only 横向滚动（不动渲染器）—— 用户已授权「需选方向时不回问，自动采用推荐方案」。
2. **通用下限 = 900px**（= 最宽图元固有宽）⇒ 任何图元 SVG 都不被缩小；初版 640px 实测把 900×190 族
   压到 0.711×（8.5px）⇒ **过程自修为 900px**（1.0×、12px），未回问（根因明确 + 代价可逆 + 有守卫兜底）。
3. **三重作用域收口**：`body:not(.recap)`（recap 手动开关机制不动）+ `screen` 媒体查询（打印不受影响）+
   显式选择器（不用 `:has()`，避免误伤含 `.fig-inter-*` 弹层的图元）。
4. **已知取舍**：648×140 族窄屏被放大到 1.389×（文字 20.8px，略大于正文）；窄屏下 `.fig-insight` /
   `figcaption` 随容器横向滚动（未加 sticky，避免遮挡图面）。
5. **不扩大范围**：recap 页窄屏仍不可读（3.7–4.8px），修它要动 recap 侧作用域 ⇒ 另记待办，不在本棒动手。

**剩余任务**

- ✅ **本棒 5 个仓库文件已入库**（2026-12-28 用户逐文件点名授权）：本地提交 **`526356b`**
  （5 files changed, 287 insertions(+), 7 deletions(-)）；台账回填提交 **`1075672`**；
  入库前全量回归 **1166 passed / rc=0**；（棒 6 收口时未推送 ⇒ 已随棒 7 一并推送 `origin/main`）。
- ✅ **recap 页窄屏可读性已修**（棒 7）：375px 下 rc-01 有效字号 15.6px / rc-05 12px，页面零横向溢出。
- ⬜ mcode 部署点 54 个范围外文件差异（另议）。
- ⬜ P4（概览图可见标题）—— 待产品决策。

### 10.12 棒 7 · recap 窄屏图元可读性 + 长文页窄屏暗态复验（2026-12-28）

**背景**：棒 6 修好了长文页窄屏，但 recap 页（短摘要）仍不可读——375px 视口下 recap 的两个 SVG 图元
（rc-01 866×140 / rc-05 900×190）渲染宽度只有 276.63px ⇒ 有效字号 3.7px / 4.8px。
复核还发现：recap 交付物是**棒 6 之前生成的旧版本**（棒 6 的窄屏块作用域是 `body:not(.recap)`，
而 recap 走 `head_css = CSS + RECAP_CSS`）⇒ recap 侧必须单独补一套。

**方案（自定，未回问）**：同一套修法，落在 `RECAP_CSS`（recap 专属拼装路径）内：

```css
@media screen and (max-width: 768px) {
  body.recap .fig-v-custom { overflow-x: auto; }
  body.recap .figbox .figsvg { min-width: 900px; }
}
```

**口径**：① 只作用于 recap 页（`body.recap`）⇒ 长文页窄屏规则不动；② `screen` 媒体查询 ⇒ 打印不受影响；
③ 零 JS；④ **不触碰 `#rc-theme` 手动开关与任何 `--rc-*` 颜色变量**（约束 B 的解除边界保持）。

**过程自修**：棒 6 守卫 `tests/test_narrow_figures.py::test_overflow_x_only_inside_narrow_block`
只认共享 CSS 那一块窄屏块 ⇒ 新增 recap 块后误报 1 例 ⇒ 口径放宽为「窄屏块共两块（长文页 + recap 页），
两块内都允许图元横向滚动」（宽屏禁令未削弱）。

**实测**（Edge 无头 + 同源 iframe 真视口探针，端口 8793，明态 / 暗态各一轮）：

| 视口 | 页面横向溢出 | 越界元素 | 读数 |
|---|---|---|---|
| recap@375 / 420 / 768 | 0 | 0 | rc-01 → 900×145.48（1.039×，有效字号 **15.6px**，修复前 4.8px）；rc-05 → 900×190（1.0×，**12px**，修复前 3.7px）；rc-02/03/04（HTML 卡片族）零溢出 |
| final@375 / 420 / 768（明态） | 0 | 0 | 概览 900×527（1.0×、13px）；648×140 族 900×194.44（1.389×、20.8px）；900×190 族 900×190（1.0×、12px） |
| final@800（宽屏对照） | 0 | 0 | `narrowMQ=False`、`minWidth=0px` ⇒ 宽屏零变化 |
| final@375 / 420 / 768（**暗态**） | 0 | 0 | 暗色层生效：页底 rgb(20,24,31)、文字 rgb(223,230,238)、图元底 rgb(23,28,36)、SVG 文字转亮色 rgb(147,163,181)/rgb(168,200,245)；字号与明态一致 |
| final@800（暗态） | 0 | 0 | 暗态与窄屏正交，宽屏暗态正常 |
| recap@375（暗态） | 0 | 0 | recap 不声明 `color-scheme` ⇒ **不被自动反色**（仍白底），`rcThemeChecked=False` ⇒ 手动开关机制未动（符合预期） |

**门禁**：项目侧全链 17 步全 `rc=0`（`gate_fail=0`）、`[diff] added=1 removed=0 overview_lines=1`、
`[nums] v57=16 v58=16 identical=True`；窄屏守卫 **11 passed**；仓库全量回归 **1171 passed / 8 warnings / 10 subtests**
（棒 6 为 1166 ⇒ +5 新用例）；5 部署点 **21 文件 × 5 点 sha256 一致**（`fail=0`）。

**交付物新基线（盘上回读）**
- `三胖_全店布局_final.html` **211,088 B** / sha `9043d1e5fb3e96f12b56a95c6203e89e7015a7cac4fbb2a2b4fc5de73ba2b4e2`
  ⇒ **与棒 6 基线逐字节相同**（recap 侧改动不污染长文页）；
- `三胖_全店布局_recap.html` **67,491 B** / sha `f904a5ef94dc383f21c47f02d238aec1fdac7a1f0762867a1fc11545267d0233`
  （棒 6 基线 65,764 B / `bbb8ea1d…` ⇒ +1,727 B = 两个窄屏块）；
- `三胖_全店布局_cleaned.md` **155,075 B** / sha `30c527c3a699433eba79c019f0f0fe27ef1c9106098b5c2d58b224514988a301`（未变）。

**剩余任务**
- ✅ **本棒 4 个仓库文件已入库**（2026-12-28 用户逐文件点名授权）：`scripts/markdown_to_html.py`、`tests/test_narrow_figures.py`、
  `tests/test_narrow_recap.py`（新增）、`SKILL.md`（v5.14.0）⇒ 本地提交 **`6150c3f`**（4 files changed, 150 insertions(+), 7 deletions(-)）；
  入库前全量回归 **1171 passed / rc=0**；**5 个部署点已同步**（21 文件 sha256 一致）；**已推送 `origin/main`**（本地与远端一致）。
- ✅ **长文页窄屏暗态已复验**（棒 7）：暗色层生效（页底 rgb(20,24,31)、文字 rgb(223,230,238)）、零横向溢出、字号与明态一致；800px 宽屏暗态同样正常。
- ⬜ mcode 部署点 54 个范围外文件差异（另议）。
- ⬜ P4（概览图可见标题）—— 待产品决策。
