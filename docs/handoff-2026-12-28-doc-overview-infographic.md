# handoff · 全文版 HTML 头部信息图（总览图元）· 棒 4 收口

- **日期**：2026-12-28
- **仓库**：`F:\soft\00selfmade\long-doc-processor`（棒 6 已入库：**`526356b`** 工作本体 + **`1075672`** 台账回填；棒 7 已入库：**`6150c3f`** 工作本体（recap 窄屏修法 + 长文页窄屏暗态复验 + SKILL v5.14.0）+ 5 个部署点已同步（21 文件 sha256 一致）；**已推送 `origin/main`**，本地与远端一致）
- **项目**：`G:\study\2026-12-26_三胖_全店布局`（中间产物在 `tmp/`，交付物在 `output/`）
- **计划台账**：`plan-2026-12-28-doc-overview-infographic.md`（执行记录在 §10.1–§10.11；与计划正文冲突时**以 §10.* 为准**）
- **本文件是本轮收口台账**：下一棒判断「还有哪些没做完」只认本文件 + 计划 §10.*（棒 6 结论见 §11）。

---

## 1. 背景与目标

全文版笔记「开门见山就是第一节正文」—— 读者要读完 1,926 行才拿得到全局结论。
本轮补一张**头部信息图**（新图元族「总览」）：插在 H1 之后、第一个 `##` 之前，四层结构：

| 层 | 内容 | 数量 |
|---|---|---|
| L1 | 一句话核心论点（结论条） | 1 |
| L2 | 关键数字带（值 + 标签 + 单位） | 4 |
| L3 | 核心要点卡（标题 + 一句说明） | 6（2 列 × 3 行） |
| L4 | 主线路径（箭头链） | 4 |

目标：读者 15 秒内拿到全局；每条内容都有原文依据。

---

## 2. 硬约束（全程未破）

1. **溯源红线** —— 概览每条内容都有原文**逐字** basis；机器校验（V21）命中不了就不出图。
2. ~~**约束 B** —— `scripts/markdown_to_html.py` **零改动** ⇒ 长文 `_final.html` 正文逐字节不变。~~
   **（2026-12-28 由用户解除，见 §8；解除前该文件在工作区里的改动来自 §AU 批次的未入库工作。）**
3. **图号闭环** —— 概览**不占图号** ⇒ 正文 16 个图号与 16 处交叉引用**零位移**。
4. 零新依赖、零 JS；`output/` 根只放交付物；不新增词表（复用 `fig_note_policy.py` / `recap_style_policy.py`）。

---

## 3. 本轮（棒 4 第三段）实测数字 —— 全部盘上回读

| 事项 | 实测结果 |
|---|---|
| 5 部署点同步 | 16 文件 × 5 点；复制后**从盘上回读 sha256** 逐文件比对 ⇒ `round_sha_mismatch=none`、`fail=0`、退出码 0 |
| 各点复制量 | D-claude 16 / E-claude 16 / **C-claude 0（复制前已同源）** / mcode 16 / workbuddy 16 |
| 范围外差异 | mcode 另有 **54** 个本轮范围外的仓库文件与其不同（多为 `references/*.md`，属未入库批次）⇒ **未复制、未改**，另议 |
| 全量回归 | `python -m pytest tests/ -q` ⇒ **1143 passed / 8 warnings / 10 subtests passed / 62.98s**，退出码 0 |
| 仓库比对范围 | references + scripts + tests + SKILL.md 共 **197** 个文件（排除 3 个探针脚本与 `__pycache__`） |

- 同步脚本：`.tmp_p3/sync_v58_final.py`（新增，未入库）。口径：**只同步本轮 16 个文件**，其它差异只报告、不复制。
- 本轮同步的 16 个文件：`SKILL.md`、`references/{qa-gates,规约清单,figure-grammar,figure-contract}.md`、`scripts/{figspec_overview,overview_gate,add_fig_index,render_figures,check_visual_diversity}.py`、`tests/{test_overview_spec,test_overview_render,test_overview_gate,test_add_fig_index,test_figure_depth_gates,test_figure_p3_families}.py`。

---

## 4. 已验证 / 推断 / 未验证（三段口径分离）

### 4.1 已验证（有截图 / 实测 / 回归支撑）

1. **概览生成**：`_v58_overview_gen.py` ⇒ metrics 4 / items 6 / path 4、**basis 15/15 逐字命中原文**、warnings 1。
2. **全链门禁**：`python _v58_build.py` ⇒ **gate_fail = 0**（15 步全 rc=0）。
   V1/V2/V3 = 17/17、V5 = 17 unique、V7–V21 fidelity = 17/17、**V18 OK（16/17 numbered，16 refs）**、V19/V20 OK、**V21 overview 1 checked** ⇒ 结论 PASS。
3. **正文零影响**：与 v57 逐行差异 **added=1 / removed=0**；图号序列 v57 = v58 = **16**（完全相同）；落位 `h1(31892) < 概览(32202) < 首个 h2(39261)`。
4. **P1 缺陷已修**：概览原被套 `fig-v-custom`（CSS 带虚线强调边 + 11px 左缩进）⇒ 头部信息图左侧多一条贯穿全高的竖虚线。修法：`NO_VARIANT_FAMILIES = {"总览"}`（专属 builder 已给版式差异）⇒ 不套通用变体包裹层。修后全链仍 `gate_fail=0`、差异仍 `added=1 / removed=0`、图号 16→16。
5. **Edge 明态肉眼验收**：四层齐全；留白均匀、无文字重叠 / 出画布 / 截断；落位 = H1 后、首个 `##` 前；结论段 + 图注「单位：万人、%」顺序与其它族一致。
6. **P3 文档不实已改**：`SKILL.md` v5.11 变更块与 `references/figure-grammar.md` §19.1 的「暗色主题自适应」⇒ 改为「页面一旦提供暗色 token 层即可自适应；⚠ 当前全文页没有暗色层」。**（该措辞已于 §8 随暗色层落地再次更新为「v5.12 起全文页已有暗色层」）**
7. **P2 的结构性事实（本轮读盘）**：
   - `--ldp-*` token 定义在 `scripts/markdown_to_html.py:230` 的 `:root`（约 30 个**亮**值）；
   - `svg_overview()` 以 `fill="var(--ldp-*)"` **内联上色** ⇒ **页面一旦提供暗色 token，3 个 SVG 族自动跟随，渲染器零改动**；
   - `scripts/` 内**无任何 `prefers-color-scheme`**；recap 页的暗色是 `RECAP_CSS` 里 `#rc-theme` **手动开关**（作用域 `body.recap`），**全文页没有**。

### 4.2 推断（机制相同，未逐项实测）

1. 强制暗态下，流程 / 关系机制两个既有 SVG 族同样保持亮色（本文只截到概览 SVG）。
2. ~~浏览器「强制暗色」在页面自带暗色 token 时是否会自动停止反色 —— 需实施后用 Edge 实测确认。~~ **已由 §8 实测闭合**：强制暗色与 OS 深色**整图 sha256 相同** ⇒ 页面自带暗色层生效，浏览器未做自动反色。

### 4.3 未验证

1. ~~窄屏（<768px）未验（只验了 1190px 宽视口）。~~ **已验（§9）**：无横向溢出、无裁切；但概览 SVG 等比缩放 ⇒ 视口 ≤768px 时图内文字有效高度仅 6–14px（375px 视口约 6px）⇒ **窄屏不可读**（既有设计限制，非本轮回归）。
2. 概览图**没有可见标题**（「全文要点总览」只在 `data-visual-title` 属性里，供图表索引用）—— 全 25 族通例，观察项，未改。
3. ~~本轮改动**未入库**：零 commit / 零 push，等用户逐文件点名。~~ **已入库**：`e8a5bc6`（21 文件）+ `a34a0b0`（台账回填）（棒 5 收口时未推送 ⇒ 已随棒 7 一并推送 `origin/main`）。
4. LLM 非确定性：概览内容重跑会变（棒 1 与棒 4 的 spec 内容不同），但结构与质量门槛一致。

---

## 5. P2 已裁决并实施：暗色主题走 ① 页面级暗色 token 层

> **裁决（2026-12-28，用户拍板）**：「走①页面级暗色 token 层」。
> 前置条件一并满足：用户**解除**约束 B（Gotchas v4.30「不带 `--recap` 时长文 `_final.html` 逐字节不变」）与 Gotchas v4.31「暗色模式别改共享 CSS」两条现行规定。
> 实施与实测结果见 **§8**；本节 5.1–5.3 保留为决策历史。

### 5.1 现状（实测，不是印象）

- 全文页**只有亮色主题**：无 `prefers-color-scheme`、无明暗开关（实测 `hasDarkMedia=false`、`hasThemeToggle=false`）。
- 浏览器**强制暗色**下页面被自动反色：HTML 结构元素正常反色（结论段底 `rgb(32,29,19)` / 字 `rgb(205,217,230)`），**内联 SVG 族不反色** ⇒ 概览成**刺眼白块**。
- 影响面：本文 17 个图元里 SVG 族只有 **3 个**（总览 / 流程 / 关系机制），其余 14 个是 HTML 结构族 ⇒ **既有问题，概览只是新增第 3 个**。
- **重要澄清**：正常阅读**不受影响**（OS 深色偏好下页面保持亮色、可读）。只有开了浏览器「强制暗色」的用户会看到 SVG 白块 ⇒ P2 是**体验优化**，不是坏页。

### 5.2 两条路

**① 页面级暗色 token 层**（推荐）
在 `scripts/markdown_to_html.py` 的长文 CSS 增一段 `@media (prefers-color-scheme: dark)` 的 `--ldp-*` 暗色值（建议作用域 `body:not(.recap)`，避免动 recap 页已有的手动开关主题），并声明 `color-scheme`。

- **收益**：只改 **1 个文件、只加 CSS**；因 SVG 用 `fill="var(--ldp-*)"` 内联上色 ⇒ **3 个 SVG 族自动跟随，渲染器零改动**；OS 深色偏好下整页（含 16 个正文图元）真正变暗。
- **代价 / 代价前置**：
  1. **触碰约束 B**（长文 `_final.html` 字节变化 ⇒ 需重新基线 v58 交付物；正文内容不变，只有 `<head>` 的 CSS 段变长）；
  2. **触碰仓库现行规矩**：约束 B 原文含「**暗色模式别改共享 CSS**」（SKILL.md Gotchas v4.31）—— 这条**本来就是为暗色模式立的**；
  3. 需设计并校准约 30 个 token 的暗色值 + 加一条门禁（token 覆盖完整性）；
  4. 暗态需再跑一轮 Edge 肉眼验收。
- **前置**：① 需用户**解除约束 B 与 Gotchas v4.31 两条现行规定**（它们是既有承诺，不是本轮自设的）。

**② SVG 族改 HTML 结构**
把 3 个 SVG 族（总览 / 流程 / 关系机制）重写成 HTML + CSS 盒子。

- **收益**：不碰共享 CSS（保住 Gotchas v4.31 的「共享 CSS 零改动」），且浏览器自动反色能作用到 ⇒ **直接解决实测症状**。
- **代价**：渲染器大改；3 个族版式重做并过 V20 bbox 门禁；**总览是本轮新族 ⇒ 等于本轮成果返工**；正文 16 图元要重渲 ⇒ 破坏「逐行差异 added=1」这个干净的验收基线；且**不提供真正的暗色主题**（OS 深色下页面仍是亮色）。

### 5.3 推荐

**推荐 ①**。改动面最小（1 文件 / 一段 CSS）、收益最大（真暗色 + SVG 自动跟随），且**渲染器不用动**（§4.1 第 7 条已证实结构上成立）。
② 是用最大返工换一个只覆盖边缘场景的症状修复。

**若暂不做**：现状不影响正常阅读，维持现有文档措辞（已收敛）即可；可在交付说明里注明「Edge 强制暗色下该图为亮块」。

---

## 6. 下一阶段建议

1. ~~**用户拍板 P2**~~ —— **已完成**（2026-12-28 走 ①，§8）。
2. **用户逐文件点名后入库**：建议顺序 = 脚本与测试 → 文档（`SKILL.md` 与 4 份 references）→ 本文件。禁 `git add -A` / `git add .`。暗色① 另新增 `scripts/markdown_to_html.py` / `scripts/dark_token_gate.py` / `tests/test_dark_tokens.py` 三个文件，一并点名。
3. **另议**：mcode 部署点与仓库的 54 个范围外文件差异（多为 `references/*.md`，属未入库批次）—— 需单独一轮决定是否同步。
4. P4（概览图无可见标题）若产品要求头部图有名字，需单开决策。
5. **窄屏已验（§9）**：结论 = 概览图在 ≤768px 视口文字不可读（6–14px），但**无溢出无裁切**。**修法属产品决策**（改 `markdown_to_html.py` 共享 CSS ⇒ 影响该技能产出的**所有**文档默认渲染，且需重新基线 + 重跑 17 步门禁 + 重新同步 5 部署点）：① **CSS-only 窄屏横向滚动**（推荐，≈6 行 CSS、可逆、不动渲染器）② ≤560px 改堆叠版式（要改渲染器 = 返工）③ 明确不支持窄屏、维持现状。

---

## 7. 本轮工具坑

1. PowerShell 里 `cd` + `python ... > 文件` 会被本机安全策略拦（`write/delete targets cannot be verified safely after a command working directory change`）⇒ **不要 cd、不要重定向到文件**；把输出收进变量再打印。
2. 全量 pytest 约 **63s** ⇒ 会自动转后台任务，用 `task_output` 取结果（别重复启动）。
3. Edge 扩展禁 `file://` ⇒ 验收走本地静态服务（cwd 必须是 `output/`）；无头截图用 `--headless=new --force-dark-mode --enable-features=WebContentsForceDark`。
4. 浏览器 MCP `screenshot` 必须带 `tabId`。
5. 部署点 5 处路径：`D:/Users/Duanyi/.claude/skills/…`、`E:/Users/Duanyi/.claude/skills/…`、`C:/Users/Duanyi/.claude/skills/…`、`D:/Users/Duanyi/.minimax/skills/…`、`C:/Users/Duanyi/.workbuddy-ai/skills/…`。

---

## 8. 暗色① 实施段（2026-12-28 · 页面级暗色 token 层 + V22）

### 8.1 授权与解除的现行规定

- 用户拍板：「走①页面级暗色 token 层」。
- 据此**解除**两条现行规定：① 约束 B（`scripts/markdown_to_html.py` 零改动 ⇒ 长文 `_final.html` 逐字节不变，SKILL.md Gotchas v4.30）；② Gotchas v4.31「暗色模式别改共享 CSS」。授权来源已写进 `SKILL.md` v5.12 变更块。
- 解除的**边界**：只解除「长文页 CSS 可加暗色层」这一条；recap 页的暗色机制（手动开关 `#rc-theme`）不动。

### 8.2 代码改动（8 个文件，全部留工作区）

| 文件 | 改动 |
|---|---|
| `scripts/markdown_to_html.py` | 共享 CSS 新增 `@media (prefers-color-scheme: dark)` 暗色层：34 个 `--ldp-*` + 9 个 `--fig-*` 暗色取值 + 页面骨架（body/h1–h4/code/pre/blockquote/th,td/th/a/hr/.toc）+ 11 条 `.fig-inter-*` 交互族 + 3 处 SVG 写死填色；暗色 token 规则选择器 = `body:not(.recap), body:not(.recap) figure[class*="ldp-theme-"]`（源序晚于主题预设）；装配处新增 `meta_color_scheme`（长文页输出 `<meta name="color-scheme" content="light dark">`，**recap 页不加**）。**亮色 CSS 一行未改。** |
| `scripts/dark_token_gate.py`（**新**） | V22 门禁四判：①声明两态（recap 页不得有 meta）；②作用域逐条隔离 `body:not(.recap)` + 源序晚于 `ldp-theme-*` 预设；③暗色 token 集合与亮色 `:root` 完全一致；④亮色 CSS 硬编码色选择器逐条覆盖。含 `parse_css` / `parse_rules` / `audit_dark_theme` / `dark_summary` + CLI。 |
| `scripts/check_visual_diversity.py` | 挂 V22（文档级末尾）；无 `<style>` 的 .md 输入自动 SKIPPED。 |
| `tests/test_dark_tokens.py`（**新**） | 17 例。 |
| `SKILL.md` | 5.11.0 → **5.12.0**；新增 v5.12 变更块（含授权记录）；Gotchas v4.30 / v4.31 口径收窄。 |
| `references/qa-gates.md` | Phase 3 标题 → · 22 项；新增 V22 条目。 |
| `references/figure-grammar.md` | §19.1 零脚本条 → 「v5.12 起全文页已有暗色层」。 |
| `references/规约清单.md` | 新增第 **87 条 PAGE-DARK-TOKEN-LAYER（V22）**。 |

### 8.3 实测数字（全部盘上回读）

| 事项 | 结果 |
|---|---|
| V22 门禁（独立 CLI 跑交付物） | `# V22 暗色层门禁报告 · 三胖_全店布局_final.html /  / V22 dark token layer: OK (43 tokens, 26 hardcoded selectors covered) /  / ## 结论 / PASS：暗色层齐套、作用域隔离到长文页、硬编码色全覆盖。`，rc=0 |
| 全量回归 | `python -m pytest tests/ -q` ⇒ **1160 passed / 8 warnings / 10 subtests passed / 58.84s**，退出码 0（棒 4 为 1143 ⇒ +17） |
| 项目侧全链 | `python _v58_build.py` ⇒ `gate_fail=0`（17 步全 rc=0）；`[diff] added=1 removed=0 overview_lines=1`；`[nums] v57=16 v58=16 identical=True` |
| 交付物新基线 | `_final.html` **210,138 B** / sha `86b2da8c6059e477`；`_recap.html` **65,764 B** / sha `bbb8ea1df34483d9`（暗色前 60,833 B ⇒ +4,931 B 暗色 CSS）；`_cleaned.md` **155,075 B** / sha `30c527c3a699433e` |
| Edge 三态截图 | 亮态 129,019 B / OS 暗色 129,647 B / 强制暗色 129,647 B；**强制暗色与 OS 暗色整图 sha 相同** ⇒ 页面自带暗色层生效 |
| 像素采样 | 亮态 body (255,255,255)、内容区 (247,249,252)｜暗态 body (20,24,31)=#14181f、内容区 (23,28,36)=#171c24 |
| 5 部署点同步 | 白名单 16 → **19 个文件**；复制后盘上回读 sha256 ⇒ `round_sha_mismatch=none`、`fail=0` ⇒ **19 文件 × 5 点完全一致**；复制量 D 8 / E 8 / C 0 / mcode 8 / workbuddy 8；范围外差异仍 mcode 54 个（另议） |

### 8.4 已验证 / 推断 / 未验证

**已验证**：暗色层在 OS 深色偏好下真实生效（像素 + 整图 sha 双重证据）；SVG 族自动跟随（总览图整体深色，白块消失）；V22 对交付物 rc=0；全链 17 步绿；正文 16 图元零位移；19 文件 × 5 部署点 sha 一致。

**推断**：正文另外 2 个 SVG 族（流程 / 关系机制）在暗色下同样跟随（同一套 `var(--ldp-*)` 机制，本轮只截到概览图）；14 个 HTML 结构族在暗色下由页面骨架层统一接管（未逐族截图）。

**未验证**：主题预设（`body.ldp-theme-industrial/aviation/warm`）在暗色下被暗色块覆盖 ⇒ **预设在暗色下丢失色相差异**（成品页 `<body>` 与全部图元均无主题类 ⇒ 当前交付不受影响）；窄屏暗态已于棒 7 复验（见 §12.3）；本轮改动**已入库**（`e8a5bc6` + `a34a0b0`，棒 5 收口时未推送 ⇒ 已随棒 7 一并推送 `origin/main`）。

### 8.5 过程中修的两个问题

1. **V22 首轮报 3 个未覆盖选择器**（`.fig-conf-sink-label` / `.fig-hub-core-label` / `.fig-path-item.node .fig-path-node`）⇒ 在**暗色块**内补 3 条覆盖（**未改亮色 CSS**）。
2. **首轮全链 2 个门禁红**（`summary schema` rc=1、`visual recap` rc=1）⇒ 根因是 recap 交付物停在暗色层之前的旧文件，V22 判「CSS 里没有 color-scheme」⇒ 用 `markdown_to_html.py --recap` 重生成（非 CSS 部分与旧文件逐字一致）后覆盖 ⇒ 全链 `gate_fail=0`。

---

## 9. 棒 5（本棒，2026-12-28）：窄屏验收闭合（P5）

### 9.1 本棒做了什么

- 闭合唯一还开着的**可验证**缺口：**窄屏（<768px）验收**（原 handoff §4.3 第 1 条 / §6 第 5 条）。
- **未改任何交付物、任何仓库文件**（本棒只新增 `tmp/` 下自造夹具与探针，以及本节三处台账文字）。

### 9.2 实测结论（盘上回读）

| 视口 | client / scroll | 横向溢出 | 图元盒宽 | SVG 渲染宽 | 缩放(/900) | 文字有效高 |
|---|---|---|---|---|---|---|
| 375 | 360 / 360 | 无 | 328 | 291 | 0.32× | 8px |
| 420 | 405 / 405 | 无 | 373 | 336 | 0.37× | 9px |
| 510 | 510 / 510 | 无 | 478 | 441 | 0.49× | 约 9px |
| 768 | 753 / 753 | 无 | 721 | 684 | 0.76× | 19px |

- **无横向溢出、无内容裁切**：顶层夹具在 510px 视口读得 `scrollWidth == clientWidth`、`overSvg=-15`、`clipAncestors=`（无祖先设 `overflow:hidden`）、`bboxW=840 < viewBox 900` ⇒ SVG 内容不被裁。
- **真限制**：概览 SVG 以固定 `viewBox="0 0 900 527"` 等比缩放；SVG 内 `font-size:19px` × 缩放 ⇒ 375px 视口约 **6.1px**、420px 约 **7.1px**、510px 约 **9.3px**、768px 约 **14.4px**（与实测文字盒高 8/9/19px 互证）⇒ **≤768px 视口下概览图不可读**。属既有设计限制，**非本轮暗色改造引入**。
- **取景假象（已澄清）**：先前 420px 截图里「1.6 数字卡被切」是 **截图画布比布局视口窄**造成的 —— 实测请求 `--window-size=420` 时页面 `innerWidth` 实为 **510**（Windows 最小窗口宽钳位），而画布仍按 420 输出 ⇒ 右侧约 90px 被取景裁掉；768px 批次（未钳位）四张卡完整可见。

### 9.3 台账订正

- §4.1 第 6 条补注：v5.11 的「当前全文页没有暗色层」措辞**已在 §8 随 v5.12 再次更新**。
- §4.2 第 2 条（推断）**升级为已验证**：强制暗色与 OS 深色整图 sha256 相同 ⇒ 浏览器未做自动反色。
- §4.3 第 1 条（窄屏未验）**改为已验 + 结论**。
- §6 第 5 条改为「窄屏已验 + 修法三选一待裁决」。

### 9.4 剩余任务（本棒后）

- ✅ **全部改动已入库**（2026-12-28，经用户逐文件点名授权）：**21 个文件**逐个 `git add` 暂存，暂存集合与候选集合完全一致（`match=True`，无夹带）⇒ 本地提交 **`e8a5bc6`**（21 files changed, 4175 insertions(+), 57 deletions(-)）；入库前全量回归 **1160 passed / 8 warnings / 10 subtests passed（45.06s，rc=0）**（棒 5 收口时未推送 ⇒ 已随棒 7 一并推送 `origin/main`）。
- ⬜ **窄屏可读性修法三选一**（§6 第 5 条）—— 产品决策。
- ⬜ mcode 部署点 54 个范围外文件差异（另议）。
- ⬜ P4（概览图可见标题）若产品要求头部图有名字，需单开决策。

---

## 11. 棒 6（2026-12-28）：窄屏可读性修法①（CSS-only 横向滚动）

### 11.1 背景与目标

§9.4 / §6 第 5 条留下的「窄屏可读性修法三选一」已按授权（需选方向时不回问，直接采用推荐方案）
**落地选项①**：窄屏（≤768px）下长文页的图元容器可横向滚动、图内 SVG 保持固有宽度 ⇒ 图内文字
不再被压到看不清，同时页面本身零横向溢出。本棒把整条链走完：
**共享 CSS 改动 → 交付物重新基线 → 17 步门禁 → 5 部署点同步 → 台账落盘**。

### 11.2 改了什么（仓库 5 个文件）

| 文件 | 性质 | 内容 |
|---|---|---|
| `scripts/markdown_to_html.py` | 改 | 共享 CSS 新增 `@media screen and (max-width: 768px)` 块：图元容器 `overflow-x: auto` + 图元 SVG `min-width: 900px`（+12 行） |
| `tests/test_narrow_figures.py` | 新增 | 窄屏静态守卫 6 例（screen-only / 概览 900 / 通用下限 900 / 全限定长文页 / 横向滚动只在窄屏块 / 窄屏块无脚本） |
| `SKILL.md` | 改 | 版本 v5.12.0 → **v5.13.0** + 变更块（窄屏可读性） |
| `plan-2026-12-28-doc-overview-infographic.md` | 改 | 新增 **§10.11** |
| `docs/handoff-2026-12-28-doc-overview-infographic.md` | 改 | 本 **§11** |

- **三重作用域收口**：① `body:not(.recap)` ⇒ **recap 页 `#rc-theme` 手动主题开关完全不动**；
  ② 只用 `screen` 媒体查询 ⇒ **打印不受影响**；③ **零 JS**（纯 CSS、无新依赖）。
- **下限 900px 的理由**：交付物图元 SVG 固有宽度只有三种（概览 900×527 / 流程 648×140 / 关系机制 900×190），
  最宽者 900 ⇒ 下限取 900 ⇒ **任何图元都不再被缩小**（缩放系数 ≥ 1）。
- 过程自修：初版下限 640px ⇒ 实测 900×190 族被压到 0.711×（8.5px）⇒ 提到 900px（1.0×、12px），未回问。

### 11.3 实测结论（盘上回读 · Edge 无头 + 同源 iframe 真视口探针）

| 视口 | 页面横向溢出 | 越界元素 | 概览 900×527 | 648×140 族 | 900×190 族 |
|---|---|---|---|---|---|
| 375 | **0** | 0 | 900×527 / **13px** | 900×194 / 20.8px | 900×190 / **12px** |
| 420 | **0** | 0 | 900×527 / **13px** | 900×194 / 20.8px | 900×190 / **12px** |
| 768 | **0** | 0 | 900×527 / **13px** | 900×194 / 20.8px | 900×190 / **12px** |
| 800（宽屏对照） | 0 | 0 | 715.81×419.14 / 10.3px | 701.63 / 16.2px | 701.63 / 9.4px |
| recap@375 | 0 | 0 | recap 不受新规则影响（`overflowX` 全 visible） | — | 276.63 / 4.8px |

- **修复前 → 修复后**（375px）：概览图最小有效字号 **5.4px → 13px**（棒 5 的 6.1px 是按 19px 标题字算的上限口径）；
  900×190 族 **5.0px → 12px**；648×140 族 8.7px → **20.8px**（下限 900 把它放大 1.389×）。
- **宽屏 800px 零变化**（`narrowMQ=False`、`overflowX=visible`、`minWidth=0px`）。
- **recap 页零变化** ⇒ recap 交付物 sha256 与棒 5 基线完全相同。
- **门禁**：17 步全 rc=0、`gate_fail=0`、`[diff] added=1 removed=0 overview_lines=1`、
  `[nums] v57=16 v58=16 identical=True`（正文 16 图元零位移）。
- **同步**：白名单 19 → **20 个文件**，`round_sha_mismatch=none`、`fail=0` ⇒ 20 文件 × 5 点 sha256 一致。
- **回归**：**1166 passed / 8 warnings / 10 subtests passed**（rc=0）。
- **交付物新基线**：`_final.html` **211,088 B** / `9043d1e5fb3e96f…`（+950 = 窄屏 CSS）；
  `_recap.html` **65,764 B** / `bbb8ea1df34483d9…`（逐字节未变）；`_cleaned.md` **155,075 B** / `30c527c3a699433e…`（未变）。

### 11.4 已知取舍与未验证

- **取舍**：648×140 族窄屏被放大 1.389×（文字 20.8px 略大于正文）；窄屏下 `.fig-insight` / `figcaption`
  随容器横向滚动（未加 sticky，避免遮挡图面）。
- **未验证**：窄屏**暗色态**未单独截屏（本棒只验了亮态读数 + recap 页不受影响）；
  主题预设（`body.ldp-theme-*`）在窄屏下的表现未单测。
- **本棒新工具坑**：① Edge 无头 `--dump-dom` 本机不输出内容 ⇒ 改用「探针页 POST JSON 给本地 HTTP
  服务落盘」取数（`ThreadingHTTPServer` + 自定义 `do_POST`，目录指向项目根 ⇒ 与交付物同源）；
  ② iframe 视口即真视口（`innerWidth` = 请求宽度，`clientWidth` 少 15px 滚动条，断点以 `matchMedia` 为准）；
  ③ `overflow-x` 守卫别写太宽（共享 CSS 里本来就有 `pre { overflow-x: auto }` ⇒ 守卫误报，已改成只管图元）。

### 11.5 状态与剩余任务（下一棒起点）

- 仓库分支 `main`；本地提交数会随台账回填变动 ⇒ 以 `git status -sb` 的 ahead 数为准（全部推送后应为 0）。
- ✅ **本棒 5 个仓库文件已入库**（2026-12-28 用户逐文件点名授权）：本地提交 **`526356b`**
  （5 files changed, 287 insertions(+), 7 deletions(-)）；台账回填提交 **`1075672`**；
  入库前全量回归 **1166 passed / rc=0**；（棒 6 收口时未推送 ⇒ 已随棒 7 一并推送 `origin/main`）。
- ✅ **recap 页窄屏已修**（棒 7，见 §12）：`RECAP_CSS` 内补 `@media screen and (max-width: 768px)` 块（`body.recap` 作用域，不碰 `#rc-theme`）⇒ 375px 下 rc-01 15.6px / rc-05 12px，零横向溢出。
- ⬜ mcode 部署点 54 个范围外文件差异（另议）。
- ⬜ P4（概览图可见标题）—— 待产品决策。
- ✅ **窄屏暗色态已复验**（棒 7，见 §12.3）：暗色层生效、零横向溢出、字号与明态一致；800px 宽屏暗态同样正常。

## 12. 棒 7（2026-12-28）· recap 窄屏图元可读性 + 长文页窄屏暗态复验

> 完整背景 / 方案 / 实测表 / 门禁 / 基线见计划 `plan-2026-12-28-doc-overview-infographic.md` §10.12；
> 本节只列**接手须知**（事实，勿凭记忆）。

### 12.1 做了什么
1. `scripts/markdown_to_html.py` 的 `RECAP_CSS` 末尾新增一个窄屏块
   （`@media screen and (max-width: 768px)`：`body.recap .fig-v-custom { overflow-x: auto; }` +
   `body.recap .figbox .figsvg { min-width: 900px; }`）⇒ recap 侧图元不再被压到 3.7–4.8px。
2. 新增守卫 `tests/test_narrow_recap.py`（5 例）；放宽 `tests/test_narrow_figures.py` 的
   「横向滚动只出现在窄屏块内」口径为**两块**（长文页 + recap 页）。
3. `SKILL.md` 升 **v5.14.0**（新增 v5.14 变更块）。
4. recap 交付物**重新生成**（棒 6 之后 recap 交付物是旧版本，未含棒 6 窄屏块）。

### 12.2 关键事实（盘上回读，别猜）
- recap 交付物生成命令：
  `python scripts/markdown_to_html.py <项目>/tmp/recap_fig_v57.md <output>/三胖_全店布局_recap.html --recap`
  —— 输入必须是 **`recap_fig_v57.md`**（已内联 8 个图元 HTML 块）；用 `recap_v57.md` 会**丢掉 8 个图元**。
- 长文页交付物由项目侧链 `tmp/_v58_build.py` 重建并跑 17 步门禁（**它只对 recap 交付物跑门禁、不重建**）。
- `RECAP_CSS` 只在 `--recap` 时拼进 `<style>`（`head_css = CSS + RECAP_CSS`）⇒ **改 RECAP_CSS 不影响长文页字节**。
- 长文页窄屏块作用域是 `body:not(.recap)` ⇒ recap 页里出现该块属正常（不生效）。

### 12.3 实测结论（棒 7 新证据）
- recap@375/420/768：页面横向溢出 **0**、越界元素 0；rc-01 → 900×145.48（1.039×，**15.6px**）、rc-05 → 900×190（1.0×、**12px**）。
- 长文页窄屏**暗态**复验：暗色层生效（页底 rgb(20,24,31) / 文字 rgb(223,230,238) / 图元底 rgb(23,28,36) / SVG 文字转亮色），溢出 0，字号与明态一致；800px 宽屏暗态同样正常。
- recap 在暗态下**不被自动反色**（recap 不声明 `color-scheme`）⇒ 符合设计，手动 `#rc-theme` 开关未被动过。
- 证据文件：`tmp/_narrow_probe3.html`、`tmp/_narrow_server3.py`、`tmp/_narrow_result3_light.json`、`tmp/_narrow_result3_dark.json`。

### 12.4 状态与剩余任务（下一棒起点）
- ✅ **本棒 4 个仓库文件已入库**（2026-12-28 用户逐文件点名授权）：`scripts/markdown_to_html.py`、`tests/test_narrow_figures.py`、
  `tests/test_narrow_recap.py`（新增）、`SKILL.md`（v5.14.0）⇒ 本地提交 **`6150c3f`**（4 files changed, 150 insertions(+), 7 deletions(-)）；
  入库前全量回归 **1171 passed / rc=0**；**5 个部署点已同步**（21 文件 sha256 一致）；**已推送 `origin/main`**（本地与远端一致）。
- 仓库分支 `main`；本地提交数会随台账回填变动 ⇒ 以 `git status -sb` 的 ahead 数为准（全部推送后应为 0）。
- ⬜ mcode 部署点 54 个范围外文件差异（另议）。
- ⬜ P4（概览图可见标题）—— 待产品决策。

## 13. 棒 8（2026-12-28）· 老草项目实战：全链路跑通 + S1 收敛 + 4 处技能修复

### 13.1 本轮做的事（老草项目，AV_DIR=`G:\study\2026-12_智篆`）
- 用仓库脚本（`F:\soft\00selfmade\long-doc-processor\scripts`）跑通全链路：
  ASR → 01–05 → S1 → 06–12e → 13–20，产物全部落在 `tmp\` 与 `output\`。
- S1 ASR 审查四轮收敛：项目级 `老草_asr_keep.yaml` 128 条 keep（必须带 `rules:` 顶层键）；
  最终 `asr_todo_listen.md`：待确认 **0** / 必须修 **0** / 待回听 39；`老草_s1.md` 与 `老草_prep.md` 逐行一致（已改 0）。
  - 全量候选 514 / 已改 0 / 正常 475，规则 194 条（内置 66 + 项目 128），耗时 333s。
- 12d `refine_stage --mode chunk`：ok=31 / fallback=1（c-h3-22 禁用词 3 次未过保留原文）/ error=0；
  12e `--mode long`：0 段超 120 字（无需再改）。
- 13 长图 spec：16 图元（`longfig_spec_v52.json` 19,276 B）；14 渲染 → `老草_fig.md` 95,235 B；
  15 → `老草_final.html` 146,990 B；17 recap 8 图元；18–19 → `老草_recap.html` 67,887 B。
- 数据层手工修补（脚本 `tmp\_fix_final_gates.py`，可重放）：
  - G22：去掉 2 处口语残留（「的话」「那么」）；
  - G21：`24.1.2 可执行行动清单`（1306 字 > 1200）拆成 `24.1.2` / `24.1.3 可执行行动清单（续）`，
    原 `24.1.3 决策流程图` 顺延为 `24.1.4`；
  - recap R14：强调密度 56.1% → 51.0%（4 个 module 叙述段补句，强调 771 / 叙述 742）；
  - recap R15：两个兜底叙事块 insight 完全相同 → `rc-02` 改造成「账本铭牌」（同时补齐 S2 第 6 段「指标卡」），
    insight 重写；R15 现 20 个强调块零近重复；
  - recap S2 第 6 段：账本铭牌 1 个（铭牌 3 个：257.7万 / 1.08 / 51.8%）。
- 最终验收全绿：`verify_all` 33/33 PASS；`check_recap` R1–R15 PASS；`check_summary_schema` S1–S5 PASS；
  `check_visual_diversity`（长文页 + recap）PASS；`verify_html` PASS；`regression_test` 2 pass 0 fail。

### 13.2 本轮技能修复（仓库工作区，未入库）
1. `scripts/asr_context_audit.py`：
   - `_is_boundary_char`：数字 / % / 小数点不再算词边界（防「15元成交→15净成交」）；
   - `classify_and_apply`：新增臆造闸门（修正词不在正文/术语/笔记 → 待确认，防「多链接→拆链接」）；
   - keep 豁免：新增 `mark_keep_candidates`，keep 规则命中 candidates 直接走「豁免保留」；
   - 片段降级：非 known_rule 且非完整词边界 → 降为「待回听」（不再进待确认队列，避免 G20b 永久 FAIL）。
2. `tests/test_asr_context_audit.py`（3 处断言随行为更新）；
   `tests/test_asr_context_audit_boundary_digit.py`（新增 3 例）。
3. `scripts/purify_v4_4_hierarchical.py` `_split_paragraphs_even` 累计变量 `cum` 未重置；`tests/test_purify_split_even.py`（新增）。
4. 本组 3 个测试文件现 **48 passed**。

### 13.3 关键数字（盘上回读）
- `G:\study\2026-12_智篆\output\老草_final.html` 146,990 B / 16 图元
- `G:\study\2026-12_智篆\output\老草_cleaned.md` 95,235 B
- `G:\study\2026-12_智篆\output\老草_recap.html` 67,887 B / 8 图元
- 过程台账：`tmp\PROGRESS.md`、`tmp\driver_1320_v2.log`、`tmp\driver_1416_1819.log`、`tmp\logs\`

### 13.4 踩过的坑（下一棒别再踩）
- `老草_asr_keep.yaml` 必须是 `{"rules": [...]}` 顶层；写成纯列表会被 `load_corrections` 静默读成 0 条，
  导致项目 keep 全失效、模型重新乱改。
- 三胖 tmp 里的 `_longfigs_gen_v52.py` / `_recap_gen_v52.py` 是 v5.2 老拷贝（caption 按「口径句」写），
  与仓库 v5.7 `render_figures.validate_spec` 的「去过程话术」冲突 ⇒ 图元 100% 被拒、spec 为空；
  本项目的 `tmp\_driver.py` 第 13/17 步已改为调用仓库 `scripts/figspec_long.py` / `scripts/figspec_recap.py`。
- `refine_stage` / `asr_context_audit` 并发跑会触发 MiniMax-M3 Token Plan 429（速率限制），LLM 步骤必须串行。

### 13.5 下一棒待办
- ⬜ 词法/单位保真三道「交付前必跑」尚未执行（无 LLM 可跑，但产出 `lexical_report.md` / `unit_report.md` 后
  G20b / G23 / G24 才会真判）：`lexicon_lock.py`、`lexical_fidelity_audit.py`、`unit_fidelity_audit.py`；
  口径参照三胖 `tmp\lexical_report.md`。当前 G23/G24 因无报告而 vacuous PASS，需明示。
- ⬜ 仓库工作区改动未入库（用户逐文件点名后才 commit）。本棒点名清单：
  `scripts/asr_context_audit.py`、`tests/test_asr_context_audit.py`、`tests/test_asr_context_audit_boundary_digit.py`、
  `scripts/purify_v4_4_hierarchical.py`、`tests/test_purify_split_even.py`。
- ⬜ 三胖 tmp 的旧拷贝 `_longfigs_gen_v52.py` / `_recap_gen_v52.py` 未同步（仅本项目 driver 改调仓库脚本）。
- ⬜ mcode 部署点 54 个范围外文件差异（另议）。
- ⬜ P4（概览图可见标题）—— 待产品决策。

## 14. 棒 9（2026-12-28）· 流程补沉淀 + 老草实战补头部总览 + 错词表解析修复

### 14.1 问题与根因（盘上核查）
- 用户反馈：三胖后期优化的「全文版头部信息图」未沉淀进 skill，老草笔记缺该图元。
- 实测：仓库已有 v5.11 能力（`scripts/figspec_overview.py` / `overview_gate.py` / `render_figures.py` 总览族），但 `SKILL.md` 只在 changelog 与脚本表提及，**三段式总流程与必做清单没有写概览步骤** ⇒ 新项目照流程跑必漏（老草即如此；老草 `_final.html` 16 个正编图元中无 `role="overview"` 图元）。
- 部署点与仓库有 4 个文件不一致（`references/asr_corrections.yaml`、`scripts/asr_context_audit.py`、`scripts/purify_v4_4_hierarchical.py`、`tests/test_asr_context_audit.py`）+ 2 个测试文件缺失（`tests/test_asr_context_audit_boundary_digit.py`、`tests/test_purify_split_even.py`）；mcode 点其余 52 个差异经去换行归一后内容一致（CRLF/LF 差异，非版本落后）。
- 另发现：`references/asr_corrections.yaml` 被工作区改写为块式 YAML（66 条规则内容与 HEAD 完全相同，仅丢注释），`scripts/recap_quote_guard.parse_inline_yaml_rules` 只认内联 `- {from: ...}` ⇒ 默认错词表静默变空，全量回归 1 failed（`test_default_load_still_works`）。已 `git checkout HEAD -- references/asr_corrections.yaml` 恢复，并把解析器扩为兼容内联 + 块式（+1 单测）。

### 14.2 仓库改动（均留工作区，未入库；等用户逐文件点名）
| 文件 | 改动 |
|---|---|
| `SKILL.md` | v5.14.0 → **5.15.0**；新增 v5.15 变更块；三段式总流程 Phase 3 增加「头部总览图元」分支；必做清单新增第 6 步（全文版渲染前必跑 `figspec_overview.py` → merged spec（概览附 `figures` 末尾）→ `render_figures --spec ... --replace --number-figures` → `add_fig_index --spec ...` → `markdown_to_html`；V21/V22 门禁）；short-description 追加 v5.15 摘要 |
| `scripts/recap_quote_guard.py` | `parse_inline_yaml_rules` 同时解析内联行与块式 YAML（`- from:` + 缩进 `to:`/`context:`） |
| `tests/test_quality_gates_wordfidelity.py` | 新增 `test_block_style_yaml_rules_supported` |
| `references/asr_corrections.yaml` | 恢复为 HEAD（注释齐全的内联格式；规则集 66 条与工作区完全相同） |

- 回归：`python -m pytest tests/ -q` ⇒ **1177 passed / 8 warnings / 10 subtests passed / 41.01s，rc=0**。
- 部署同步（`.tmp_p3/sync_v515.py`，白名单 9 文件）：5 点复制后盘上回读 sha256 ⇒ `round_sha_mismatch=none fail=0`（D-claude 3 / E-claude 3 / C-claude 0 / mcode 3 / workbuddy 3；首轮 7/7/0/7/7）。白名单：`SKILL.md`、`references/asr_corrections.yaml`、`scripts/{asr_context_audit,purify_v4_4_hierarchical,recap_quote_guard}.py`、`tests/{test_asr_context_audit,test_asr_context_audit_boundary_digit,test_purify_split_even,test_quality_gates_wordfidelity}.py`。
- 未同步：3 个探针脚本 `_appso_extract.py` / `_p0_evidence_docs.py` / `_vt_census_probe.py`（分析用，不属技能运行时）。

### 14.3 老草项目补图（`G:\study\2026-12_智篆`，v5.15 流程实战）
- 备份：`tmp\_bak_before_overview\`（final 146,990 / cleaned 95,235 / recap 67,887）。
- 步骤：`tmp\_overview_gen.py` → `figspec_overview.py` ⇒ `tmp\overview_spec_v52.json`（metrics 4 / items 6 / path 4；**basis 15/15 逐字命中**；warnings 1 = 图注空派生「单位：万元、%」）；报告 `tmp\overview_report_v52.md`。
- 合并契约：`longfig_spec_v52.json`（16）+ `overview_spec_v52.json`（1，末尾）→ `tmp\longfig_spec_v53.json`（22,708 B，sha `68EB23DBEDE0DD20`）。
- 构建+门禁：`tmp\_v53_overview_build.py` ⇒ **gate_fail=0（14 步全 rc=0）**；日志 `tmp\logs\v53_overview_build.log`。
  - `[OK] figures=17 rejected=0`；`[OK] fig-index figures=16`；V1–V22：V5=17 unique / V7–V21 fidelity 17/17 / V18「16 numbered + 16 refs」/ V20 17 图无溢出 / **V21 overview 1 checked** / **V22 OK（43 tokens, 26 hardcoded selectors）**。
  - `[diff] added=1 removed=0 overview_lines=1`；`[nums] old=16 new=16 identical=True`；落位 h1(37290) < 首个 figure(37350) < 首个 h2(44609)。
  - G20–G24（src+fig）PASS；verify_all PASS；verify_html PASS；long paragraphs 0 超阈值；html anchors PASS（H1=1/H2=25/H3=20/H4=60、42 锚点无断链）；summary_schema 含 S5 PASS；check_recap R1–R15 PASS；recap visual PASS；regression 2 pass 0 fail。
- 新交付物（盘上回读）：`output\老草_final.html` **155,861 B** / sha `B1DFA815A635E67B`（17 图元，含暗色层 + 窄屏 CSS）；`output\老草_cleaned.md` **104,106 B** / sha `65C89355CF39118A`；`output\老草_recap.html` 67,887 B（未重生成，已含 v5.14 窄屏 CSS）。`output\` 根仅 3 个交付物。老草 `tmp\PROGRESS.md` 已更新。

### 14.5 用户纠错（2026-12-28 22:55 追加）· 术语 / 数字 / 图6 版式
- **AM人群 → L人群（忠诚人群）**：正文 1 处（`老草_refined2.md` 老客基数句）+ 图3 步骤卡 spec 标题/说明（`longfig_spec_v52.json`）已改；并记入技能内置错词表 `references/asr_corrections.yaml` 新规则 `{from: "AM人群", to: "L人群（忠诚人群）"}`（v5.15 段，后续任务经 `_post_terms_fix` / G20a 自动校正与拦截）。
- **12万零190 → 120190**：正文 4 处 + 图3 spec 2 处；统一为「120190人」「120190名」。
- **图6（关系机制「全站推广注水与真实拉新」）文字覆盖修复**：根因 `render_figures.svg_mechanism` ① 短边关系标签基线 `cy-16` 落在节点框带内（y 70–122），被节点框/节点文字压住；② 节点标签折行阈值 8 时 9–10 字仍单行溢出 118px 框。修法：短边标签移到节点框**下方**基线 `cy+42`（同时避开上方跨节点弧线；高度自动 `max(cy+94, cy+bottom_need)`）；节点标签 `_wrap(..., 6)` 每行 ≤8 字折行。新增回归 `tests/test_mechanism_layout.py::test_mechanism_edge_labels_above_nodes_and_node_labels_wrap`（断言 y=138.0、折行文本存在、V20 无 issue）。
- **验证**：Edge 无头截图 `G:\study\2026-12_智篆\tmp\_fig6_fig3_preview.png`（含图6+图3）——图6 三条短边标签在节点下方无遮挡、两节点长标签两行显示不溢出；图3 显示「120190人」与「P人群和L人群（忠诚人群）」。
- **重建后门禁**：`tmp\_v53_overview_build.py` ⇒ gate_fail=0（14 步）；`[diff] added=7 removed=6 overview_lines=1`；`[nums] old=16 new=16 identical=True`；V21/V22/V18 全 PASS。
- **新交付物基线（盘上回读）**：`老草_final.html` **156,123 B** / sha `2A0C7A8B5C0666B7`；`老草_cleaned.md` **104,368 B** / sha `F760CCD54CEA73BD`；`老草_recap.html` 67,887 B（未变）。交付物中 `AM人群` / `12万零190` 残留 0。
- **追加仓库改动（未入库）**：`scripts/render_figures.py`（svg_mechanism 标签布局 + 节点折行）、`tests/test_mechanism_layout.py`（+1 用例）、`references/asr_corrections.yaml`（+1 术语规则）、`SKILL.md`（v5.15 变更块补第 4 条）。
- **回归 / 部署**：`pytest tests/ -q` ⇒ **1178 passed / 8 warnings / 10 subtests passed / 41.22s**；`sync_v515.py` 白名单 11 文件 → 5 部署点 `mismatch=none`（本轮改动 4 文件复制）。

### 14.6 下一棒待办
- ⬜ 逐文件点名后入库（建议：`SKILL.md`、`scripts/recap_quote_guard.py`、`scripts/render_figures.py`、`references/asr_corrections.yaml`、`tests/test_quality_gates_wordfidelity.py`、`tests/test_mechanism_layout.py`、`docs/handoff-2026-12-28-doc-overview-infographic.md`，以及 棒 8 遗留 5 文件；禁 `git add -A`）。
- ⬜ 老草 窄屏/暗态未单独截图（沿用三胖同版本渲染器实测证据）。
- ⬜ 老草 词法/单位保真三道「交付前必跑」仍未跑（`lexicon_lock.py` / `lexical_fidelity_audit.py` / `unit_fidelity_audit.py`）。
- ⬜ mcode 52 文件 CRLF/LF 差异未归一（内容一致，可另议）。

### 14.7 入库 / 推送 / 部署 / 备份（2026-12-28 23:0x）
- **入库**：提交 **`acc2848`**（33 files changed，含 SKILL v5.15、render_figures 图元修复、recap 质量门禁 R14/R15、ASR 审查补丁与 4 个新测试、新增 2 个策略/门禁脚本、新台账文档）；**已推送 `origin/main`**（`d0c66c2..acc2848`；推送需绕过本机代理：`git -c http.proxy= -c https.proxy= push origin main`）。
- **部署同步**：5 个部署点（D/E/C claude、**D minimax**、C workbuddy）**202 个技能文件逐字节 sha256 一致**（`.tmp_p3/sync_all_v515.py`，`round_sha_mismatch=none`；minimax 点复制 55 个 = 52 个换行归一同源 + 本轮 3 个新改动）。
- **项目目录备份更新**：`G:\study\2026-12_智篆\tmp\_bak_before_overview` 已更新为当前交付物（final 156,123 B / cleaned 104,368 B / recap 67,887 B）；老草/三胖项目 `tmp` 的旧生成器副本 `_longfigs_gen_v52.py` / `_recap_gen_v52.py` 已刷新为仓库当前 `figspec_long.py`（7A37ABEA5B）/ `figspec_recap.py`（36E1EC9239）。
- **备注**：老草 `output\` 中交付物文件名已被改为 `2026-12-28_老草_利润投放,人群经营与预算调整.{html,md,recap.html}`（大小与 sha 与本节基线一致：156,123 / 104,368 / 67,887）。
- 未入库：`.tmp_p3/`、`.tmp_probe/`、空文件 `_polish.py`（工作区草稿，按惯例不入库）。