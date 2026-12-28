---
name: long-doc-processor
description: Load when the user mentions 整合文档, 合并多份讲义, 长文档净化, 培训录音转文字, 讲座视频转写, mp3/mp4 转 markdown, 视频抽关键帧, 多份 markdown 合并, .doc 课程稿转录, XMind 大纲, 生成讲义 HTML, 电商术语校验, 同音 ASR 误听修正, ASR 错词纠正, 通顺化重写, 删除时间戳, 清除粗口, 删除讲师角色说明, 长文体例改写（零课程/讲师框架词）, 标题分级编号, 笔记质量深度优化, 关键帧裁剪与插入（Phase 1.8：抽帧/评分/裁剪/注入 H3 段首/8 张硬上限/单图 200KB/加图/配图/crop）, 视频无演示帧改排版补救（Path G）, 中文标点全角规范化（Step 1.5）, markdown 表格污染巡检, LLM 精炼阶段(去口语/拆长段/列表化, 六重守恒校验), 语境级 ASR 误听审查(asr_context_audit), 长正文分组小标题(group_headings), G20/G21/G22 质量门禁(check_quality_gates). 内置硬门禁：标题两级骨架（H3 密度与 H4 局部密度）、章节实质资产、总结与行动建议章节、讲师/学员角色前缀清除、半角标点归零、术语校正先于 LLM 净化、中间产物落 AV_DIR/tmp、交付目录三选一。Do NOT load for single-clip video watching (use claude-real-video), one-off summary, small doc edits, or anything handled by docx/pdf/officecli.
metadata:
  short-description: 多格式输入(音视频+文档+导图) → 文本 + 净化 + 通顺化 + 合并 + HTML + ASR 质量 4-pass 检查(含 markdown 结构巡检) + v4.20 Path G 排版补救 + v4.21 CN 中文标点规范化(NO-HALF-WIDTH-PUNCT-IN-CN-CONTEXT) + v4.18 LLM 语义优化(含 10 条规约) + v4.22 音视频处理内存硬上限(memory_guard) + v4.24 结构重排(Phase 2.5 / H3 两级骨架 / 标题去场次标签) + v4.25 目录规约与长文体例(Step 0.5 OUT 三选一 / 中间件与脚本固定 AV_DIR/tmp / NO-COURSE-LEXICON 零课堂框架词) + v4.26 LLM 精炼阶段(refine_stage.py / 六重守恒校验) + v4.26 有序列表编号连续性修复 + v4.27 长段落口径检查 + 目录锚点静态/交互式验收(Edge CDP) + 人工通读工序 + v4.28 图文并茂路线(inline SVG/figure 透传 + 图元元数据契约) + v4.29 图元库(render_figures.py / check_visual_diversity.py) + v4.30 双产物 recap(--recap / check_recap.py R1–R7) + v4.31 纯 CSS 交互层(R8 零脚本) + v4.32 标题编号公共工具(HEADING_NUMBER_FORM) + v4.33 图形表达力 16 族 + v4.34–v4.35 门禁加固(V12 / R10–R12) + v5.1 P9 图示表达力(24 族 / 主题 token / 契约 v2 / V13–V17) + v5.2 逐图主题 + 图号交叉引用 V18 + 交互族逐图定制形态 + v5.6 语境级 ASR 误听审查(asr_context_audit) / 长正文分组小标题(group_headings) / 质量门禁 G20–G22(check_quality_gates) + v5.10 recap 去套话生成器 + R14/R15 强调密度与重复度门禁 + v5.13 窄屏图元可读性(≤768px 图元横向滚动 + SVG 宽度下限 900px) + v5.14 recap 窄屏图元可读性(≤768px recap 图元横向滚动 + SVG 宽度下限 900px) + v5.15 全文版头部总览图元纳入必跑流程(figspec_overview 生成 + merged spec 概览末位 + V21 门禁)
  version: 5.15.0
  license: see-license-file
  allowed-tools: Read Bash Edit Write Glob Grep python
---

# long-doc-processor v5.15

> **v5.15 重大变更**（2026-12-28「全文版头部总览图元纳入必跑流程」沉淀）：
> v5.11–v5.14 已交付总览图元能力（生成器 `figspec_overview.py` / 渲染族「总览」/ 门禁 V21 / 暗色与窄屏），
> 但**只写在变更记录与脚本表里，没有写进三条流程约束** ⇒ 新项目照流程跑会漏掉头部信息图（老草项目即如此）。
> 本版把总览图元写进**强制流程**：
> 1. **三段式总流程 Phase 3**（见下文）新增「全文版头部总览」分支：`figspec_overview.py` 生成 →
>    与 `figspec_long.py` 的长图 spec **合并**（概览图元附在 `figures` **末尾**）→ `render_figures.py --spec ...
>    --replace --number-figures` → `add_fig_index.py --spec ...` → `markdown_to_html.py`。
> 2. **必做清单新增第 6 步**：全文版笔记（非 recap）渲染 HTML 前，必须产出并合入头部总览图元；
>    缺失 ⇒ 视为任务未达标（`check_visual_diversity.py` 的 V21 同时判红）。
> 3. **合并顺序硬约束**：概览图元必须排在长图 spec `figures` 数组**末尾**（`add_fig_index.py` 的图表索引
>    按序号对齐正文图号）；概览走 `placement: "head"` 自动注入 H1 后、首个 `##` 前，**不占图号**。
> 4. **老草实战连带修复两处**：① 关系机制族（`render_figures.py` `svg_mechanism`）短边标签移到节点框**下方**基线 `cy+34`（原 `cy-16` 落在节点框带内会盖住节点文字，上移又会撞跨节点弧线）、节点长标签折行宽度 `8 → 6`（原 9–10 字单行溢出 118px 节点框）；② 内置错词表 `references/asr_corrections.yaml` 新增固定术语规则 `AM人群 → L人群（忠诚人群）`。
> 5. 其余为流程文档 + 老草项目实战补图（`G:\study\2026-12_智篆` 已按新流程补总览图元并应用上述纠错）。
>
> **v5.14 重大变更**（2026-12-28「recap 窄屏图元可读性」沉淀）：
> recap 页（短摘要）的图元在窄屏（≤768px）下同样**不再被压到看不清**：图元容器可横向滚动，
> 图内 SVG 保持固有宽度（≥900px）⇒ 文字按设计字号显示，页面本身仍零横向溢出。
>
> 1. **recap 侧窄屏 CSS**（`scripts/markdown_to_html.py` 的 `RECAP_CSS`）：`@media screen and (max-width: 768px)` 下
>    `body.recap .fig-v-custom { overflow-x: auto; }` + `body.recap .figbox .figsvg { min-width: 900px; }`。
> 2. **作用域收口**：只作用于 recap 页（`body.recap`）⇒ 长文页窄屏规则不动；`screen` 媒体查询 ⇒ 打印不受影响；
>    零 JS；**不触碰 `#rc-theme` 手动开关与任何 `--rc-*` 颜色变量**（约束 B 的解除边界）。
> 3. **实测**（Edge 无头 + 同源 iframe 真视口探针，明态/暗态各一轮）：recap 375 / 420 / 768 视口
>    **页面横向溢出 = 0**；rc-01（866×140）渲染 900px（1.039×，有效字号 15.6px，修复前 4.8px）；
>    rc-05（900×190）渲染 900px（1.0×，12px，修复前 3.7px）；rc-02/03/04（HTML 卡片族）零溢出。
> 4. **长文页窄屏暗态复验**（棒 7 附带）：375 / 420 / 768 视口 `prefers-color-scheme: dark` 下
>    暗色层生效（页底 rgb(20,24,31) / 文字 rgb(223,230,238) / 图元底 rgb(23,28,36) / SVG 文字转亮色），
>    **横向溢出 = 0**，图元有效字号与明态一致；800px 宽屏暗态同样正常。
> 5. **新增静态守卫** `tests/test_narrow_recap.py`（5 例：窄屏块存在 / 规则限定 `body.recap` / 下限 900px /
>    块内零脚本 / 不改 `color-scheme` 与 `--rc-*`、不碰 `#rc-theme`）；并放宽 `tests/test_narrow_figures.py`
>    的「横向滚动只出现在窄屏块内」口径为**两块**（长文页 + recap 页）。
> 6. **口径提示**：本变更只影响 recap 页 HTML 字节；长文页 `_final.html` 逐字节不变。
>
> **v5.13 重大变更**（2026-12-28「窄屏图元可读性」沉淀）：
> 窄屏（≤768px）下全文版笔记的图元**不再被压到看不清**：图元容器可横向滚动，
> 图内 SVG 保持固有宽度（≥900px）⇒ 文字按设计字号显示，页面本身仍零横向溢出。
>
> 1. **窄屏 CSS**（`scripts/markdown_to_html.py` 共享 CSS）：`@media screen and (max-width: 768px)` 下
>    ① `.fig-v-custom` 与概览 figure 设 `overflow-x: auto`（图元容器可横向滚动）；
>    ② 图元 SVG 设 `min-width: 900px`（= 最宽图元的固有宽度 ⇒ **任何图元都不再被缩小**）。
> 2. **三重作用域收口**：① `body:not(.recap)` ⇒ **recap 页的手动主题开关机制完全不受影响**；
>    ② 只用 `screen` 媒体查询 ⇒ **打印不受影响**；③ **零 JS**（纯 CSS，无脚本、无新依赖）。
> 3. **实测**（Edge 无头 + 同源 iframe 真视口探针）：375 / 420 / 768 视口**页面横向溢出 = 0**；
>    概览图保持 900px 固有宽（最小有效字号 13px，修复前约 5–6px）；900×190 族 12px（修复前 8.5px）；
>    **800px 宽屏行为零变化**；**recap 页交付物逐字节未变**。
> 4. **新增静态守卫** `tests/test_narrow_figures.py`（6 例：窄屏查询 screen-only / 概览 900 /
>    通用下限 900 / 规则全部限定长文页 / 横向滚动只出现在窄屏块内 / 窄屏块无脚本）。
> 5. **口径提示**：共享 CSS 变更 ⇒ 该技能产出的**所有长文页** HTML 字节都会变（新增窄屏规则）；
>    **recap 页逐字节不变**（v5.12 起同口径）。
>
> **v5.12 重大变更**（2026-12-28「全文版页面级暗色 token 层」沉淀）：
> 全文版笔记页**自带暗色主题**：OS 深色偏好下整页（含头部总览图）自动切暗色，
> 浏览器「强制暗色」下不再出现「深色页 + 刺眼白块图元」。**渲染器零改动**（图元颜色只走 token）。
>
> 1. **长文页暗色层**（`scripts/markdown_to_html.py`）：`@media (prefers-color-scheme: dark)` +
>    作用域 `body:not(.recap)` ⇒ **recap 页的 `#rc-theme` 手动开关完全不受影响**；
>    长文页另加 `<meta name="color-scheme" content="light dark">`（**recap 页不加**）。
> 2. **暗色 token 齐套**：34 个 `--ldp-*` + 9 个 `--fig-*` 全部给暗色取值；
>    页面骨架与 `.fig-inter-*` 交互族原本写死的色值逐条给暗色版本。
> 3. **新增门禁 V22**（`scripts/dark_token_gate.py`，挂在 `check_visual_diversity.py` 末尾）：
>    ① 长文页声明明暗两态（recap 页不得有）；② 暗色块作用域**逐条**隔离到长文页、
>    源序晚于主题预设、token 规则同时命中 figure 级主题预设；
>    ③ 暗色 token 集合与亮色 `:root` **完全一致**；④ 亮色 CSS 里所有硬编码色选择器**逐条覆盖**。
> 4. **约束解除（授权记录）**：原 Gotchas v4.30「不带 `--recap` 时长文 `_final.html` 逐字节不变」
>    与 v4.31「暗色模式别改共享 CSS」**两条现行规定被解除**（用户 2026-12-28 拍板走方案①）。
>    现口径：**recap 路径仍逐字节不变**；长文页的 `<head>`（CSS 暗色层 + color-scheme meta）会变，
>    **正文与图元字节不变**。
> 5. **门禁现状**：`check_visual_diversity.py` **V1–V22**（新增 V22）。
>
> **v5.11 重大变更**（2026-12-28「全文版头部信息图」沉淀）：
> 全文版笔记的头部新增一张**总览**图元：读者 15 秒内拿到核心论点 / 关键数字 / 要点 / 主线路径，
> 且**每一条内容都落到原文的逐字依据**（聚合图元**不占图号** ⇒ 正文图号与交叉引用零位移）。
>
> 1. **新增族「总览」**（`scripts/render_figures.py`，共 **25 族**）：四层结构
>    （L1 结论条 / L2 数字带 / L3 要点卡 / L4 主线路径）；颜色只走 `var(--ldp-*)` token
>    （V16 零硬编码色值 ⇒ 页面给暗色 token 即自适应；**v5.12 起全文页已有暗色层**，见上）；
>    几何用 `scripts/fig_layout_geom.py` 估算（V20 不出画布、不重叠）。
> 2. **新增 `scripts/figspec_overview.py`**（生成器）：提示词 → 规范化 → 校验 → 重试四段式；
>    每条内容带 `basis`（原文**逐字**），取不到 ⇒ **逐条丢弃**（宁缺毋滥）；
>    条目里的数字必须出现在自己的 basis 内（拦截数字漂移）；图注只按指标单位派生，不编造时间窗。
> 3. **新增 `scripts/overview_gate.py` + 门禁 V21**（`check_visual_diversity.py` 挂载）：
>    「聚合图元逐项有据」—— 每条 basis 逐字命中源文、数字不漂移、条目数在上限内、
>    caption / insight 不含处理过程话术；阈值从 `figspec_overview.LIMITS` **import**（单一来源）。
> 4. **V18 增窄口子**：带 `data-visual-role="overview"` 的图元豁免「未编号图元」与「必须被正文引用」，
>    反向约束「全文**仅 1 个** + 必须在**第一个 `<h2>` 之前**」⇒ 豁免口子不放开混编。
> 5. **门禁现状**：`check_visual_diversity.py` **V1–V21**（新增 V21）。

> **v5.10 重大变更**（2026-12-28「recap 去套话 + 强调密度 / 重复度门禁」沉淀）：
> recap 的两类质量问题进入**可判定**阶段：生成侧不再吐套话，产物侧有门禁兜底。
>
> 1. **生成侧去套话**：新增 `scripts/recap_style_policy.py`（套话单一策略：字面串 + 带插入语的正则模板，
>    命中判定 / 清洗 / 提示词清单三处共用）；`scripts/figspec_recap.py` 的 `MOD_PROMPT` 增加
>    「禁用清单」与「洞察必须是新判断、不得复述摘要或引述」两条；兜底文案由模板句改为**内容型**
>    （摘要取原文首句带事实的句子；洞察**留空**，宁缺毋滥 —— 空洞察不落占位块）。
> 2. **门禁补 R14/R15**：新增 `scripts/recap_density_gate.py`（阈值常量集中在此，改口径必须重新标定），
>    接入 `scripts/check_recap.py` ⇒ **R1–R15**。
>    R14 **强调密度**：强调块（引述 + 洞察 + 图下结论）字数 /（强调 + 叙述）≤ 55%，总字数 < 400 ⇒ SKIPPED；
>    R15 **重复度**：同 module / 跨 module 的强调块两两、强调块 vs 叙述段不得字符级近重复
>    （SequenceMatcher ≥ 0.75 或 bigram Jaccard ≥ 0.60）。
> 3. **阈值标定**：三胖 v57 **改前（反例 60.4%，含 seq=0.98 / jac=0.90 逐字复读）**与
>    **改后（正例 48.0%，最高 seq=0.33 / jac=0.09）**两份真实 recap HTML 双样本标定，两侧余量均 ≥ 5 个百分点。
> 4. **回归测试**：`tests/test_recap_density_gates.py`（10 例）+ `tests/test_recap_generator_style.py`（6 例）；
>    全量 `pytest tests/` = **1085 passed / 0 failed**（82.53 s）。

> **v5.6 重大变更**（2026-12-27「全文版质量优化：去口语化 / 语境级 ASR 误听纠正 / 长正文分组小标题」沉淀）：
>
> 1. **新增 S1 `scripts/asr_context_audit.py`**（语境级 ASR 误听审查）：候选挖掘（已知错词表 / 术语近邻编距 1 / 低频数字共现 / 术语共现异常）→ LLM 逐候选语境判定（`from/to/confidence/evidence/reason`）→ 双证据门槛（`confidence=high` + 硬证据 + 数值 token 守恒 + 跳过标题与代码块）才自动改，其余进 `tmp/asr_todo_listen.md`「待回听」；已改词条回写项目级 `asr_corrections.yaml`。
> 2. **新增 S2 `scripts/group_headings.py`**（长正文分组小标题）：叶子节连续散文段 > 6 段或正文 > 900 字 ⇒ LLM 切 2–4 组、生成 8–18 字观点型标题、补 1–2 句 intro、同层级拆分 + 重编号（H4 叶拆 H4 兄弟 / H3 叶拆 H4 / H2 叶拆 H3，不新增 H5）；正文逐字守恒。**必须在 `refine_stage --mode chunk` 之前执行**。
> 3. **新增 S4 门禁 G20–G22**（`scripts/check_quality_gates.py`，挂入 `verify_all.py`）：`G20_ASR_SUSPECT`（疑似误听词零命中，内置 + 项目错词表带 `context` ±50 窗口，todo「必须修」零命中）/ `G21_SECTION_PARAGRAPHS`（叶子节散文段 ≤ 8 且正文 ≤ 1,200 字）/ `G22_ORAL_RESIDUE`（`ORAL` + 扩展口语词零命中、行首时间戳零命中）；代码围栏豁免。
> 4. **流程顺序**：S1 → S2 → `refine_stage --mode chunk`（全量，不可跳过）→ `--mode long` → 既有收尾 → G20–G22 → 人工通读。
> 5. **测试**：`tests/test_asr_context_audit.py` / `tests/test_group_headings.py` / `tests/test_quality_gates_g20_g22.py`。

> **v5.1 / v5.2 重大变更**（2026-12-25「P9 图示表达力 v5.1 + 逐图定制 v5.2」沉淀）：
> v4.33 把图族从 8 族扩到 16 族；v5.1 P9 再把**深提炼 + 逐图定制**做到契约层，v5.2 K/L 补齐
> **逐图主题、图号交叉引用、交互族形态、图注去过程化、版式防重叠**。门禁现状：`check_visual_diversity.py` **V1–V20**、
> `check_recap.py` **R1–R15**。
>
> 1. **新增 `references/figure-contract.md`**（契约 v2）：`data-visual-type` 承载「族名｜形态说明」（全角竖线），
>    另出 `data-visual-design`（形态说明尾串）；`sources` 多段引述用 `" / "` 连接；`insight` 结论段。
> 2. **新增 8 族图元**（`scripts/render_figures.py`，**共 24 族**）：阶梯递进 / 闭环流程 / 汇流机制 /
>    辐射拓扑 / 卡片矩阵 / 实比柱 / 上下文块 / 路径链；形态变体（shape 驱动）与主题 token
>    （`default` / `industrial` / `aviation` / `warm`）落生成侧。
> 3. **门禁扩面**：`check_visual_diversity.py` 新增 **V13–V17**（v5.1 P9；V13–V16 只对
>    `data-visual-design` 非空的新契约图元生效，V17 溯源逐段对所有图元生效且只放宽不收紧）；
>    v5.2 K 新增 **V18 图号交叉引用**（仅当文档存在编号图元）；v5.5 新增 **V19 备注去过程化**（图注/结论段不得写处理过程话术）；V4 类型多样性**改按族名统计**
>    （`data-visual-type` 拆「｜」取族名前缀）。
> 4. **v5.2 K/L 逐图定制**：逐图 `theme` → `figure` 加 `ldp-theme-<名>` 类；图号 `fig-N` +
>    `a.fig-ref` 交叉引用；交互族按 shape 驱动**标签页 / 翻面 / 清单**三种纯 CSS 形态（零脚本不变）。
> 5. **recap 门禁补齐**：`check_recap.py` **R1–R15**（R3 与 V2/V17 同口径：整串优先、否则按 `" / "` 拆段逐字；v5.4 补 R13 引文质量）。
> 6. **回归测试**：`tests/test_figure_depth_gates.py` / `test_figure_depth_theme.py` /
>    `test_figure_interactive_variants.py` / `test_figure_ref_theme.py`。

> **v4.33 重大变更**（2026-12-18「图形表达力 · 对标 AI 录音笔 recap」沉淀）：
> v4.32 修的是"门禁盲区"；本轮修的是**用户直接看得到的差距** —— 整篇文章的配图
> 相比用户提供的 AI 录音笔参考**"差距很大"**。
>
> 1. **取证与定位**：参考样本（AI 录音笔 recap，4 页）= 58 figure / 27 inline SVG /
>    100% 带 `data-visual-*`，版式类名 `tl-item` `ms-col` `cbar` `pace-bar` `br-card`
>    `para-vs` 等；而 v4.32 只有 **8 族**基础图元 ⇒ 差距在**图族丰富度 + 版式密度**，
>    **不在"有没有图"**。⇒ 不能只加数量，要加**版式**。
> 2. **新增 8 族图元**（`scripts/render_figures.py`，共 16 族）：
>    配速条 `.fig-pace` / 并置对比 `.fig-para` / 多栏裁定 `.fig-ms` / 比例柱 `.fig-cbars` /
>    步骤卡 `.fig-steps` / 话术拆解 `.fig-rev` / 情境卡 `.fig-ctx` / 分支卡 `.fig-br`。
>    全部为**卡片化 + 语义色 + 高密度**版式（一次一屏看完），CSS 落在
>    `scripts/markdown_to_html.py` 的 `BASE_CSS`（长文与 recap 共用）。
> 3. **自动发现扩面**：有序列表**无箭头** ⇒ 步骤卡；「标签：说明」无序列表 ⇒ 情境卡。
>    其余 6 族**只走显式 `--spec` 契约**（自动发现容易把普通段落误判成图）。
> 4. **新增回归测试** `tests/test_figure_families.py`（10 例：注册 / 渲染类名 + 5 属性 +
>    图注 / 最小规模门槛 / 自动发现分流）。
> 5. **契约文档**：`references/figure-grammar.md` 新增 §14（8 族 data 契约 + 版式类 +
>    产出方式），§10 自动发现优先级同步更新。
>
> ⚠️ **判据**：图形表达力不看"图有几张"，看**每张图承载多少信息、能不能一屏读完**。

> **v4.32 重大变更**（2026-12-18「实战验收 · 三处门禁盲区」沉淀）：
> v4.31 补交互层；本轮是**真实项目跑出来**的三处缺陷 —— 都是「门禁没盖住」型，不是「功能没做」型。
>
> 1. **标题编号公共工具** `scripts/heading_numbering.py`：把"剥旧编号"从各脚本里的
>    单条贪婪正则，升级为**两条互斥规则**（R1 多级号+空白 / R2 整数+分隔符+非数字）。
>    贪婪正则 `\d+(?:\.\d+)*\s*[.．、:：]\s*` 在 "2.1 AI 页面操作点击" 上会**回溯**成 "2."
>    ⇒ 残留 "1 AI 页面操作点击"；无空白版还会把 "3.5G 时代" 剥成 "G 时代"。
>    `restructure_outline.py` / `renumber_headings.py` 均改为委托该工具。
> 2. **新增门禁 `HEADING_NUMBER_FORM`**（`scripts/verify_all.py`，第 18 条规则）：
>    检三类形态问题 —— **双编号残留**（"2.1 1 页面点击"）/ **编号层级不符**（H3 写成 "2 标题"）/
>    **编号序列异常**（H2 不连续递增、H3/H4 未在父级内从 1 起算）。
>    此前 `verify_all` **完全不查编号形态** ⇒ 双编号残留可全量放行。
> 3. **`render_figures.esc()` 转义换行**：`html.escape` 不转义 `\n` ⇒ 跨行溯源句让 `<figure>` 标签断行
>    ⇒ `markdown_to_html.collect_raw_block()` 遇标签内空行放弃透传 ⇒ **整个图块被 HTML 转义**。
>    现在 `\r\n|\r|\n` → `&#10;`（在 `html.escape` 之后做，避免二次转义）。
> 4. **流程图 z-order 修正**：`svg_flow()` / `svg_mechanism()` 改为**先画连线、后画框/节点**
>    ⇒ 连线压在框**后面**（此前箭头线盖在框上）。
> 5. **新增规约 61 `HEADING-NUMBER-FORM`** + `references/qa-gates.md` Phase 3 增补；
>    新增回归测试 `tests/test_heading_numbering.py`（21 例）。
>
> ⚠️ **实战来源**：2026-12-18「低价引流」项目（`G:\study\阿伟低价引流`）全量跑通后，
> 暴露「H2 编号双重残留 + 图元整块被转义 + 箭头压框」三类真实缺陷 ⇒ 回流成上述三处修复。

> **v4.31 重大变更**（2026-12-17「P3 交互组件 · 纯 CSS 落地」沉淀）：
> v4.30 让同一份素材出**两份产物**；本轮给 recap 产物补上**交互层** —— 但**零脚本**。
>
> 1. **纯 CSS 交互（4 项）**：折叠 PART/module（骨架指令 `<!-- fold -->`，渲染成 `details.fig-fold`）、
>    目录展开收起（`details.toc-fold`，**内层仍是 `<div class="toc">` ⇒ R4 不受影响**）、
>    明暗主题（`checkbox + :has()` 切 RECAP_CSS 变量层）、双态切换（`figure.fig-toggle`）。
> 2. **`scripts/check_recap.py` 新增 R8「零脚本纪律」**：禁内联事件属性（`onclick=` 等）与 `javascript:` URL；
>    **R5 一行未改**（仍禁 `<script>`）⇒ R5 + R8 合起来 = 完整的零脚本约束。
> 3. **长文路径零污染**：`RECAP_CSS` 只在 `--recap` 时拼进 `<style>`，
>    **不带 `--recap` 时长文 `_final.html` 不受 recap 影响**（已回归验证）。
>    ⚠ **v5.12 起本条口径收窄**（经用户 2026-12-28 授权走方案①）：共享 `CSS` 里新增了长文页暗色层
>    ⇒ **长文与 recap 两类页面的 HTML 字节都会变**；不变的是「recap 的视觉与交互」（暗色层作用域
>    `body:not(.recap)`，`RECAP_CSS` 一行未改）与「长文正文 / 图元内容」。
> 4. **交互族契约实装**：`references/figure-grammar.md` §9 从「P3 预留」改为实装契约（折叠 / 切换）。
> 5. **明确划线**（纯 CSS 做不到，需另立提案）：真·试算滑杆、对话逐句重放。
>
> ⚠️ **为什么不用 `<script>`**：recap 是**可分享的单文件**（微信/邮件转发、PDF 导出、移动端阅读）；
> 部分渠道会剥离脚本 ⇒ 交互静默失效而读者以为坏了。零脚本是可分享性的前提，不是洁癖。


> **v4.30 重大变更**（2026-12-15「双产物 · recap 落地」沉淀）：
> v4.29 让长文能**长出图元**；本轮让同一份素材能出**第二份产物** —— recap（智能转写式摘要）。
>
> 1. **新增 `references/recap-spec.md`**：recap 产物规格 —— 四级骨架（kicker / hero / lede / chips /
>    PART / module）+ 4 种正文语义块 + 两类产物的关系表 + 流水线 + 反模式。
> 2. **`scripts/markdown_to_html.py` 新增 `--recap`**（**默认关闭**）：打开后渲染 recap 骨架
>    （`.kicker` / `.hero-title` / `.lede` / `.chips` / `.part` / `.module` /
>    `blockquote.q` / `blockquote.dim` / `blockquote.ins` / `strong.k`）。
>    **不带 `--recap` 时长文 `_final.html` 的输出逐字节不变**（v4.30 已回归验证）。
> 3. **新增 `scripts/check_recap.py`**：recap **独立门禁** R1–R7（零位图 / 图元多样性 / 溯源有效性 /
>    目录锚点 / 单文件自包含 / 骨架完整 / 语义块密度），任一不过退出码 1。
> 4. **新增规约 57 `RECAP-INDEPENDENT-GATE` / 58 `RECAP-SKELETON-COMPLETE` /
>    59 `RECAP-SELF-CONTAINED` / 60 `RECAP-SOURCE-TRACEABILITY`**；
>    `references/qa-gates.md` 新增「Phase 4 · recap 产物」7 项。
> 5. **新增回归夹具** `tests/regression_cases/sample_recap.md` + `sample_recap_source.md`
>    （recap ↔ 原文对照），供流水线自检。
>
> ⚠️ **recap 与 v4.26 六重守恒（数值/术语零丢失）语义冲突** —— recap 是**提炼**。
> ⇒ recap 必须走**独立门禁**，**绝不能**拿 refine 的守恒门禁去卡 recap；两套门禁互不干涉。

> **v4.29 重大变更**（2026-12-15「图元库 + 图生成器落地」沉淀）：
> v4.28 把渲染层的透传缺陷修好了、并定下了图元契约；本轮把契约变成**能跑的工具**。
>
> 1. **新增 `references/figure-grammar.md`**：8 族图元（时间线 / 对照 / 流程 / 账本铭牌 / 分层架构 /
>    关系机制 / 叙事块 / 交互）的 **JSON 数据契约 + 渲染实现 + 自动发现规则 + 何时不用 + 反例**。
> 2. **新增 `scripts/render_figures.py`**：从 cleaned.md 的表格 / 有序列表 / 年份段落**自动提升**为图元，
>    产出 `<figure class="figbox" data-visual-*>` 块；`data-visual-source` **自动填成源文逐字子串**，
>    **填不上就不出图**（宁缺毋滥）。`--spec` 支持显式契约（关系机制 / 叙事块）。
> 3. **新增 `scripts/check_visual_diversity.py`**：图元质量门禁 —— 元数据完整性 / 溯源有效性 /
>    图注覆盖率 / 类型多样性（单一类型 ≤60%）/ id 唯一性 / 零位图，任一不过退出码 1。
> 4. **新增规约 54 `VISUAL-SOURCE-TRACEABILITY` / 55 `VISUAL-TYPE-DIVERSITY` /
>    56 `VISUAL-CAPTION-COVERAGE`**；`references/qa-gates.md` 新增「Phase 3 · 图元质量」6 项。
> 5. **顺带修复 `scripts/markdown_to_html.py` 的单行表格死循环**：`render_table()` 对「只有一行」的
>    伪表格返回 `("", start)` ⇒ `i` 不前进 ⇒ 渲染器**死循环**（本轮实测复现）。现退化为普通段落。
> 6. `markdown_to_html.py` 补齐图元 CSS（`.figbox` / `.fig-two` / `.fig-ledger` / `.fig-layers` /
>    `.fig-narrative` / `.fig-note`）。

> **v4.28 重大变更**（2026-12-15「微信输入法 AI 录音笔 recap 取证 → 图文并茂路线」沉淀）：
>
> 1. **修复 `scripts/markdown_to_html.py` 的原始 HTML/SVG 转义缺陷（阻塞级）**：原实现对每行无条件
>    `escape()` ⇒ Markdown 里的 `<svg>` 变成可见的 `&lt;svg…` 文本，`references/path-g-typography-fallback.md`
>    §4.4 宣传的「SVG inline 流程图」**根本渲染不出来**（实测 `grep -c "<svg"` = 0）。
>    新增 `collect_raw_block()`：allowlist 标签（`svg/figure/figcaption/details/summary/div/section/article/table/…`）
>    独占成块时原样透传（块内含 `<script` 则不放行）。
> 2. **新增规约 53 `NO-ESCAPED-INLINE-SVG`** + `scripts/verify_html.py` **第 25 项**判红（代码块内源码不计）；
>    `references/qa-gates.md` Phase 3 由 9 项 → **10 项**。
> 3. **新增 `references/editorial-grammar.md`**：编辑语法（kicker / lede / PART / 引述块 / 旁注 / 洞察块）与
>    图形元数据契约（`data-visual-id/type/title/relation/source`）—— 图**必须**声明依据哪句原话。
> 4. **新增 `optimization-plan-v4.28-2026-12-15.md`**：基于 4 份微信输入法 recap 实测的路线图
>    （P0 透传修复 → P1 图元库 8 族 + 图生成器 → P2 双产物 `_recap.html` → P3 交互组件）。
> 5. 核心不变量新增 1 条：**「有图」不等于「有表达力」** —— 图形必须有类型、关系与**可溯源的依据**；
>    零位图的矢量路线与既有位图路线（8 张 / 200KB 上限）**并存**，不互相替代。

> **v4.27 重大变更**（2026-12-09「长段落口径检查 + 目录锚点交互验收 + 人工通读工序」沉淀）：
> 上一版把 LLM 精炼流水线沉淀下来了，但**验收侧还有三块缺口**：长段落统计口径会出假阳性、
> 目录锚点只做了静态断链检查、以及**机器守恒替代不了人读一遍**。本轮补齐。
>
> 1. **新增 `scripts/check_long_paragraphs.py`**：长段落**三分口径**统计 —— 散文段 / 列表项 / 表格行**分别**计数。
>    修掉「按空行切块、整体算长度」的假阳性（一个 6 条的列表组被算成 400 字的「长段落」，
>    曾误报「还有 11 个长段落」，真实只有 1 处）。只有**散文段**超长判红。
> 2. **新增 `scripts/check_html_anchors.py`**：HTML 目录锚点 / 标题层级 / 表格图片数的**静态**检查，
>    有断链即判红。
> 3. **新增 `scripts/edge_interactive_check.mjs`**：**交互式**目录锚点验收 —— 用 **Edge + CDP** 真实
>    `click` 每个目录锚点，逐条确认「目标存在 / hash 正确 / 页面确实滚动 / 目标进入视口」。
>    静态断链检查**不能替代**它（静态只证明 id 存在，证明不了点得动）。
> 4. **修复 `scripts/markdown_to_html.py`**：补 `scroll-behavior: smooth` + 标题 `scroll-margin-top`
>    （原先锚点跳转是瞬移，且标题会被吸顶栏遮住）；配套 `scripts/verify_html.py` **第 24 项**判红。
> 5. **新增规约 50 `REFINE-HUMAN-READABILITY`** / **51 `LONG-PARA-CALIBER`** / **52 `ANCHOR-INTERACTIVE-CHECK`**；
>    `references/refine-stage.md` 新增 §8「人工通读工序」；`references/gotchas.md` 新增 2 节共 8 条坑。
> 6. **核心不变量新增 2 条**：① **机器守恒 ≠ 人读得通**（LLM 精炼后必须人工通读一遍）；
>    ② 长段落统计口径必须三分（散文段 / 列表项 / 表格行）。
> 7. `qa-gates.md` Phase 3 由 8 项 → **9 项**（新增第 24 项），并新增「Phase 3 目录锚点交互式验收 · 4 项」与
>    「Phase 2.7 人工通读 · 4 项」两节。
>
> **v4.26 重大变更**（2026-12-09「LLM 精炼」需求沉淀：用户反馈「口语化仍重、不够精炼、罗嗦」，
> 并在浏览器验收时暴露「有序列表编号从 1 重新开始」的渲染缺陷）：
>
> 1. **新增 `scripts/refine_stage.py`**（Phase 2.7 LLM 精炼阶段，两个模式）：
>    `--mode chunk` 按 H2/H3 切块做全量改写（去口语 / 提炼核心点 / 拆长段 / 列表化 / 结论先行）；
>    `--mode long` 只压缩仍超长的散文段落。
>    H4 标题与表格是**受保护片段**（表格抽出成 `[[TABLE_n]]` 占位符送出、原样贴回）；
>    **六重守恒校验**：① 数值 token ② 关键术语 ③ H4 集合与顺序 ④ 表格占位符
>    ⑤ 课堂框架词/口语填充词零命中 ⑥（long 模式）每段 ≤ limit 字且不长于原文；
>    任一不过 → 带问题重试一次 → **仍不过回退原文**（绝不静默丢信息）。
> 2. **新增 `references/refine-stage.md`**：提示词全文、守恒口径、失败回退、长段落统计口径、6 条踩坑。
> 3. **新增规约 48 `REFINE-CONSERVATION`**（精炼阶段守恒）+ **规约 49 `OL-NUMBERING-CONTINUOUS`**。
> 4. **修复 `scripts/markdown_to_html.py` 的有序列表编号缺陷**：原实现在**任何空行处**切断列表，
>    于是 Markdown 的 `1.` / 空行 / `2.` 被渲染成两个 `<ol>`，浏览器里**每项都从 1 重新编号**。
>    新实现：空行处向前看，若下一个非空行仍是**同类**列表项则列表继续（CommonMark 语义）。
>    配套 `scripts/verify_html.py` **第 23 项**（相邻 `<ol>` 块 ⇒ 判红）。
> 5. **规约清单 / qa-gates / SKILL.md** 同步登记；`qa-gates.md` 新增 Phase 2.7（6 项）。
> **v4.25 重大变更**（2026-12-09「长文体例」需求沉淀：成品不得提及「课程 / 讲师」，以**一篇长文**的形式交付）：
>
> 1. **新增规约 `NO-COURSE-LEXICON`**（规约 47）：成品全文（含 H1 / 标题 / 正文）零课堂框架词
>    —— `课程 / 讲师 / 讲课 / 课堂 / 授课 / 同学们 / 学员 / 分享者 / 本次课 / 本节课 / 本次分享 / 开场白 / 教学策略`；
>    软提示词（`答疑 / 开场 / 本次 / 教学 / 课时`）只提示不判 FAIL，需人工确认。
>    门禁实现在 `scripts/verify_all.py`（v4.25 新增第 17 条规则），豁免：代码块 / `LDP_ALLOW_COURSE_LEXICON=1`。
> 2. **新增 `references/content-rules.md` §9「长文体例」**、**`references/purification-prompt.md` §12**、
>    **`references/phase-1.7-semantic-pass.md` 规约 7**、**`references/qa-gates.md` Phase 2.6**：
>    标题即论点、不写自我介绍段、口语转书面、第一人称与普通动词保留。
> 3. **落地方式 = 定点改写**：定位框架词所在行 → 逐条改写标题/句子 → 残留扫描。
>    ❌ 禁止 `sed -i 's/课程/ /g'`（误伤「推广课程 / 课程表」等专有名词并破坏语义）；
>    ❌ 禁止为了去框架词整节删段（丢信息，违反守恒）——改的是表述层，数值 / 术语 / 案例必须 100% 守恒。

> **v4.24 重大变更**（2026-10-28 阿呆万相台无界 2 天课程笔记暴露「H3 扁平化」结构性缺陷）：
>
> **问题**：19.4 万字符的 2 天课程笔记产出 **434 个 H3 / 0 个 H4**，
> 平均每章 72 个 H3（第 1 章 138、第 2 章 163），每个 H3 只有 1–3 段正文。
> 阅读时无法建立层级认知，目录长达数百行。根因不是 LLM 偷懒，而是**门禁把 H4 事实上锁死**：
> `H4_PER_H3_MAX ≤ 3` + `H4_TOTAL_MAX ≤ 50`（全文绝对上限，与文档规模无关）
> ⇒ 400+ 知识点要落位就只能全部压平成 H3；再叠加 `NO_SINGLE_SUBHEADING`
> 「H3 下只挂 1 个 H4 且无引言即 FAIL」，等于禁止「一个 H3 带一个 H4」。
>
> 1. **新增 `scripts/restructure_outline.py`**：结构诊断 → 导出逐章分组清单 →
>    校验并应用 LLM 分组计划（`--audit` / `--plan-out` / `--apply-plan`）。
>    守恒校验覆盖并集完整、无重复、无遗漏、章节归属、序号递增、组数上限。
> 2. **新增 `references/phase-2.5-restructure.md`**：Phase 2（合并）之后、
>    Phase 3（渲染）之前的独立阶段。触发条件 = `--audit` 报 H3 超预算。
> 3. **门禁比例化**（`verify_all.py`）：`H4_PER_H3_MAX` 3 → **18**；
>    `H4_TOTAL_MAX` 50 → **max(50, 字符数/400)**；新增 `H3_PER_H2_MAX ≤ 18`（单章）、
>    `H3_TOTAL_MAX ≤ max(20, 字符数/3000)`（全文）、
>    `NO_SESSION_LABEL_IN_HEADING`（标题禁残留 ASR 场次标签）。
> 4. **标题去场次标签**：`clean_title()` 统一剥离 `第一天上午 / 第二天下午2` 等前缀；
>    场次溯源只留在 `_handoff.md` / `_purge_stats.md`，不进标题、不进正文块引用。

> **v4.23 changelog preserved below**


> **v4.23 变更**（2026-10-24 玺承《理清2027年确定增长》实跑暴露的标点规范化数据损坏）：
>
> 1. **`normalize_cn_punctuation.py` 增加 YAML frontmatter 保护。**
>    原实现没有 frontmatter 概念，会把 `type: lecture-notes` 改成 `type： lecture-notes`、
>    把 `xxx.mp4` 改成 `xxx。mp4` ⇒ YAML 直接失效，
>    `verify_all.py` 的 FRONTMATTER 规则报 `'str' object has no attribute 'get'`。
>    新增 `detect_frontmatter_range()`：首行必须是 `---`，闭合标记 `---` 或 `...`
>    须在 200 行内（超过则视为水平线，不是 frontmatter），
>    该区间**整段原样返回**，正文照常规范化。
> 2. **`normalize_cn_punctuation.py` 保护数字上下文与有序列表标记。**
>    原实现的 `_CN_OR_MD` 含 `\d`，导致：
>    - 小数点被全角化：`增长3.5倍` → `增长3。5倍`、`净利润0.24亿` → `净利润0。24亿`
>      （**业务数字被改错**），实测一次实跑损坏 10 处；
>    - 有序列表标记被全角化：`1. **因为**…` → `1。 **因为**…`，
>      Markdown 有序列表退化成普通段落（实测 6 行）。
>    修法：`_INLINE_SKIP` 增加 `\d+(?:[.,:]\d+)+`（覆盖 `3.5` / `1,000` / `10:30`）；
>    新增 `_OL_LIST_MARKER`，行首 `N. ` 标记整段原样保留。
> 3. **`normalize_cn_punctuation.py` 补齐句号的"行末"规则。**
>    逗号/冒号/叹号/问号都有"中文 + 行末"规则，唯独句号没有（行为不一致）。
>    新增 `_PERIOD_END_OF_LINE`：`(?<={_CN_OR_BIG})\.(?=\s|$)`。
>    安全前提：前一个字符必须是中文/全角标点（`_CN_OR_BIG` 不含 ASCII 字母数字与句点）
>    ⇒ `README.md.` / `i.e.` / `No.` / `3.5` / `1. ` 都不会被误伤；
>    后一个字符必须是空白或行末 ⇒ `等等...` 的三个点都不匹配（后一个点是句点）。
> 4. **回归测试 74 → 80 项**：新增 5 项 frontmatter 保护 + 6 项数字/列表保护用例。
>    `tests/test_normalize_cn_punctuation.py`。
>
> **v4.22 changelog preserved below**

> **v4.22 重大变更**（2026-10-24 机器稳定性事故教训移植到本技能）：
>
> 1. **新增 `scripts/memory_guard.py`：音视频处理的内核级 commit 硬上限。**
>    本机曾 4 次被 ffmpeg 打死（单进程提交 99~107 GB → 系统 commit limit 被打穿 →
>    dwm / 输入法 / 远程控制连锁死）。本技能的音视频路径此前**没有任何内存上限**，
>    现在所有子进程都在 Job Object 的 `JOB_OBJECT_LIMIT_PROCESS_MEMORY` 里跑
>    （`CREATE_SUSPENDED → AssignProcessToJobObject → NtResumeProcess`，零竞态）。
>    详见 `references/memory-safety.md`。
> 2. **新增预算层**：`transcribe_via_crv.py` 在启动前先算账
>    （`estimate_asr_peak_mb()`：整轨解码 64 KB/s + 模型权重 × 1.3），
>    超时长上限或超硬上限 ⇒ **exit 4 拒绝启动**，连模型都不加载。
> 3. **新增进程内上限**：`asr_faster_whisper.py` 在加载模型前给当前进程装上限
>    （`install_self_memory_ceiling`），越限得到干净的 `MemoryError` 而不是拖垮机器。
> 4. **修掉 GBK 解码崩溃**：本机 `locale.getpreferredencoding()` 是 cp936，
>    原先 4 处 `subprocess.run(text=True)` 没指定 encoding → 子进程输出里一个
>    GBK 非法字节就让读取线程抛 `UnicodeDecodeError`。现已全部显式
>    `encoding="utf-8", errors="replace"`。
> 5. **修掉「静默无操作」这个最危险的失败模式**：`_llm_vision.call_vision()`
>    在后端不可用时返回空串 → 净化步骤 fail-soft 保留原文 → 流水线「成功」结束 →
>    交付一份**根本没净化过**的 cleaned.md，且全程无报错。
>    现在后端不可用会抛 `LLMBackendError`（带修复指引）；
>    `verify_all.py` 新增规则 `LLM_STEPS_EXECUTED`，
>    用「净化产物 vs 原始转写」的字符重合度把它抓出来。
> 6. **新增 `scripts/llm_env.py`**：把本机运行时配置里的 provider 映射成
>    Anthropic SDK 认的环境变量，并**显式检测占位符密钥**
>    （否则会用 6 字符的假 key 跑到一半才 401）。
> 7. **`verify_all.py` 补上 CLI 参数**：SKILL.md 一直写的是
>    `verify_all.py <cleaned.md> --raw-md <transcript.md> --html <final.html>`，
>    但脚本根本不读参数。现在支持了（位置参数 + `--raw-md` + `--html`）。
> 8. **`_crop_insert_frames.py` 补上 `--inset-pct`**：5% 内缩是给**未经校准的
>    LLM 坐标**兜底用的（坐标有 ±5% 偏差时内缩可避免切掉主体）。
>    但 crop_box 若已由人工目视校准，内缩反而会切掉画面边缘的内容
>    （实测：整页 PPT 表格被内缩切掉整列）。现在可传 `--inset-pct 0`，
>    **默认值 0.05 保持不变**，既有行为不受影响。
> 9. **`post_pass_terms.py` 补上 `--file` / `--dry-run`**：该脚本原先只扫描技能
>    自带的 `day{N}/2026-08-*` 项目笔记，**无法作用于任意文档** ——
>    而 SKILL.md 把 L3 post-pass 列为「必跑」。现在 `--file <md>` 可处理指定文件，
>    `--dry-run` 只报告不落盘（替换规则表 `safe_replacements_2.json` 是某个具体
>    项目的词条，含 `心里→新客` 这种无上下文规则，**跑之前必须先 dry-run**）。
> 10. **post-proc 链路订正**：SKILL.md 写的 `validate_terms → post_pass_terms → …`
>    中 `validate_terms.py` **在本技能里不存在**（实际对应物是
>    `extract_terms.py` + `fix_bad_extract_terms.py`）。见 Gotchas。
>
> **v4.21 changelog preserved below**

> **v4.21 重大变更**（2026-10-14 玺承 2026 双十一备战全攻略项目反馈沉淀）：
>
> 1. **新增硬规约 `NO-HALF-WIDTH-PUNCT-IN-CN-CONTEXT`**: 中文正文严禁出现半角英式标点 `,` `;` `:` `.` `?` `!` `(` `)` `"` `'` `--` `...`(即使 ASR 转录产物 / LLM 净化产物 / 讲师口述时常用键盘符号),全部必须转为**中文标点规范** `，` `;` `：` `。` `？` `！` `（` `）` `"` `"` `'` `'` `——` `……`。脚本：`scripts/normalize_cn_punctuation.py`(行级 fenced code + inline code + URL 三层防护)
> 2. **新增 Phase 1.5 标点规范化步骤**: 在 `_post_tags_fix.py`(L1 错词) → 分块净化 → `_purify_smooth` → Phase 1.7 LLM Semantic Pass → L3 post-pass → **本标点规范化** → 渲染 HTML 之间插入,作为渲染前的最后一道工序。LLM 净化后标点常常回退到半角(LLM 默认输出英文键盘标点),必须由脚本兜底
> 3. **新增 `references/cn-punctuation.md`**: 完整替换映射表 + 行级状态机说明 + 反模式(数字上下文/URL/代码块保护)+ 实测数据(玺承 2026 双十一项目 562 处替换)
> 4. **verify_all.py 新增规则 43 `NO_HALF_WIDTH_PUNCT`**: 行级扫描,中文之间残留 `,;:?!()` 任一半角符号即 FAIL;统计每类符号残留次数,输出位置(line:col)
> 5. **qa-gates 新增规则 44**: HTML 渲染后必须二次扫描 `<p>` 节点文本,中文上下文残留半角标点 FAIL
> 6. **新增 SKILL Gotchas 2 条**(详见文末"高优先级 gotchas"段):
>    - 禁止 LLM 净化产物保留半角标点(LLM 默认输出英文键盘标点是默认行为,必须用 `normalize_cn_punctuation.py` 兜底)
>    - 禁止在标点规范化时破坏 markdown 结构(`#` `-`(列表)/ `|`(表格)/ `[]()` `()` / `![]()` / `` ` `` 都必须保留)
> 7. **保留 v4.20 Path G 排版补救**: 排版强化是中文标点规范化的有力助手(`**加粗 inline**` + 表格 + SVG inline 都比纯文本更耐看)
>
> **v4.20 changelog preserved below**

> **v4.20 重大变更**（2026-09-30 边界 2026-06-03_AI 助力主图点击率低第三轮迭代沉淀）：
>
> 1. **新增 Path G「排版补救」**: Phase 1.8 视频截图流的官方替代方案。当视频本身无 H3 演示帧(登录页/空表/AI 加载/纯讲师头像)时,**不勉强使用低质图**;改用排版强化(`**加粗 inline**`/表格/SVG inline/代码块)替代, verify_html 接受 `INFO: no <img> tags found` 作为合法状态。详见 `references/path-g-typography-fallback.md`
> 2. **新增 2 条硬规约**:
>    - **NO-FORCE-LOW-QUALITY-IMAGE**: 截图质量不达标必须放弃, 宁可少配图。"勉强用"是反模式 — 用户反馈证明勉强图比无图更糟
>    - **PATH-G-TYPOGRAPHY-FALLBACK**: Path G 是 Phase 1.8 的官方替代(非降级), 不是失败回退。Path G 文档用 typography 替代截图, 质量更高
> 3. **新增 `references/path-g-typography-fallback.md`**: Path G 完整步骤 + 排版强化 6 模式 + 反模式 + 何时触发判定流程(~150 行)
> 4. **更新 `references/phase-1.8-decision.md`**: AskUserQuestion 卡片增加第 3 选项 C(Path G 排版补救), Step 0.7 必做首问改为 3 选项
> 5. **qa-gates 新增规则 43**: 图像质量 PASS 才注入;否则切换 Path G
> 6. **新增 SKILL Gotchas 2 条**（详见文末"高优先级 gotchas"段）:
>    - 禁止把勉强可用的低质图塞进文档(算法 PASS ≠ 视觉可用, 必须人工目视二次确认)
>    - 禁止 Phase 1.8 失败后直接跳到"无图版"(应先尝试 Path G 排版强化)
> 7. **保留 v4.17 HIERARCHICAL-NUMBERING 规约**: 标题分级编号(1./1.1/1.1.1)是 Path G 的关键排版强化手段, 必须保留
>
> **v4.19 changelog preserved below**

> **v4.19 重大变更**（2026-09-29 边界 2026-06-03_AI 助力主图点击率低第二轮迭代沉淀）：
>
> 1. **新增 Phase 1.8「原帧智能裁剪与插入」**：视频原始关键帧经两阶段 LLM 决策后裁剪为局部画面,补充插入到 cleaned.md 对应 H3 子节,与文字并行阅读。脚本：`scripts/_crop_insert_frames.py` + `_stage1_score.py` + `_stage2_decide.py` + `_llm_vision.py`
> 2. **三阶段流水线**：
>    - **Stage 1** LLM 评分筛选（1 次调用, OCR-only）：输出 Top-8 候选 + h3_hint
>    - **Stage 2** LLM 逐帧决策（≤8 次串行, 看帧 + ASR）：输出 h3_target + crop_box + caption
>    - **Stage 3** PIL 裁剪 + Markdown 注入
> 3. **新规约 5+1 条硬约束**：
>    - 8 张硬上限（整篇讲座最多插入 8 张图）
>    - 单图 ≤ 200KB + 800x600 max
>    - crop_box 0-1 归一化 + 5% padding 内缩 + 边界 clamp
>    - score ≥ 0.65 阈值（防 LLM 噪声）
>    - 注入位置：H3 段首下一行（单独 ![]() 行）
>    - 多模态 LLM（Claude vision / GPT-4V）必需
> 4. **qa-gates 35-38 重编号**：原"配图视觉规范"4 项（35-38）已重编号为 39-42;Phase 1.8 新增 35-38：Top-8 限制 / 200KB 限制 / H3 存在 / caption 非空
> 5. **跳过不阻塞**：任意 Stage 失败 → 跳过该帧 / 整个 Phase 1.8 → 不阻塞 Phase 3
> 6. **新增 SKILL Gotchas 3 条**（详见本文末"高优先级 gotchas"段）：
>    - 禁止用脚本 regex 强制按时间戳插图（必须用 LLM 语义匹配）
>    - 禁止跳过 Stage 2 直接用 Stage 1 的 h3_hint（Stage 1 只看 OCR,可能猜错）
>    - 禁止 LLM 把讲师当主题插入（即使 prompt 强排除,仍可能误判,score<0.65 兜底）
> 7. **新增 `references/phase-1.8-frame-crop.md`**：完整步骤文档 + prompt 模板 + 反模式 + 实测数据 + 已知陷阱（~280 行）
> 8. **新增单元测试**：`tests/test_crop_insert.py` 含 14 tests 覆盖 Stage 1/2/3 + 边界 case（crlf / clamp / ocr 缺失 / json markdown wrap）
> 9. **新增 Phase 1.8 首问判定（Step 0.7）**：v4.8 必做首问 3 步升级为 4 步。新增第 4 步"是否插入截图"——若用户消息命中"插入截图/插图/配图/加图/原帧/裁剪/crop/Phase 1.8"等关键词则直接调用 Phase 1.8,否则用 2 选项 AskUserQuestion 卡片（A 跑 / B 跳过）让任务发布者选。判定逻辑详见 `references/phase-1.8-decision.md`。

> **v4.18 重大变更**（2026-09-29 边界 2026-06-03_AI 助力主图点击率低项目第二轮迭代沉淀）：
>
> 1. **新增 2 条硬规约**（用户最新要求 + 边界项目第二轮反馈）：
>    - **NO-META-LECTURE-PREAMBLE-IN-SECTION**：章节正文内禁止讲师铺垫/课间安排内容（课程安排/教学策略/回顾上次/现场写不单独发资料/章节标题"课程说明与本节目标"），应提炼为一句话目标陈述或直接删除。LLM 净化阶段倾向保留这些"过渡段"作为章节引子,但实质上不增加信息量
>    - **NO-SINGLE-LINE-BLOCKQUOTE-CALLOUT**：单行 `>` 引用块不应作为视觉强调工具。核心判定/核心逻辑/关键指标/操作要点应转为 `**加粗 inline**` 段落或合并到上下文。例外：多行 `>` 块（≥2 行）作为"核心结论 box"展示是合法的
> 2. **更新 `references/phase-1.7-semantic-pass.md`**：新增"## v4.18 新增 2 条硬规约"章节，含规约 5 + 规约 6 完整触发模式 + 改写示范 + 反模式 + 实测效果表
> 3. **Phase 1.7 强制 LLM 调用扩展**：6 条规约（4 + 2）必须全部由 LLM 调用处理，脚本 regex 无法识别"课程安排 vs 实质内容"或"多行 box vs 单行 callout"
> 4. **规约计数器升级**：v4.17 起 4 条 → v4.18 起 6 条
> 5. **新增 SKILL Gotchas 2 条**（详见本文末"高优先级 gotchas"段）：
>    - 禁止 LLM 优化时新增单行 `>` blockquote（视觉强调一律 `**加粗 inline**`）
>    - 禁止 LLM 优化时保留讲师铺垫段（课程安排/教学策略/回顾上次类直接删）

> **v4.17 重大变更**（2026-09-29 边界 2026-06-03_AI 助力主图点击率低项目复盘沉淀）：
>
> 1. **新增 4 条硬规约**（用户最新要求 + 2026-09-29 边界项目反馈）：
>    - **NO-DOC-META-BLOCKQUOTE**: H1 后 blockquote 元描述（"课程来源 / 核心主题 / 文档生成"）整段删除，违则任务未达标
>    - **NO-ROLE-PERSONA-EXTENDED**: 全文删"讲师/学员"主语前缀（讲师指出/讲师总结/讲师举例/学员搜索时/学员常见的错误 → 直接陈述事实），例外：引号内原话可保留
>    - **HIERARCHICAL-NUMBERING**: H2/H3/H4 强制 `1./1.1/1.1.1` 阿拉伯数字编号，连续递增不缺号；总结章固定 = `7. 总结与行动建议` + `7.1` + `7.2` + `7.3`
>    - **NO-ORPHAN-WORDS**: 修复 ASR 同音错词残留 + 段首/段末孤立无语义词组（"好/对/那个/对吧/是吧" 等）
> 2. **强制 LLM 语义分析**（不是脚本 regex）：4 条新规约**必须**由 LLM 调用处理，不允许用纯 regex 脚本批量替换。理由：纯 regex 无法判断"讲师总结"是否在引号内（例外），无法识别"主语省略 vs 主语前置"的语义差异，无法修复跨段连贯性问题
> 3. **净化流程新增 Phase 1.7（LLM Semantic Pass）**：在合并完成后 → 渲染 HTML 前，新增一次 LLM 调用做语义优化（4 条规约 + 整体质量深化），输出 `cleaned.semantic.md`，再合并为最终 cleaned.md
> 4. **整体质量深化**（v4.17 在规约外补强）：
>    - 连贯性：每章开头加 1-2 句承接上文的过渡
>    - 重复检测：同一观点/案例多处出现 → 合并到首次处，后续用"参见 N.M 节"引用
>    - 数据一致性：同一指标全文必须一致（"100 收货人数首页"不能在别处变成"100 收货人数上第 1 页"）
>    - 表格/列表后必加一句总结
>    - 标题长度 H2 ≤15 字 / H3 ≤20 字
> 5. **更新 `references/purification-prompt.md`**：新增"## 11. 4 条硬规约 + LLM 语义分析" 章节
> 7. **新增 `references/phase-1.7-semantic-pass.md`**：LLM 语义优化步骤文档 + 反模式 + 完整 prompt 模板
> 8. **新增 SKILL Gotchas 4 条**（详见本文末"高优先级 gotchas"段）：
>    - 禁止用脚本 regex 处理"讲师/学员"前缀（无法识别引号例外）
>    - 禁止用 sed/awk 批量替换 ASR 错词（破坏上下文）
>    - 禁止跳过 Phase 1.7 直接渲染 HTML（4 条规约全靠 LLM 守）
>    - 禁止用 markdown 渲染器把 `<hr>` 当成段落（会触发 verify_html frontmatter artifact FAIL）

> **v4.16 重大变更**（2026-09-17 智篆 2026-07-26 项目复盘沉淀）：
> 1. **新增 `_purify_smooth.py`（Phase 1.5B 通顺化重写步骤）**：PURIFY_PROMPT 的"清理+保留"模式不能让 LLM 主动删除不通顺段、粗口、ASR 串扰。新增独立步骤专门重写为通顺书面语
>    - 关键约束：禁止 LLM 新增内容 / 禁止删除原标题 / 禁止改变章节数量 / 禁止虚构案例
>    - 必须清理：行首时间戳 / 粗口 / ASR 装饰 / ASR 串扰 / 错乱中英俄混杂 / 不通顺短句 / 重复词
>    - 调用：`python scripts/_purify_smooth.py <cleaned.md> -o <smoothed.md> --workers 3`
> 2. **新增 skill 标准 ASR 错词工具** `scripts/_post_terms_fix.py` + 数据驱动配置 `references/asr_corrections.yaml`：
>    - **无需复制脚本**：skill 直接提供可执行命令 `python scripts/_post_terms_fix.py <input> <output>`
>    - **数据驱动**：错词规则在 YAML 文件而非 Python 源，更易维护 + 项目级覆盖
>    - **自动发现配置**：CWD 下的 `asr_corrections.yaml` → 上溯找到的 `AV_DIR/tmp/asr_corrections.yaml` → skill 内置默认
>    - 必须**先于** `_purify_smooth` 跑（LLM 是错词放大器，v4.7 老草任务证实）
>    - 智篆 2026-09-17 用户反馈错词样例：石木床→实木床、权占→全站、掀车→四轮推车、复构→复购、点击力→点击率
>    - 用法：
>      ```bash
>      # 项目级：cp references/asr_corrections.yaml.example 到 AV_DIR/tmp/asr_corrections.yaml，编辑后跑
>      python scripts/_post_terms_fix.py <input.md> <output.md>
>      # 默认（无项目配置）：直接跑使用 skill 内置默认 24 条规则
>      python scripts/_post_terms_fix.py <input.md> <output.md>
>      ```
>
> 3. **PURIFY_PROMPT 历史 bug 修复**：`scripts/purify_chunks.py` 原 prompt"保留时间戳行格式"是 design bug——净化文档应去除时间戳。LLM 现在仍可能保留时间戳，需在 _purify_smooth 后做后处理（参考 v4.16 项目级模板）
> 4. **3 阶段流水线确立**：
>    ```
>    purify_chunks.py → scripts/_post_terms_fix.py（skill 标准 + 项目级 YAML）→ scripts/_purify_smooth.py
>    → strip_lecturer_preamble / strip_role_persona / strip_asr_terms
>    → post_pass_terms → verify_all
>    ```
> 5. **新增 `references/phase-1.5-smoothing.md`**：完整步骤文档 + 反模式 + 实测数据
> 6. **新增 SKILL Gotchas 4 条**（详见本文末"高优先级 gotchas"段）：
>    - 不要让 _purify_smooth 单块 > 8K chars（LLM 会"自由发挥"编造内容）
>    - 不要跳过 _post_terms_fix 直接 _purify_smooth（LLM 保留 ASR 错词）
>    - 不要用 SMOOTH_PROMPT 处理跨章节合并（每 H2 必须独立调 LLM）
>    - 项目级 ASR 错词规则按"长词在前、短词在后"顺序（避免短词误匹配）

> **v4.15 重大变更**（2026-08-21 玺承 6 章电商场景化营销课复盘沉淀）：
> 1. **新增 Step 2.0 合并前语义检查**（必做）：跑 `scripts/_pre_merge_semantic_check.py` 在分块 purify → merge 之间检测 4 类问题：
>    - **H3 编号跳号**：同 H2 下 H3 是否连续（1, 2, 3...）；自动重排为连续编号
>    - **ASR 错词高发词**：摩特图→模特图、点几率→点击率 等 16 类；自动字典替换
>    - **人称角色残留**：学员/讲师/主讲导师/大力老师/授课老师/教练；自动字典替换
>    - **chunk 收束句**：part 末尾 `因此/综上/总之` 破坏承接；仅报告（人工 review）
> 2. **新增 `scripts/_pre_merge_semantic_check.py`**：自动检测 + 自动修复上述 3 类 + 输出报告
> 3. **新增 `references/pre-merge-semantic-check.md`**：流程说明 + 检测维度 + 与 `asr_quality_check.py` (v4.11) 的区别
> 4. **v4.9.1 必做清单第 3 步硬约束升级**：合并完成后 → 渲染 HTML 前必须新增 `## N 总结与行动建议` H2（N = 当前 H2 计数 + 1），含 N.1 全文要点回顾 / N.2 可执行行动清单（表格）/ N.3 决策流程图；缺失即任务未达标（verify 已加 LAST-SECTION-COMPLETE 强制 5 类资产齐全）

> **v4.14 重大变更**（2026-08-16 边界下半年增长路径任务复盘沉淀）：
> 1. **CHAPTER-1-SUBSTANTIVE**：第 1 章必须含 ≥3 类实质资产（概念/案例/数据/逻辑/表格），缺则 FAIL
> 2. **9 类 H3-LECTURER-BIO 黑名单扩展**：`主讲人资历/直播核心主题/课程预告/线下 N 天/招生/系统课` 等
> 3. **4 类 TRAINING-AD-CHAPTER 关键词扩展**：`会员价/购物车链接报名/线下系统课程/线下 N 天` 等
> 4. **purify prompt 新增"## 10. 章节内容类型约束"**：整 H3 铺垫删除 + 整章铺垫替换

> **v4.13 重大变更**（2026-08-03 鬼脚七 D0 段级净化复盘沉淀）：
> 1. **D0 段级语义净化必跑**（B1 之后切块之前）：阻断 LLM 净化放大 ASR 同音错词
> 2. **21 条同音错词硬约束**：皮气护理→皮质护理 / 牛仔库→牛仔裤 / 心中式→新中式 / 带梦图→带门图 等
> 3. **asr_faster_whisper.py 支持 initial_prompt / hotwords 术语注入**（v5.4 实装：`--initial-prompt[-file]` / `--hotwords[-file]`；crv-audio 不支持时降级路径）

> **v4.12 重大变更**（2026-08-11 鬼脚七线下课 `|` → "医疗器械标签" 表格污染复盘沉淀）：
> 1. **表格分隔符 `|` 误入 ASR 字典的缺陷全线修复**（3 道防线）：
>    - **`extract_terms.py`** 新增 `extract_from_text_safe()` 双层过滤 + main() 默认走 safe；`_is_dangerous_wrong_token()` 排除 `|` `#` `>` `` ` `` `~` 等 markdown structural chars；`_is_pure_punctuation()` 排除纯符号 wrong token
>    - **`strip_asr_terms.py`** 新增 wrong token 守卫：对 `|`, `#`, `>`, `<`, `-`, `+`, `_`, `~`, `` ` ``, `!`, `\\` 等单字符跳过替换
>    - **`validate_terms.py`** 自动调用 `fix_bad_extract_terms_inline.py` 清理 asr_terms.json 中 garbage 条目
> 2. **自动巡检·表格完整性**：
>    - **`scripts/check_no_markdown_corruption.py`**：检查表格列数均匀性 + 已知污染词残留 + 断裂标题 + HTML vs md 表格数对比
> 3. **`fix_bad_extract_terms_inline.py`** v4.12 重写（支持 CLI path arg + 强化过滤逻辑）
> 4. **post-proc 链路扩展**：
>    ```
>    validate_terms.py（内设 extract_terms + auto_cleanup）
>    → post_pass_terms.py
>    → asr_quality_check.py
>    → check_no_markdown_corruption.py
>    → verify_all.py
>    ```

> **v4.11 重大变更**（2026-08-11 鬼脚七线下课《人群资产模块》复盘沉淀）：
> 1. **3 个 ASR 质量保障脚本**（post-proc 链路）：
>    - **`scripts/glossary_expand.py`**：从 `references/电商术语表.md` G 节反向生成 `asr_error_dict.json`（ASR 错词 → 正确词），跑一次覆盖整张词表
>    - **`scripts/asr_quality_check.py`**：v4.11 3-pass 流水线。Pass 1 = `asr_error_dict.json` 字典替换（高置信度）；Pass 2 = 孤字/双字扫描 review 候选；输出 markdown 报告到 `reports/asr_quality_report.md`
>    - **`scripts/build_per_lecture_asr_corrections.py`**：扫单字/双字孤字 + Jaccard 字形相似度与 `asr_error_dict.json` 模糊比对；输出 `reports/asr_corrections_candidates.{md,json}` 给人工 review
> 2. **post-proc 链路顺序**（合并后必经）：
>    ```
>    validate_terms.py → post_pass_terms.py → asr_quality_check.py → verify_all.py
>    ```
> 3. **`references/电商术语表.md` G 节追加 10 条新 ASR 易错词**（鬼脚七线下课 1.8/2.1 段反查）：数据筛毯→数据筛选、最大化作间法→最大化筛选法、识别确论→精确识别、继程→决策、蒸柔→蒸馏、建国资产→沉淀资产、放弹→放量、相产品均头→相似产品、相产品国际→同价位、GGC→GGV
> 4. **`asr_full_glossary.json` 自动化建议**：v4.11 起 strong 修正 ASR error → 自动追加到 `references/电商术语表.md` G 节，下次启动自动修复

> ## ⚡ 必做首问（v4.19 强制，**不执行这 4 步禁止跑 ASR / 截图**）
>
> 加载本 skill 后，**第一件事**是依次询问用户 4 个问题，**用户确认前不要执行任何 ASR / 净化 / 截图 / 渲染命令**。
>
> | 顺序 | 步骤 | 必问什么 | 文档位置 |
> |------|------|---------|---------|
> | **1** | **Step 0 · ASR 模型选择 + 时长预估** | 5 个 whisper 模型（turbo GPU / large-v3 GPU / turbo CPU / base CPU / small CPU）× 6 档音频时长（30/60/90/120/180 min）预估表，用户选 1 个 | `references/av-end-to-end-checklist.md` § Step 0 |
> | **2** | **Step 0.5 · 输出目录与中间目录** | 3 选 1：① 与音视频同目录 ② 音视频目录下建同名子目录（默认）③ 音视频目录下建 `output`；另固定：**所有中间文件与脚本放 `AV_DIR/tmp/`** | `references/av-end-to-end-checklist.md` § Step 0.5 |
> | **3** | **Step 0.6 · 输出文件名（OUTPUT_STEM）** | 区分 `INPUT_STEM`（音视频文件名）vs `OUTPUT_STEM`（选项②时 = 子目录名；选项①③单独确认）；最终交付的 `<OUTPUT_STEM>_cleaned.md` + `<OUTPUT_STEM>_final.html` 必须等于子目录名 | `references/av-end-to-end-checklist.md` § Step 0.6 |
> | **4** | **Step 0.7 · 是否插入截图（Phase 1.8）** | 若用户消息命中关键词（"插入截图/插图/配图/加图/原帧/裁剪/crop/Phase 1.8"）→ 直接调用 Phase 1.8 三阶段流水线；否则用 AskUserQuestion 卡片让任务发布者选择（2 选项：A 跑 Phase 1.8 / B 跳过直接渲染） | `references/phase-1.8-decision.md` |
>
> **违反这 4 步的后果**：
> - 默认选 ASR 模型 → 选高精度浪费数小时 / 选低质浪费精力
> - 跳过目录命名 → 用户后悔但已跑一半
> - 跳过文件名 → 输出 md/html 与子目录名不一致，难以追溯
> - 跳过截图询问 → 默认不插入图，用户期望图缺失（如果本意是插入）或反向（浪费 LLM API）
>
> **强约束**：即使用户说"用上次的方式"/"和少壮一样"或类似指令，也要**重新走这 4 步**（因为 Step 0.5/0.6/0.7 用户可能换名 / 改主意）。

---

> **v4.10 重大变更**（2026-08-10 边界标品《爆款突围与全域利润闭环》复盘沉淀）：
> 1. **3 条新规约**（v4.10 起 33 条）：
>    - **`NO-DOC-META-HEADER`**：禁止 H1 标题下文档元说明（"本文档由视频转录净化整理..." / "原视频为..." / "本讲座聚焦..."）。元描述是冗余信息，最终读者关心的是内容不是元数据；2026-08-10 边界标品任务首版 H1 下出现 1 段文档元描述是反例
>    - **`NO-ROLE-PERSONA`**：正文禁止人称角色（"学员/讲师/主讲导师/大力老师/授课老师/教练/某学员提出"）。改为通用角色（"案例店铺/商家/运营团队/某案例"）。例外：直接引用讲师原话（带引号）可保留；2026-08-10 边界标品任务 11 处"学员"用法全部需润色是反例
>    - **`FAQ-PATTERN`**：问答体例统一用 "FAQ：" 开头（替代"有学员提出/学员问/Q：/提问："）
> 2. **新脚本 `scripts/strip_role_persona.py`**：LLM 驱动改写人称角色 → 通用角色（v4.10 强制）
> 3. **`verify_all.py` 新增 2 个函数**：`verify_NO_DOC_META_HEADER` + `verify_NO_ROLE_PERSONA`（含 FAQ-PATTERN 检查）
> 4. **`purify_v4_4_hierarchical.py` prompt 增角色润色硬约束**：禁止出现"学员/讲师/主讲导师"等词，改用"案例店铺/商家/运营团队"
>
> **v4.9 重大变更**（2026-08-05 边界大城《爆款起爆实战体系》复盘沉淀）：
> 1. **讲师资历类 H2/H3/H4 标题黑名单**（`H3-LECTURER-BIO` verify 新规）：禁止 `讲师资历 / 讲师简介 / 讲师介绍 / 自我介绍` 等 11 类模式出现在标题中；与 `NO-LECTURER-PREAMBLE`（仅查文本铺垫句式）互补，覆盖整段讲师铺垫的反模式
> 2. **D0 禁止保留 H5 标题**（`purify_v4_4_hierarchical.py` prompt 增 `L5 禁用 + 加粗子标题 fallback`）：4 级嵌套 `N.M.Z.W` 必须降级为 H4 下的 `**N.M.Z.W 标题**` 加粗子标题，不再保留为独立 `#####` 标题
> 3. **冗余次级标题检测**（`NO-SINGLE-SUBHEADING` verify 新规）：H3 下只挂 1 个 H4 且 H3 无引言，或 H4 下只挂 1 个加粗子标题且 H4 无引言 → FAIL；修复 = 删冗余层级合并到父级
> 4. **必做"总结与行动建议"章节**（合并后强制新增 `## N 总结与行动建议` H2）：含 `N.1 全文要点回顾` / `N.2 可执行行动清单`（表格）/ `N.3 决策流程图` 三段；缺失即任务未达标（verify 暂未自动查，靠 Gotchas 强制）
> 5. **新增/修改 3 个脚本/规约**：
>    - `scripts/verify_all.py` 加 `verify_H3_LECTURER_BIO` + `verify_NO_SINGLE_SUBHEADING` 函数，注册到 RULES（v4.9 起规约从 28 → 30 条）
>    - `scripts/purify_v4_4_hierarchical.py` prompt 标题规范增 `L5 禁用` 段
>    - `SKILL.md` Gotchas 表增 4 条 + frontmatter description 加 4 条触发条件
>
> **v4.8 重大变更**（2026-08-04 少壮 A1 端到端复盘沉淀）：
> 1. **A1 ASR 升级路径**：venv `torch 2.11.0+cu128` + `crv-audio --whisper-model turbo` + RTX 3090 GPU 推理；138 min 音频 ~37 min 推理（4× realtime），关键错词 grep = 0
> 2. **D0 + 8 块 split + 强制 1 H2/chunk 兜底**：v4.7 引入 D0 段级净化（`semantic_block_fix.py`），v4.8 验证 LLM 即使 prompt 写"1 H2 per chunk"仍会产出多 H2（实测 8 块首次 26 H2），需 retry + 项目级 merge 脚本强制对齐 skeleton
> 3. **LAST-SECTION-COMPLETE 启发式补丁**：末段 H2 必须含 ≥2 H3 + 5 类资产（概念/案例/数据/逻辑/表格）齐全；v4.8 验证启发式正则 + 补内容（定义/逻辑词/表格）是标准修复路径
> 4. **output/ 目录规范强化**：v4.8 强制 `output/<stem>_final.html` + `output/<stem>_cleaned.md` 必交付；不再允许 cleaned.md 仅在 lecture 根目录
> 5. **3 条新 gotcha**（详见 `references/gotchas.md`）：
>    - skill 脚本 `--help` 也会执行 main() 副作用（argparse SystemExit(0) 之前 main 已跑完）
>    - `reorganize_to_skeleton.py` 是 蒋太帅 MP3 硬编码版本（SKELETON_CHAPTERS / 路径 / 关键词表都写死），不能复用到其他讲座
>    - `purify_v4_4_hierarchical.py` LLM 经常违反"1 H2 per chunk"规约，需 retry + merge 兜底
> 6. **术语表验证**：2026-08-04 少壮 A1 端到端验证 `references/电商术语表.md` 3721 行内容覆盖度 — 22 处 ASR 替换全部命中表内 ASR 易错词清单
> 7. **Step 0 新增（ASR 模型选择 + 时长预估）**：5 个 whisper 模型选项（turbo GPU / large-v3 GPU / turbo CPU / base CPU / small CPU）× 6 档音频时长（30/60/90/120/180 min）预估表；新会话首问必做，禁用默认模型
> 8. **Step 0.5 新增（输出目录命名）**：默认在音视频父目录新建与**第一个音视频同名**子目录；用户可手动指定其他名 / 选不建子目录；handoff 必记 `输出目录 = ...`
> 9. **Step 0.6 新增（输出文件名 = OUTPUT_STEM = 子目录名）**：区分 `INPUT_STEM`（音视频文件名）vs `OUTPUT_STEM`（选项②时 = 子目录名；选项①③单独确认）；最终 `<OUTPUT_STEM>_cleaned.md` + `<OUTPUT_STEM>_final.html` 与子目录名强制一致
>
> **v4.7 重大变更**（2026-08-02 老草任务复盘沉淀）：
> 1. **术语纠错三层防线**：
>    - **L1 ASR 注入**：`extract_top_terms.py` 抽 Top-K 术语 → `initial_prompt` 注入 faster-whisper
>    - **L2 术语校验**（已有 `validate_terms.py`，1-to-1 ASR 易错替换）
>    - **L3 post-pass**：`post_pass_terms.py` 必跑，处理上下文敏感术语（心客→新客、欧→O、达木→达摩、同店打爆→打散）
> 2. **新发现**：**LLM 净化阶段是术语错误放大器而非纠正器**（老草实测 raw 转录 14 处错 → cleaned.md 36 处错）。结论：必须 L3 post-pass 兜底。
> 3. **新增 5 条术语表条目**：AI 人群 / AI 新客 / O 人群 / O 新客 / 同店打散原则（vendored 术语表 `references/电商术语表.md`）
> 4. **新增 2 个脚本**：
>    - `scripts/extract_top_terms.py` — 从术语表抽 Top-K → `asr_top_terms.txt`
>    - `scripts/post_pass_terms.py` — 上下文安全替换（10 条规则）
> 5. **新增 1 个 reference**：`references/phase-0-asr-term-injection.md`（三层防线完整设计文档）
>
> **v4.4 重大变更**：
> 1. **音视频主路径改为 `claude-real-video`**（crv 视频 / crv-audio 音频）；whisper 路径降为兜底
> 2. **H4 规则修正**：H4-FORBIDDEN → H4-PER-H3-MAX（≤3 / H3）+ H4-TOTAL-MAX（≤50）
> 3. **NO-INFO-LOSS 阈值提升**：25% → 45%
> 4. **新增 4 条结构连续性规约**：NO-ORPHAN-H3 / LAST-SECTION-COMPLETE / H3-NAMING-CONSISTENT / LOGIC-CHAIN
> 5. **新增 3 个脚本**：transcribe_via_crv.py（claude-real-video 包装）、last_section_reprocess.py（末段修复）、per_section_stats.py（章节统计）、extract_skeleton.py（hierarchical pipeline 骨架）
>
> **v4.3 变更（保留）**：整合原 `law` skill（已删除）。音视频强制电商术语校验（调 vendored 术语表 `references/电商术语表.md`，现 ~498 条 ASR 易错映射）。

按需读取引用文件；不要一次性读取整个 `references/`。

## 🚫 Gotchas（必看，反模式清单）

| 不要做 | 因为 |
|---|---|
| **不要保留讲师资历/讲师简介/讲师介绍/自我介绍类 H2/H3/H4 标题** | v4.9 必查（H3-LECTURER-BIO）：这类段是讲师铺垫/培训广告，2026-08-05 大城任务保留 14 行 `1.1 讲师资历与学员痛点` 段是反例；改为删除整段 |
| **不要在 D0 purify 后保留 `##### N.M.Z.W` 4 级嵌套 H5 标题** | v4.9 禁止 H5（verify H4-NUMBERING 仅识别 N.M.Z 三级）；必须降级为 H4 下的加粗子标题 `**N.M.Z.W 标题**`；2026-08-05 大城任务 20 个 H5 残留是反例 |
| **不要让 H3/H4 下只挂 1 个次级标题且自身无引言** | v4.9 必查（NO-SINGLE-SUBHEADING）：冗余结构应合并（删 H3 升级 H4，或删加粗子标题并入 H4）；2026-08-05 大城任务 7 处冗余（6 H4 + 1 H3）反例 |
| **不要跳过合并后的"总结与行动建议"章节** | v4.9 必做：所有 long-doc 任务合并完成 → 渲染前必须新增 `## N 总结与行动建议` H2，含 N.1 全文要点回顾 / N.2 可执行行动清单（表格）/ N.3 决策流程图；缺失视为任务未达标 |
| **不要把单个音视频总结当长文档处理** | 用户问"总结一下这段视频"应路由到 `claude-real-video`；本 skill 用于"多份素材合并 + 结构化 + 出 HTML" |
| **不要把短文档（< 5 页）丢进来** | 流水线开销比收益大；用 `docx` 直接转即可 |
| **不要在 SKILL.md/正文里复读每条规约定义** | 规约细节在 `references/规约清单.md`，跑 verify 即可；正文里只放"做 / 不做"决策信号 |
| **不要在 `<stem>_transcript_raw.md` 上跑净化** | 它含 ASR 时间戳；净化输入应是术语校验后的 `<stem>_transcript.md` |
| **不要靠 LLM 净化纠正术语错误** | 实测 LLM 是放大器（raw 14 处错 → cleaned 36 处错）。必跑 `post_pass_terms.py` L3 兜底 |
| **不要把术语替换留到下次再说** | 每条新术语同步在 `post_pass_terms.py` 的 `SAFE_REPLACEMENTS` 表加一条 |
| **不要试图合并跨语言文档** | 中英混排会触发乱码 + 编号冲突；先单独跑 |
| **不要跨会话复用 `crv-out-*` 目录** | claude-real-video 自动升级 whisper 模型，缓存可能漂移 |
| **不要把"v4.4 重大变更"当正文读** | changelog 是给开发者看的；模型只看当前生效的指令 |
| **不要用 `python <skill-script> --help` 探查 CLI** | 部分 skill 脚本（已知 `reorganize_to_skeleton.py`）的 main() 守卫失效，`--help` 也会执行 main() 副作用并写垃圾到工作目录；改用 `Read` 工具读脚本顶部 argparse 段 |
| **不要在非 蒋太帅 MP3 项目用 `reorganize_to_skeleton.py`** | 该脚本 `SKELETON_CHAPTERS` / 路径 / 关键词表都硬编码 蒋太帅；少壮/老草/其他讲座调用必报 FileNotFoundError 或归类错乱；改写项目级 merge 脚本替代 |
| **不要默认选 ASR 模型** | v4.8 起 Step 0 必做：向用户展示 5 个模型选项 + 时长预估表，用户选定后再执行；默认选 turbo GPU 浪费时间（高精度但慢）或 base CPU 浪费精力（快但低质） |
| **不要把交付物放在 Step 0.5 选定的 `OUT` 之外** | v4.25：`<OUT>/<stem>_cleaned.md` + `<OUT>/<stem>_final.html` 必须同在 `OUT` 根目录；`OUT` 由 Step 0.5 三选一定（① `AV_DIR` ② `AV_DIR/<首个音视频名>` ③ `AV_DIR/output`）；中间件一律进 `AV_DIR/tmp/` |
| **不要跳过 Step 0 / Step 0.5 直接开始 ASR** | 新会话首问 2 步：Step 0 选 ASR 模型 + 时长预估；Step 0.5 三选一定 `OUT`（① 同目录 ② 同名子目录 ③ `output`）；用户决策后再执行 |
| **不要混淆 INPUT_STEM 与 OUTPUT_STEM** | `INPUT_STEM` = 音视频文件名；`OUTPUT_STEM` = 交付文档文件名；选项②时二者相同，选项①③时 `OUTPUT_STEM` 单独确认（别用音频流水号 `01.第一天上午` 当文档名） |
| **不要在 H1 标题下保留文档元描述（"本文档由视频转录净化整理..."）** | v4.10 必查（NO-DOC-META-HEADER）：元描述是冗余信息，最终读者关心内容不是元数据；2026-08-10 边界标品任务首版 H1 下出现 1 段 90 字符元描述是反例，必须删除 |
| **不要在正文保留"学员/讲师/主讲导师/大力老师"等人称角色** | v4.10 必查（NO-ROLE-PERSONA）：通用角色化润色是核心原则，"案例店铺/商家/运营团队/某案例"替代人称；2026-08-10 边界标品任务 11 处"学员"用法全部需要润色是反例；例外：直接引用讲师原话（带引号）可保留 |
| **不要用"有学员提出/学员问/Q："作为问答体例开头** | v4.10 必查（FAQ-PATTERN）：统一用 "FAQ：" 开头；2026-08-10 边界标品任务 1 处"有学员提出：新店铺..."改为 "FAQ：新店铺..." 是反例修复示范 |
| **不要在 markdown 引用图片路径用反引号（`img/xxx.jpg`）** | 渲染会变成 `<code>` 而非 `<img>`；改用真正的图片语法 `![alt](img/xxx.jpg)`；2026-08-10 边界标品任务 5 张关键帧笔记初始用反引号导致 verify_html 不识别 `<img>` 是反例 |
| **不要绕过 `memory_guard` 直接 `subprocess.run` 跑音视频处理** | 本机被 ffmpeg 打死过 4 次（单进程提交 99~107 GB，系统 commit limit 被打穿，dwm / 输入法 / 远程控制连锁死）；上限必须由内核在**分配点**强制，`CREATE_SUSPENDED → AssignProcessToJobObject → NtResumeProcess` 零竞态（`references/memory-safety.md`） |
| **不要在长音视频上裸跑「先看看会怎样」** | 危险形态是**间歇性**的（8 次炸 1 次）；采样监控（20 ms 轮询 + 6 GB 就杀）拦不住分配风暴；先跑预算检查（`estimate_asr_peak_mb`），超了换小模型或分段 |
| **不要用 `text=True` 却不指定 `encoding` 读子进程输出** | 本机 locale 是 cp936(GBK)，子进程输出里一个 GBK 非法字节就让读取线程抛 `UnicodeDecodeError`；必须 `encoding="utf-8", errors="replace"` |
| **不要在 LLM 后端不可用时假装跑完了** | `call_vision` 后端不可用会抛 `LLMBackendError`；若你绕过了它，净化步骤会 fail-soft 保留原文，交付一份**没净化过**的 cleaned.md 且全程无报错。`verify_all.py` 的 `LLM_STEPS_EXECUTED` 规则就是抓这个的 |
| **不要相信「流水线 exit 0 = 质量达标」** | exit 0 只说明没崩；质量判据是 `verify_all.py` 全部 PASS + `regression_test.py` 通过 |
| **不要在 crop_box 已目视校准后还留着 5% 内缩** | 5% 内缩是给未校准的 LLM 坐标兜底的；坐标已人工量过就传 `--inset-pct 0`，否则整页 PPT 表格会被切掉整列（实测） |
| **不要对任意文档直接跑 `post_pass_terms.py`** | 它的规则表 `safe_replacements_2.json` 来自某个具体项目，含 `心里→新客` 这类**无上下文**规则，会把正常中文改错；且脚本原先只认技能自带的 `day{N}/` 目录。现在用 `--file <md> --dry-run` 先看命中再决定 |

## 任务识别与路由

| 输入/请求 | 首先读取 | 条件读取 |
|---|---|---|
| **任何 long-doc 任务启动前** | `references/启动清单.md` | — |
| **音视频端到端流程（mp3/mp4 → HTML）** | `references/av-end-to-end-checklist.md` | 含 13 步 + 时间预算 + 反模式清单（v4.6 蒋太帅任务复盘沉淀，v4.7 补 L1/L3 防线步骤）**+ `references/memory-safety.md`（v4.22：内存硬上限红线，必读）**|
| **音视频（.mp3/.m4a/.wav/.mp4/.mkv/.mov/...）** | `references/phase-0-asr.md` | 视频同时读 `references/image-pipeline.md`（关键帧节）。**v4.4 起主路径调 `claude-real-video`**（`crv` 视频 / `crv-audio` 音频），whisper 降为兜底。**v4.7 起术语纠错走 L1/L2/L3 三层防线**（详见 `references/phase-0-asr-term-injection.md`）**v4.22 起：所有音视频子进程必须走 `scripts/memory_guard.py`，跑之前先过预算检查**|
| `.doc/.docx/XMind` 原始输入 | `references/phase-0-input.md` | 含图片时 `references/image-pipeline.md` |
| 视频关键帧（已有 `frames/` 子目录）| `references/image-pipeline.md`（视频关键帧节）| 配合转录文本时 `references/phase-1-purification.md` |
| 单份长文档净化 | `references/phase-1-purification.md` | Step 2 先读 `references/content-rules.md`（直播/培训转录）再读 `references/purification-prompt.md`；含图片再读 `image-pipeline.md` |
| 多份已净化 Markdown 合并 | `references/phase-2-merge.md` | `references/qa-gates.md`、相关 `references/gotchas.md` |
| **已合并文档结构重排（H3 过多 / 需要两级骨架）** | `references/phase-2.5-restructure.md` | `scripts/restructure_outline.py`、`references/qa-gates.md`（Phase 2.5 节）|| 最终输出 HTML 渲染 | `references/phase-3-render-html.md` | `references/image-pipeline.md`、`scripts/verify_html.py` |
| 多份独立文档逐份处理 | `references/batch-processing.md` | 当前文档对应 Phase reference |
| 验收失败或异常 | `references/qa-gates.md` | 按错误类型读 `references/gotchas.md` |
| 维护 skill 或复盘 | `references/maintenance.md` | 必要时读 `lessons.md` |

## 规约与验证（必读）

> **本 skill 所有规约的单一真相源：`references/规约清单.md`。**

每次 long-doc 任务**结束前必须**：

```bash
python scripts/verify_all.py <output.md>     # 跑完整规约校验
python scripts/regression_test.py            # 历史案例回归
```

任意一条不通过 = 任务未达标。`verify_html 6/6 PASS` ≠ 达标，必须也通过 `verify_all`。

各规约剥离脚本（LLM 驱动，不用纯 regex）：

| 脚本 | 规约 | 输入 → 输出 |
|---|---|---|
| `scripts/strip_lecturer_preamble.py` | NO-LECTURER-PREAMBLE | md → md（LLM 改写铺垫） |
| `scripts/strip_asr_terms.py` | ASR-TERM-FIX / TERMS-OK | md → md（rule-based） |
| `scripts/strip_nested_numbering.py` | NO-NESTED-NUMBERING | md → md（regex） |
| `scripts/renumber_headings.py` | NUMBERING-* | md → md（已有） |
| `scripts/asr_transcribe.py` | ASR-PRESENCE / ASR-LANG（兜底） | 音视频 → md（whisper.cpp 路径，claude-real-video 不可用时降级） |
| `scripts/transcribe_via_crv.py` | ASR-PRESENCE / ASR-LANG（v4.4 主路径） | 音视频 → md（调 `claude-real-video` 的 `crv` / `crv-audio`，输出兼容格式） |
| `scripts/validate_terms.py` | TERMS-OK | md → md（术语校验 + 报告，**L2 防线**）|
| `scripts/extract_top_terms.py` | （v4.7 新增；**L1 防线**） | `references/电商术语表.md` → `asr_top_terms.txt`（Top-K 97 条术语，~400 chars）|
| `scripts/post_pass_terms.py` | （v4.7 新增；**L3 防线**）| cleaned.md → cleaned.md（上下文安全替换，10 条规则：心客→新客/欧→O/达木→达摩/打爆→打散）|
| `scripts/extract_skeleton.py` | （v4.4 新增；hierarchical pipeline） | raw.md → 全文骨架 md（注入 chunk prompt） |
| `scripts/last_section_reprocess.py` | LAST-SECTION-COMPLETE / H3-NAMING-CONSISTENT / LOGIC-CHAIN | cleaned.md → cleaned.md（末段独立 LLM 修复） |
| `scripts/per_section_stats.py` | （诊断工具） | cleaned.md → 章节保留率 + 5 类资产报告 |
| `scripts/asr_context_audit.py` | ASR-SUSPECT-TERM / G20（v5.6 新增，v5.8 证据分级+标题替换；S1 最上游） | md → md（候选挖掘 + LLM 语境判定 + 双证据门槛 ≥2 源自动替换 / 1 源→待确认或必须修 / keep 豁免；已改词条回写项目级 asr_corrections.yaml） |
| `scripts/lexicon_lock.py` | 词法冻结（v5.8 新增；层 1） | raw + AI 笔记 + 术语表 + 内置词表 → `tmp/lexicon_lock.json`（protected_terms / wrong_terms / paraphrase_ok） |
| `scripts/lexical_fidelity_audit.py` | LEXICAL-FIDELITY / G20b / G23（v5.8 新增；交付前必跑） | cleaned.md → `tmp/lexical_report.md` + `tmp/lexical_candidates.json`（novel_lowfreq / not_in_source / pinyin_near_source / llm_introduced；≥2 源自动改，high 未处置必红） |
| `scripts/group_headings.py` | SECTION-PARAGRAPH-LIMIT / G21（v5.6 新增；S2 在 chunk 之前） | md → md（长正文分组小标题 + intro + 重编号 + 逐字守恒） |
| `scripts/check_quality_gates.py` | G20a / G20b / G21 / G22 / G23 / G24（v5.6 新增，v5.8 扩展词法保真，v5.9 扩展单位保真；S4 门禁） | md → 门禁结果 + 报告（已并入 verify_all.py 的 RULES） |
| `scripts/unit_fidelity_audit.py` | UNIT-FIDELITY / G24（v5.9 新增；交付前必跑） | clean.md + raw + AI 笔记 → `tmp/unit_report.md` + `tmp/unit_candidates.json`（万元↔万人、亿元↔亿人 同量级元↔人对冲突 high 必须修；金额语境/裸万补单位降为待确认；G24 只判 high 未处置） |

## 三段式总流程

```
Phase 0 输入准备（按后缀分桶）
  ├── 文本类(.docx/.xmind/.md)  → Step 0.5/0.6 现有路径
  └── 音视频类(.mp3/.mp4/...)   → Step 0.4 claude-real-video（v4.4 主路径）
                                   → Step 0.4.1 L1 ASR 注入（v4.7，opt-in：调 faster-whisper `initial_prompt` 用 `asr_top_terms.txt`）
                                   → Step 0.4.5 L2 电商术语校验（validate_terms.py）
                                   → Step 0.7 视频抽帧（crv 已含，无需再跑）
                ↓
Phase 1 单文档净化（hierarchical pipeline；v4.4 新增 Step 1.5 骨架 + 2.5 per-section + 2.6 末段）
                                   → Step 1.99 L3 post-pass（v4.7 必跑：post_pass_terms.py，cleaned.md + final.html 都跑）
                ↓
Phase 2 多文档合并 → Phase 2.5 结构重排（v4.24）→ [v5.6 S2] group_headings.py 分组小标题
                 → Phase 2.7 LLM 精炼（v5.6 顺序硬约束：先 S1 asr_context_audit → S2 group_headings → refine_stage --mode chunk 全量 → --mode long）
                 → [v5.8 词法保真] lexicon_lock.py 生成词元台账 → lexical_fidelity_audit.py 出 lexical_report.md（后段新增词必须可解释）
                 → [v5.9 单位保真] unit_fidelity_audit.py 出 unit_report.md（数值+单位须与 raw/AI 笔记同量级一致，防 66.8万→66.8万元）
                 → Phase 3 渲染 HTML
                      ├── [v5.11 能力 · v5.15 起必跑] 全文版头部总览图元（开篇信息图）：
                      │     figspec_overview.py <src_md> <tmp>/overview_spec.json --report <tmp>/overview_report.md
                      │     → 合并 longfig spec + overview spec（概览图元附在 figures 末尾）→ <tmp>/longfig_spec_merged.json
                      │     → render_figures.py <src_md> <tmp>/<stem>_fig_raw.md --spec <merged> --replace --number-figures
                      │     → add_fig_index.py <fig_raw> <fig_md> --spec <merged> --title 图表索引
                      │     → markdown_to_html.py <fig_md> output/<stem>_final.html
                      │     （概览不占图号；check_visual_diversity.py 判 V21 概览逐项有据 + V22 暗色层；recap 页不做总览）
                      └── [既有] 长图 spec / 图元渲染 / 图表索引 / HTML 渲染（同上链路，仅多了概览合并步）
                                                    ↓
                                         scripts/verify_all.py（全量 RULES，含 G20a/G20b/G21/G22/G23/G24 质量门禁）
                                                    ↓
                                         scripts/regression_test.py（强制）
                                                    ↓ 全部通过
                                                    产物回写源目录
```

每个阶段入口都在对应的 reference；阶段之间不要跳过 `qa-gates.md`。

## 核心不变量

- **信息量守恒**：净化可重写语句，但禁止减少独立信息单元；
- **禁止编造**：不添加原文没有的章节、案例、数据；
- **产物回写源目录**：`.final.html` 与 `img/` 子目录放在源文件所在目录，不写入 skill 安装目录；
- **不输出 .docx**：最终交付物为可独立打开的 HTML；
- **净化统计仅在会话总结**：4 类噪声清理估算、保留率、保留率说明等**不写入 HTML**；
- **图片若存在则处理**：抽取 → OCR → 冲突时以 OCR 为准 → 必要时生成新配图；视频关键帧按 `image-pipeline.md` 视频节再生；
- **讲者铺垫 = 0**：所有"讲师认为/说/指出/..."直接改写为观点陈述，不得保留主语（LLM 驱动，详见 `scripts/strip_lecturer_preamble.py`）。
- **讲师自我介绍/资历 = 0（v4.9 新增）**：H2/H3/H4 标题禁止出现 `讲师资历 / 讲师简介 / 讲师介绍 / 自我介绍 / 讲师背景` 等黑名单模式；讲师开场/收场的个人介绍段必须删除整段，不得保留（verify 强制 `H3-LECTURER-BIO`）。
- **LLM 精炼 = 表达质量靠模型、守恒靠脚本（v4.26 新增）**：口语化 / 罗嗦 / 长段落必须交给大模型改写（`scripts/refine_stage.py`）；脚本只负责「不能丢什么」（数值 / 术语 / H4 / 表格 / 禁用词 / 长度，六重校验），任一不过 → 重试一次 → 仍不过**回退原文**。长段落口径：散文段单独数、列表按项、表格行不计入。
- **机器守恒 ≠ 人读得通（v4.27 新增）**：六重守恒只保证「东西没丢」，**不保证「句子读起来更好」**。压缩过度会产生「守恒但读着别扭」的句子（指代悬空 / 成分残缺 / 并列项残缺 / 因果链断裂 / 半句）——机器**判不了**，必须**人工通读**一遍（口径见 `references/refine-stage.md` §8）。通读报告要分「真缺陷」与「可选润色」两层。
- **长段落统计必须三分口径（v4.27 新增）**：散文段 / 列表项 / 表格行**分别**计数，报告把三个数字分开列。混算会把一个 6 条的列表组当成 400 字的「长段落」，产出假阳性清单。用 `scripts/check_long_paragraphs.py`。
- **目录锚点静态检查 ≠ 交互验收（v4.27 新增）**：静态断链只证明「id 存在」，证明不了「点得动、跳得准」。交付带目录的 HTML 时必须跑 `scripts/edge_interactive_check.mjs`（Edge + CDP 真实点击）。
- **长文体例 = 零课堂框架词（v4.25 新增）**：成品不得出现 `课程 / 讲师 / 讲课 / 课堂 / 授课 / 同学们 / 学员 / 分享者` 等课堂框架词，**标题同样适用**（`课程缘起` / `数据监控答疑` 一律改陈述式短语）；改写只动表述层，数值 / 术语 / 案例 100% 守恒（verify 强制 `NO-COURSE-LEXICON`）。
- **ASR 误听 = 语境级纠正，不臆造（v5.6 新增，v5.8 证据分级）**：候选挖掘 + LLM 语境判定 + 证据门槛（`confidence=high` 且 ≥2 源硬证据 + 数值 token 守恒）才自动替换（**正文+标题行**，代码块除外）；high 仅 1 源 → 「待确认」、0 源 → 「待确认」、被数值守恒/词边界/代码块拦下 → 「必须修」；低/中置信 → 「待回听」；均可写进 `tmp/asr_todo_listen.md` 并全部进 G20b。项目确认保留写 `keep: true` + `reason` 豁免。工具 `scripts/asr_context_audit.py`（S1，最上游）。
- **长正文必须分组小标题（v5.6 新增）**：叶子节连续散文段 > 6 段或正文 > 900 字 ⇒ `scripts/group_headings.py` 拆 2–4 组、8–18 字观点型标题、补 intro、重编号；必须在 `refine_stage --mode chunk` 之前做（chunk 保护 H4 且禁止新增标题）。
- **质量门禁 G20a/G20b/G21/G22/G23（v5.6 新增，v5.8 词法保真扩展）**：`scripts/check_quality_gates.py` + `verify_all.py`（`G20_ASR_SUSPECT` 疑似误听零命中 / `G20B_PENDING_TERMS` 未裁决词零命中 / `G21_SECTION_PARAGRAPHS` 叶子节散文段 ≤ 8 且 ≤ 1,200 字 / `G22_ORAL_RESIDUE` 口语残留与行首时间戳零命中 / `G23_LEXICAL_HIGH_CONF` lexical_report 高置信未处置候选 = 0）。
- **词法冻结 + 自造词审计（v5.8 新增）**：净化/重组/改写阶段不得引入原文未出现的品类、品牌、名词，只用原文词 / `lexicon_lock.json` 锁表词 / 通用词；交付前必跑 `scripts/lexicon_lock.py` + `scripts/lexical_fidelity_audit.py`，`tmp/lexical_report.md` 中「必须修 / 待确认」词进 G20b、high 未处置进 G23；确认修正回流 `references/asr_corrections.yaml` 与项目 `tmp/asr_corrections.yaml`；`recap_quote_guard.py` 额外吃 `lexicon_lock.json` 的 `wrong_terms`。
     - **单位保真审计 + G24（v5.9 新增）**：ASR 常把「66.8 万人」写丢单位成「66.8 万」，后段 LLM 易擅自补成「66.8 万元」；新增 `scripts/unit_fidelity_audit.py` 抽取成品所有「数值 + 单位（万元/万人/亿元/亿人）」，对照 raw 转写 + AI 笔记：源为对侧同量级单位（如源 66.8 万人 → 成品 66.8 万元）且成品非金额语境 ⇒ `high/unit_conflict`「必须修」，写进 `tmp/unit_report.md` 后由 G24（`G24_UNIT_FIDELITY`，`check_quality_gates.py` + `verify_all.py`）判红；金额语境（支出/利润/金额等）降为 `unit_context_money` 待确认，源仅裸「X 万/亿」成品擅自补单位 ⇒ `unit_unattested` 待确认；`--keep 66.8万元` 可豁免。`refine-stage.md` 同步「单位冻结」约束：不得把裸「X 万」擅自补成万元/万人。交付前必跑顺序：`lexicon_lock.py` → `lexical_fidelity_audit.py` → `unit_fidelity_audit.py` → 门禁。

## 必做清单（v4.9.1 合并后强制 4 步）

合并完成 → 渲染 HTML 前，**必做这 4 步**（缺一步视为任务未达标）：

1. **讲师铺垫清理**：跑 `scripts/strip_lecturer_preamble.py` 改写铺垫句式；检查 H2/H3/H4 标题是否含讲师自我介绍/资历类黑名单词（`讲师资历 / 讲师简介 / 自我介绍` 等），命中则**删除整段**
2. **冗余次级标题合并**：检查 H3/H4 下是否只挂 1 个次级标题且自身无引言段；命中则**合并**（删 H3 升级其唯一 H4 为 H3，或删加粗子标题并入 H4）
3. **总结与行动建议章节**：在 cleaned.md 末尾新增 `## N 总结与行动建议` H2（N = 当前 H2 计数 + 1），必须含 3 段：
   - **N.1 全文要点回顾**：用 bullet list 总结前 N-1 个 H2 章节的核心要点（每章 1 个 bullet）
   - **N.2 可执行行动清单**：表格形式（`阶段 / 关键动作 / 量化指标` 3 列），按时间顺序拆解
   - **N.3 决策流程图**：用 `因为 ... 所以 ...` 逻辑链列出决策要素，含 `1./2./3.` 编号
   - **合成必须走护栏**（v5.3）：用 `python scripts/summary_guard.py --compose <base.md> <chapter.md> <out.md>` 合并（仅当总结章是文末最后一个 H2 才替换旧章 + 替换后字数守恒，拒绝无条件 `re.sub` 截断）
4. **培训广告章节删除（v4.9.1 新增）**：检查 H2 标题/正文是否含培训广告类关键词（陪跑 / 服务体系 / 年费 / 高客单服务 / 1v1 辅导课程 / 一对一辅导课程 / 线下诊断服务 / 工程师协助搭建 / 课程原价 / 扫码加入 等），命中则**整章删除**（对应 `TRAINING-AD-CHAPTER` 规约自动检测，详见 `references/规约清单.md`）
5. **verify 全套校验**：跑 `python scripts/verify_all.py <cleaned.md> --raw-md <transcript.md> --html <final.html>` 确认所有规约（含 v4.9 `H3-LECTURER-BIO` + `NO-SINGLE-SUBHEADING` + v4.9.1 `TRAINING-AD-CHAPTER` 等 30 条）PASS
6. **全文版头部总览图元（v5.11 能力 / v5.15 起必跑）**：全文版笔记（非 recap）渲染 HTML 前，必须跑 `python scripts/figspec_overview.py <src_md> <tmp>/overview_spec.json --report <tmp>/overview_report.md`（LLM 步骤，走项目 `_llm_step.py` 注入凭据），然后把 overview spec 的 `figures[0]` **附在**长图 spec 的 `figures` **末尾**合成一份 merged spec，再依次跑 `render_figures.py --spec <merged> --replace --number-figures` → `add_fig_index.py --spec <merged> --title 图表索引` → `markdown_to_html.py`。概览走 `placement:"head"` 自动插入 H1 后、首个 `##` 前，**不占图号**（正文图号与交叉引用零位移）；门禁 `check_visual_diversity.py` 的 **V21** 判「每条 basis 逐字命中原文 + 数字不漂移 + 概览唯一且在首个 `##` 前」，**V22** 判暗色层。overview spec **落 `tmp/`，不进 `output/`**；`output/` 根只放 `_cleaned.md` / `_final.html` / `img/`。

## 项目级 wrapper 推荐（v4.9.1 新增）

**背景**：`scripts/purify_v4_4_hierarchical.py` 即使 prompt 写"每 chunk 1 H2"，LLM 仍倾向产出多 H2；强行降级会破坏 LLM 反映的"自然子主题"结构。**蒋太帅之外的项目**应使用项目级 wrapper。

**已沉淀的 wrapper**（放 `references/project_wrappers/`）：
- **`_purify_strict.py`**：项目级 strict purify，prompt 硬约束（必须用骨架 H2 名、每 H3 ≥ 2 段正文、H3 编号与 H2 一致、禁止 `## 第N章...` 风格、禁止加粗子标题替代 H3/H4）。阿不项目实测：7 块重跑产出 0 空 H3 + 0 编号错位。
- **`_merge_parts_v2.py`**：项目级 merge v2，**不做 H2→H3 降级**（信任 LLM 结构），只做 H1 加总 + "第N章"前缀 + 检测空 H3 合并。

**何时使用**：
- 默认：新会话启动 long-doc 任务，**直接用项目级 wrapper**，不用 skill 原版 `purify_v4_4_hierarchical.py` + 已废弃的 `_merge_parts_to_skeleton.py`
- 例外：蒋太帅项目仍可用原版（因为骨架短 + 7 章恰好对齐）

**调用示例**：
```bash
PYTHONIOENCODING=utf-8 python references/project_wrappers/_purify_strict.py \
    # 自动读 AV_DIR/tmp/<stem>_skeleton.md + AV_DIR/tmp/parts/part*.md,输出 part*_strict.md
PYTHONIOENCODING=utf-8 python references/project_wrappers/_merge_parts_v2.py \
    # 自动合并 part*_strict.md → <stem>_cleaned.md
```

**详见 `references/gotchas.md` "信任 LLM 结构,不要强行 H2→H3 降级" 段**

## 通用质量门与停止条件

```
执行 → 验收 → 通过则继续
             ↓
          失败则最多修正 2 次
             ↓
      连续 3 次同类失败 → 暂停并请求人工介入
```

保留率仅作诊断指标；若低于 55% 必须解释原因并复核 5 类实质资产完整性。HTML 渲染失败立即停止并报告依赖缺失；图片生成模型不可用时跳过该张配图但不阻塞整体交付，并在最终报告中列出缺失图位。

## 高优先级 gotchas（短版）

- 输出文件名禁止 `merged_document_final.docx` 等通用名，使用文章标题或 `<源名>_final.html`；
- 标题降级必须用占位符回填两步法，禁止连续 `re.sub` 同前缀；
- `Set-Content -Encoding UTF8` 等价于带 BOM；写文件请用字节级或显式 `UTF8Encoding($false)`；
- 终端输出含 emoji 时先设 `PYTHONIOENCODING=utf-8`；
- 跨平台含中文路径，shell 调用 Python 推荐先 `cd` 源目录再执行；
- **讲者铺垫不能用纯 regex**：变体太多，LLM 语义处理才稳定（见 `scripts/strip_lecturer_preamble.py`）；
- **术语纠错不能用单一防线**：L1（ASR prompt）+ L2（validate_terms）+ L3（post_pass_terms）缺一不可，老草任务复盘证实 LLM 净化会放大而非纠正错词；
- **新术语加进术语表时**：必须同步更新 `scripts/post_pass_terms.py` 的 `SAFE_REPLACEMENTS` 表（一条新术语 = 一条新替换规则），否则下次任务该错词仍会漏网；
- **不要跳过 `_post_terms_fix` 直接 `_purify_smooth`**（v4.16 新增）：LLM 是错词放大器（v4.7 老草任务实证），必须先规则替换 ASR 错词（石木床→实木床、权占→全站等），再让 LLM 通顺化
- **不要让 `_purify_smooth` 单块 > 8K chars**（v4.16 新增）：LLM 任务过重会"自由发挥"编造通用模板（如"价格带布局的重要性"、"总结与展望"），实测智篆 2026-09-17 项目首版 v7 跑了 26 块，每块编造了不存在的章节；必须按 H2 切分 + 长 H2 按 H3 再切
- **不要用 `SMOOTH_PROMPT` 处理跨章节合并**（v4.16 新增）：每 H2 章节必须独立调 LLM，否则 LLM 会编造跨章节内容
- **项目级 ASR 错词规则按"长词在前、短词在后"顺序**（v4.16 新增）：避免短词误匹配（如"权占"必须在"权值"前替换）。详见 `scripts/_post_terms_fix.py`（skill 标准 + 数据驱动 YAML 配置）
- **PURIFY_PROMPT 不删时间戳是历史 bug**（v4.16 文档化）：原 prompt "保留时间戳行格式"是 v4.5 之前的设计 bug，LLM 输出仍可能保留 `[XXXXXs → XXXXXs]` 前缀；`_purify_smooth` 强制删除，但要在 verify 后做最终检查（`grep -c "^\["` 应为 0）
- **不要用 `_purify_smooth` 单步解决所有问题**（v4.16 新增）：通顺化只能改写原文，不会修复 LLM 删减过度的章节。如果 verify NO-INFO-LOSS FAIL（CJK 保留率 < 35%），需手动 enrich 第 1 章和末段补 5 类资产

更细的失败模式见 `references/gotchas.md`。

## 工作目录与产物布局（v4.25 改版）

三个目录变量，**先定后跑**。Step 0.5 必问，详见 `references/av-end-to-end-checklist.md` § Step 0.5。

| 变量 | 取值 | 谁决定 |
|---|---|---|
| `AV_DIR` | 第一个音视频所在目录 | 客观事实,自动取(**不是** CWD,**不是** skill 安装目录) |
| `OUT` | 交付目录 | **Step 0.5 三选一**:① `AV_DIR` 本身 ② `AV_DIR/<第一个音视频名>`(默认) ③ `AV_DIR/output` |
| `TMP` | `AV_DIR/tmp` | 固定,**无选项** |

### 目录形状

```
AV_DIR/
├── 01.第一天上午.mp3                 ← 用户原始素材（不动）
├── tmp/                            ← 全部中间文件与脚本（固定）
│   ├── <stem>_transcript_raw.md
│   ├── <stem>_transcript.md
│   ├── <stem>_terms_report.json
│   ├── <stem>_skeleton.md
│   ├── parts/
│   ├── crv-out-*/
│   ├── asr_corrections.yaml        ← 项目级错词表
│   └── *.py                        ← 一次性脚本 / 补丁 / 审计报告
└── <OUT>/                          ← 交付目录（三选一）
    ├── <stem>_cleaned.md           ← ⭐ 净化主产物
    ├── <stem>_final.html           ← ⭐ 最终交付
    └── img/                        ← 配图（Phase 1.8 跑过才有）
```

### 两条硬约束

1. **交付目录只放交付物**:`<stem>_cleaned.md` / `<stem>_final.html` / `img/`。任何 `.json` / `.py` / `_raw` / `_transcript` / `_skeleton` / `crv-out-*` / `parts/` 出现在 `OUT` 根目录即违规。
2. **中间文件与脚本一律进 `TMP`**：包括临时 markdown、审计报告、分组计划 JSON、补丁脚本、ASR 产物、关键帧目录。

### 旧文档里的路径怎么读

v4.24 及更早的示例把 `output/` 写死。v4.25 起按下表读：

| 旧写法 | 新读法 |
|---|---|
| `output/<stem>_cleaned.md`、`output/<stem>_final.html` | `<OUT>/<stem>_cleaned.md`、`<OUT>/<stem>_final.html` |
| `output/test-crv2/...`(中间产物) | `<TMP>/...` |
| `output/crv-out-*`、`output/parts/` | `<TMP>/crv-out-*`、`<TMP>/parts/` |

用户选 ③ 时 `<OUT>` 物理上就叫 `output/`，旧写法恰好仍然成立 —— 三种选择只是目录名不同，流程完全一致。

**verify_all.py 调用**:

```bash
python <SKILL>/scripts/verify_all.py <OUT>/<stem>_cleaned.md \
  --raw-md <TMP>/<stem>_transcript.md \
  --html <OUT>/<stem>_final.html
```

**regression_test.py**：蒋太帅 case 默认 path 指向源目录根的 `<stem>_numbered.md`(兼容旧 `test_cases.json`)；按 v4.25 收纳时把 numbered.md 放到它期望的位置即可，不改脚本。

完成时必须向用户报告三个绝对路径(`AV_DIR` / `OUT` / `TMP`)、`TMP` 里关键中间件清单、`<OUT>/img/` 中已生成的图片清单,并附上 `verify_all.py`、`verify_html.py`、`regression_test.py` 的输出。

## 实现状态说明（2026-10-12 重建)

> **本节用途**:让用户在加载 skill 时,**5 秒内**看清 SKILL.md 描述的脚本哪些是真有、哪些只是 changelog 提及。当脚本未实现时,本节给出**当前 LLM 兜底方案**。

### ✅ 已实现脚本(26 个,可直接调用)

| 脚本 | 来源 | 验证方式 |
|---|---|---|
| `scripts/doc_to_md.py` | v3.8 字节级继承 | 单元测试 |
| `scripts/markdown_to_docx.py` | v3.8 字节级继承 | `validate_skill.py` |
| `scripts/markdown_to_html.py` | v3.8 字节级继承 | `verify_html.py` |
| `scripts/generate_image.py` | v3.8 字节级继承 | 单元测试 |
| `scripts/ocr_images.py` | v3.8 字节级继承 | 单元测试 |
| `scripts/renumber_headings.py` | v3.8 字节级继承 | `tests/test_renumber.py` |
| `scripts/test_renumber.py` | v3.8 字节级继承 | 自跑 |
| `scripts/validate_skill.py` | v3.8 字节级继承 | 自跑 |
| `scripts/verify_docx.py` | v3.8 字节级继承 | 自跑 |
| `scripts/verify_html.py` | v3.8 字节级继承 | 自跑 |
| `scripts/xmind_to_md.py` | v3.8 字节级继承 | 单元测试 |
| `scripts/asr_faster_whisper.py` | v5.4 增量(2026-12-27,**热词/初始提示词注入** `--hotwords[-file]` / `--initial-prompt[-file]`；懒加载 faster_whisper) | `tests/test_asr_hotwords.py` |
| `scripts/extract_terms.py` | v4.x 增量(2026-09-28) | 单元测试 |
| `scripts/fix_bad_extract_terms.py` | v4.x 增量(2026-09-28) | 单元测试 |
| `scripts/post_pass_terms.py` | v4.x 增量(2026-09-28,**简化版**) | 自跑 |
| `scripts/safe_replacements_2.json` | v4.x 增量(2026-09-28) | 配 post_pass_terms.py |
| `scripts/utils.py` | v4.x 增量(2026-09-28) | 跨脚本共用 |
| `scripts/verify_all.py` | v4.32 增量(2026-12-18,**18 条规则**,新增 `HEADING_NUMBER_FORM`) | 自跑 |
| `scripts/render_figures.py` | v5.2 增量(2026-12-25,**24 族图元**：16 族基础 + v5.1 P9 新增 8 族 阶梯递进/闭环流程/汇流机制/辐射拓扑/卡片矩阵/实比柱/上下文块/路径链；契约 v2 的「族名｜形态说明」+ 主题 token + 逐图主题 + 图号编号) | `tests/test_figure_families.py` / `test_figure_depth_gates.py` / `test_figure_depth_theme.py` / `test_figure_interactive_variants.py` / `test_figure_ref_theme.py` |
| `scripts/_crop_insert_frames.py` | v4.x 增量(2026-09-29,Phase 1.8 Stage 3) | `tests/test_crop_insert.py` |
| `scripts/_stage1_score.py` | v4.x 增量(2026-09-29,Phase 1.8 Stage 1) | `tests/test_crop_insert.py` |
| `scripts/_stage2_decide.py` | v4.x 增量(2026-09-29,Phase 1.8 Stage 2) | `tests/test_crop_insert.py` |
| `scripts/_llm_vision.py` | v4.x 增量(2026-09-29) | 跨脚本共用 |
| `scripts/refine_stage.py` | v4.26 新增(2026-12-09,Phase 2.7 LLM 精炼) | 自跑 + 项目实测 |
| `scripts/check_long_paragraphs.py` | v4.27 新增(2026-12-09,长段落三分口径检查) | 自跑 + 项目实测 + 坏样本判红 |
| `scripts/check_html_anchors.py` | v4.27 新增(2026-12-09,HTML 锚点静态检查) | 自跑 + 项目实测 + 坏样本判红 |
| `scripts/edge_interactive_check.mjs` | v4.27 新增(2026-12-09,Edge CDP 真实点击验收) | 自跑 + 项目实测(9/9 通过) |
| `scripts/render_figures.py` | v4.29 新增(2026-12-15,图元生成：表格/列表/年份段落 → 8 族图元, source 逐字匹配不上就不出图) | 自跑 + 样例实测(5/5 图元) |
| `scripts/check_visual_diversity.py` | v5.7 增量(2026-12-27,图元质量门禁 **V1–V20**：V4 类型多样性**按族名统计**（拆「｜」取前缀）；v5.1 补 V13–V17；v5.2 补 V18 图号交叉引用；v5.5 补 V19 备注去过程化；v5.7 V19 策略升级 + V20 版式防重叠)；v5.11 补 **V21 概览图门禁**（basis 逐字 / 数字守恒 / 条目规模 / 角色唯一 / 落位在首个 `##` 之前）+ **V18 窄豁免**（概览图不占图号 ⇒ 不算「未编号图元」)；v5.12 补 **V22 暗色 token 层门禁**（挂载 `dark_token_gate`，只对 HTML 页面生效）⇒ 现状 **V1–V22** | `tests/test_figure_depth_gates.py` / `test_figure_ref_theme.py` / `tests/test_timeline_layout.py` / `tests/test_overview_gate.py` / `tests/test_dark_tokens.py` 等 |
| `scripts/dark_token_gate.py` | v5.12 新增(2026-12-28,**V22 页面级暗色 token 层判定**：① 长文页声明 `color-scheme: light dark`（recap 页不得有）；② 暗色块每条选择器都带 `body:not(.recap)`、源序晚于主题预设、token 规则命中 figure 级预设；③ 暗色 token 集合与亮色 `:root` 完全一致；④ 亮色 CSS 里的硬编码色选择器逐条覆盖) | `tests/test_dark_tokens.py` |
| `scripts/render_figures.py` | v5.11 增量(2026-12-28,**25 族图元**：新增「总览」族 —— `svg_overview()` 四层 builder（论点 / 指标 / 要点 / 路径）；`placement:"head"` 头部注入（H1 之后、首个 `##` 之前，不分配 `data-figure-number`、不占图号）；输出 `data-visual-role` / `data-visual-basis`（可见文字 + basis 序列化，V21 据此判数字漂移）) | `tests/test_overview_render.py` / `tests/test_figure_p3_families.py` |
| `scripts/figspec_overview.py` | v5.11 新增(2026-12-28,**总览图元规格生成器**：提示词 → 规范化 → 校验 → 重试四段式；`thesis`/`metrics`/`items`/`path` 四层结构，每层带 `basis` 原文出处并逐字接地；阈值 `LIMITS` 为**单一来源**，`overview_gate.py` 从此 import) | `tests/test_overview_spec.py` |
| `scripts/overview_gate.py` | v5.11 新增(2026-12-28,**总览图元门禁库**：V21 判定 —— basis 存在且逐字命中、数字不漂移、条目数在 `LIMITS` 区间、caption/insight 无处理过程话术；概览图角色唯一 + 必须在首个 `##` 之前落位；阈值 import `figspec_overview.LIMITS`，不另立一份) | `tests/test_overview_gate.py` |
| `scripts/check_recap.py` | v5.10 增量(2026-12-28,recap 独立门禁 **R1–R15**：零位图/多样性/溯源(R3 整串优先、否则逐段)/锚点/自包含/骨架/密度/R8 零脚本/R9 图元密度/R10 图元保真/R11 溯源边界/R12 流水线可复现/R13 引文质量/R14 强调密度/R15 重复度) | `tests/test_recap_pipeline.py` / `test_recap_fidelity_gates.py` / `test_recap_quote_guard.py` / `test_recap_density_gates.py` |
| `scripts/recap_density_gate.py` | v5.10 新增(2026-12-28,R14 强调密度 + R15 重复度的判定与阈值常量；口径变更必须重新用双样本标定) | `tests/test_recap_density_gates.py` |
| `scripts/recap_style_policy.py` | v5.10 新增(2026-12-28,recap 套话单一策略：命中判定 / 清洗 / 生成侧提示词清单三处共用) | `tests/test_recap_density_gates.py` |
| `scripts/figspec_recap.py` | v5.10 增量(2026-12-28,recap 生成器：模块摘要/洞察提示词去套话 + 兜底改内容型 + 空洞察不落占位块) | `tests/test_recap_pipeline.py` |
| `scripts/recap_quote_guard.py` | v5.4 新增(2026-12-27,P1-4 引文质量守卫：错词库+破碎句+口癖+长度+引号括号；`--pick-from` 选句 / `--recap` 校验；兼作 check_recap R13) | `tests/test_recap_quote_guard.py` |
| `scripts/heading_numbering.py` | v4.32 新增(2026-12-18,标题编号公共工具：R1/R2 互斥剥离 + 形态校验) | `tests/test_heading_numbering.py`(21 例通过) |

### ⚠️ SKILL 描述但**未实现**的脚本(18 个,LLM 兜底)

> 这些脚本在 SKILL.md 主体 / 规约表 / Gotchas 中被引用,但 `scripts/` 下没有对应文件。
> 当前由主代理或子代理的 **LLM 直接执行**相应步骤兜底(不阻塞交付,只是不可复用)。

| 脚本 | SKILL 引用位置 | LLM 包底方案 | 优先级 |
|---|---|---|---|
| `_post_terms_fix.py` | v4.16 changelog | **P0 已补齐**(2026-10-12) | P0 ✅ |
| `purify_v4_4_hierarchical.py` | v4.4 changelog | **P1 已补齐**(2026-10-12) | P1 ✅ |
| `_purify_smooth.py` | v4.16 changelog | **P1 已补齐**(2026-10-12) | P1 ✅ |
| `transcribe_via_crv.py` | v4.4 changelog | **P1 已补齐**(2026-10-12) | P1 ✅ |
| `extract_skeleton.py` | v4.4 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `per_section_stats.py` | v4.4 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `regression_test.py` | 必跑命令 | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `strip_lecturer_preamble.py` | 规约表 | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `strip_role_persona.py` | 规约表 | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `strip_nested_numbering.py` | 规约表 | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `check_no_markdown_corruption.py` | v4.12 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `fix_bad_extract_terms_inline.py` | v4.12 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `strip_asr_terms.py` | 规约表 | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `last_section_reprocess.py` | v4.4 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `_pre_merge_semantic_check.py` | v4.15 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `asr_quality_check.py` | v4.11 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `glossary_expand.py` | v4.11 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |
| `build_per_lecture_asr_corrections.py` | v4.11 changelog | **P2 已补齐**(2026-10-12) | P2 ✅ |

**全部 18 个未实现脚本均已补齐 ✅**

### ⚠️ SKILL.md 引用但**未实现**的 references

> 2026-10-12 全部补齐 ✅

### ⚠️ `verify_all.py` 当前实现 12 项校验

| 已实现(12 项) | SKILL.md 描述 |
|---|---|
| FRONTMATTER / LINKS / CJK_RATIO | 30 条规约校验(基础 3 项) |
| NO_DOC_META_HEADER (v4.10) | |
| NO_DOC_META_BLOCKQUOTE (v4.17) | |
| H3_LECTURER_BIO (v4.9) | |
| NO_SINGLE_SUBHEADING (v4.9) | |
| TRAINING_AD_CHAPTER (v4.9.1) | |
| NO_NESTED_NUMBERING (v4.4) | |
| H4_PER_H3_MAX (v4.4) | |
| H4_TOTAL_MAX (v4.4) | |
| NO_ORPHAN_H3 (v4.4) | |

LLM-driven 规约(NO-LECTURER-PREAMBLE / NO-ROLE-PERSONA-EXTENDED 等)仍由 Phase 1.7 / strip_*.py 负责,verify 暂跳过。
完整 30 条规约定义见 `references/规约清单.md`。

**补齐路线图**:见 `task.md` P0/P1/P2 三段;每补齐一个脚本立即跑单元测试 + verify_all.py。

### ⚠️ SKILL.md 引用但**未实现**的 references

> 2026-10-12 全部补齐 ✅

### ⚠️ `verify_all.py` 当前实现 12 项校验(2026-10-12 扩展)

| 已实现(12 项) | SKILL.md 描述 |
|---|---|
| FRONTMATTER / LINKS / CJK_RATIO | 30 条规约校验(基础 3 项) |
| NO_DOC_META_HEADER (v4.10) | |
| NO_DOC_META_BLOCKQUOTE (v4.17) | |
| H3_LECTURER_BIO (v4.9) | |
| NO_SINGLE_SUBHEADING (v4.9) | |
| TRAINING_AD_CHAPTER (v4.9.1) | |
| NO_NESTED_NUMBERING (v4.4) | |
| H4_PER_H3_MAX (v4.4) | |
| H4_TOTAL_MAX (v4.4) | |
| NO_ORPHAN_H3 (v4.4) | |

LLM-driven 规约(NO-LECTURER-PREAMBLE / NO-ROLE-PERSONA-EXTENDED 等)仍由 Phase 1.7 / strip_*.py 负责,verify 暂跳过。
完整 30 条规约定义见 `references/规约清单.md`。

---

## 运行时差异

Claude Code / Codex / 弱 runtime 之间的工具与路径差异见 `references/runtime-compatibility.md`；普通任务无需加载。

## v4.17 新增 Gotchas（4 条）

- **禁止用脚本 regex 处理"讲师/学员"角色前缀**：regex 无法识别"讲师总结"是否在引号内（v4.10 规则例外），无法区分"讲师"作名词（讲师证）vs 作主语（讲师指出）。Phase 1.7 必须由 LLM 调用处理，不允许 `sed 's/讲师//g'` 类批量替换。详见 `references/phase-1.7-semantic-pass.md`。
- **禁止用 sed/awk 批量替换 ASR 同音错词**：v4.7 老草任务实证 LLM 是错词放大器，v4.16 智篆任务证实 dict 替换后 LLM 仍可能引入新错词。错词修复必须在 LLM 净化**之前**用 `_post_terms_fix.py` 字典替换，**之后**用 LLM 二次语义校验，禁止跳过 LLM 这一关直接靠 regex。
- **禁止跳过 Phase 1.7 直接 Phase 3**：v4.18 起 6 条硬规约（NO-DOC-META-BLOCKQUOTE / NO-ROLE-PERSONA-EXTENDED / HIERARCHICAL-NUMBERING / NO-ORPHAN-WORDS / NO-META-LECTURE-PREAMBLE-IN-SECTION / NO-SINGLE-LINE-BLOCKQUOTE-CALLOUT）全靠 Phase 1.7 LLM Semantic Pass 守。跳过此步 → cleaned.md 直接含角色污染 / 无编号 / 错词残留 / 转录元数据 / 讲师铺垫段 / 单行 blockquote，verify_html.py 不会 catch 这些。
- **禁止用 markdown 渲染器把 `<hr>` 当成段落**：markdown_to_html.py 不识别 `---` 为 HR，会渲染成 `<p>---</p>`，触发 verify_html.py 的 frontmatter artifact FAIL `17b`。要么删除 `---` 行，要么直接写 `<hr>` HTML 标签，要么用 `===` 替代（部分 markdown 渲染器支持 `===` 作为 H1 下划线，但更稳的是直接删 `---`）。
- **禁止 LLM 优化时"自由发挥"重写内容**：Phase 1.7 LLM Semantic Pass 必须严格按 6 条规约 + 整体质量深化清单执行，禁止新增章节、删除原文没有的总结章内容、把 H2 标题加粗。LLM 是工具不是作者。
- **禁止 LLM 优化时新增单行 `>` blockquote**（v4.18 新增）：LLM 倾向用 `>` 引用块作为视觉强调工具，但单行 blockquote 是视觉噪声（占行高 + 颜色差异小）。视觉强调一律用 `**加粗 inline**` 段落或合并到上下文。例外：多行 `>` box（≥2 行）作为"核心结论 box"是合法的。详见 `references/phase-1.7-semantic-pass.md` 规约 6。
- **禁止 LLM 优化时保留讲师铺垫段**（v4.18 新增）：章节正文内禁止出现课程安排/教学策略/回顾上次/现场写不单独发资料类讲师铺垫。这些是 ASR 转录产物，不增加信息量，应提炼为一句话目标陈述或直接删除。章节标题如"课程说明与本节目标/本节说明/课程概览"应改为实质性标题（如"本节核心结论"）。详见 `references/phase-1.7-semantic-pass.md` 规约 5。

## v4.18 新增 Gotchas（2 条）

- **禁止 LLM 优化时新增单行 `>` blockquote**（v4.18）：LLM 倾向用 `>` 引用块作为视觉强调工具，但单行 blockquote 是视觉噪声（占行高 + 颜色差异小）。视觉强调一律用 `**加粗 inline**` 段落或合并到上下文。例外：多行 `>` box（≥2 行）作为"核心结论 box"是合法的。详见 `references/phase-1.7-semantic-pass.md` 规约 6。
- **禁止 LLM 优化时保留讲师铺垫段**（v4.18）：章节正文内禁止出现课程安排/教学策略/回顾上次/现场写不单独发资料类讲师铺垫。这些是 ASR 转录产物，不增加信息量，应提炼为一句话目标陈述或直接删除。详见 `references/phase-1.7-semantic-pass.md` 规约 5。

## v4.19 新增 Gotchas（3 条）

- **禁止用脚本 regex 强制按时间戳插图**（v4.19 新增）：Phase 1.8 必须用 LLM 语义匹配（Stage 1 OCR-only 猜 H3 → Stage 2 看帧 + ASR 决定 h3_target），时间戳 ±60s 容差不够鲁棒,ASR 错位会插错位置。LLM 看帧 + ASR 上下文才是正解。详见 `references/phase-1.8-frame-crop.md` §11 反模式。
- **禁止跳过 Stage 2 直接用 Stage 1 的 h3_hint**（v4.19 新增）：Stage 1 只看 OCR,可能猜错 H3;Stage 2 看实际帧 + ASR 才决定 h3_target,二者分工不同,合并会丢失精度。`crop_decisions.json` 必须经过 Stage 2 产出,不允许直接拿 `top8.json` 当输入跑 Stage 3。详见 `references/phase-1.8-frame-crop.md` §4.2 h3_hint 与 h3_target 关系。
- **禁止 LLM 把讲师当主题插入**（v4.19 新增）：即使 prompt 强排除讲师/片头/logo,LLM 仍可能误判把讲师头像当主题。`score ≥ 0.65` 是兜底阈值,低于此分数的帧 Stage 3 自动跳过,不插入 cleaned.md。Stage 3 必须包含 caption 非空校验（qa-gates 规则 38）。详见 `references/phase-1.8-frame-crop.md` §12 已知陷阱。

## v4.21 新增 Gotchas（2 条）

- **禁止 LLM 净化产物保留半角标点**（v4.21 新增）：LLM 默认输出英文键盘标点（`,` `;` `:` `.` 等）是默认行为，即便经过 6 条硬规约强制规约，标点仍会回退到半角。**脚本 `normalize_cn_punctuation.py` 是最终兜底，必须跑**。详见 `references/cn-punctuation.md`。

## v4.24 新增 Gotchas（3 条）

- **不要用「绝对条数」卡 H4**（v4.24 新增）：`H4_TOTAL_MAX = 50` 这类与文档规模无关的常量，在 5 万字符文档上合理，在 20 万字符文档上就是「禁止使用 H4」。判据：**任何标题层级的数量上限都必须按文档字符数比例化**（`max(基数, 字符数/每个标题承载字符数)`），否则长文档只会被压成扁平结构。同理 `H4_PER_H3_MAX ≤ 3` 会让「一个 H3 带 4–18 个 H4」这种最自然的讲义结构直接不可能。
- **不要靠 `NO_SINGLE_SUBHEADING` 兜「一个 H3 只挂一个 H4」**（v4.24 新增）：该规则本意是消除冗余层级，但当它是唯一出路时，会把「H3 下只放 1 个 H4」全部判死，逼模型把 H4 提升成 H3。正确做法：允许 H3 带 1..N 个 H4，只在**整篇 H4 极少**或**该 H4 与 H3 完全同义**时才判冗余。
- **场次标签不是标题内容**（v4.24 新增）：ASR 分场转录会在每个 H3 前留 `第二天上午：` 前缀（本项目 431/434 命中）。这是采集痕迹而非信息，必须剥离。但**不要**改成 `> 覆盖：第一天上午` 块引用注记 —— 会直接撞 `NO-DOC-META-BLOCKQUOTE`。溯源写到 `_handoff.md` / `_purge_stats.md` 即可。
- **禁止在标点规范化时破坏 markdown 结构**（v4.21 新增）：`#` 标题 / `-` 列表项 / `|` 表格 / `[](url)` 链接 / `![]()` 图片 / `` ` `` inline code / ` ``` ` fenced code 都必须保留为半角。修复半角反引号替代的常见错误是用 sed/awk 全文替换，会破坏上述结构。必须用行级状态机 + 正则保护。详见 `references/cn-punctuation.md` §三层防护。

## v4.25 新增 Gotchas（3 条）

- **禁止用 sed 批量替换「课程 / 讲师」**（v4.25 新增）：这两个词在正文里常是专有名词的一部分（`推广课程` / `课程表` / `讲师证`），批量替换会把文档改坏，且无法判断引号上下文。正确做法：定位框架词所在行 → 逐条定点改写标题 / 句子 → 残留扫描（见 `references/content-rules.md` §9.3）。
- **禁止为了「去框架词」删内容**（v4.25 新增）：`课程 / 讲师` 是表述层问题，不是内容问题。把整节删掉会直接丢信息，撞信息量守恒。改写后必须照跑守恒体检（数值 token / 关键术语逐项比对）。
- **标题里的框架词最容易漏**（v4.25 新增）：正文改干净了，标题还留着 `1.1 课程缘起…` / `## 7. …答疑`，成品依然是「课堂记录」而不是「长文」。标题、frontmatter `title:`、H1 都在 `NO-COURSE_LEXICON` 扫描范围内。

## v4.26 新增 Gotchas（4 条）

- **「口语化重、罗嗦、长段落不分层」不要用脚本硬改**（v4.26 新增）：删词、替换同义词只会越改越碎。正确做法是把正文交给大模型改写（`scripts/refine_stage.py`），脚本只守「不能丢什么」。改写守恒口径见 `references/refine-stage.md` §3。
- **长段落统计必须区分段落 / 列表项 / 表格行**（v4.26 新增）：用「空行切块」整体算长度时，一个 6 条的列表组会被算成一个 400 字的"超长段落"，得到**假的长段落清单**（实测「还有 11 个长段」实为 1 个）。表格行天然长，**不参与**该统计。
- **Markdown 列表项之间留空行会打断编号**（v4.26 新增）：渲染器曾无条件在空行处切断列表 ⇒ `1.`/空行/`2.` 变成两个 `<ol>` ⇒ 浏览器里每项都从 1 重新编号。`markdown_to_html.py` 已修（空行处向前看同类列表项），`verify_html.py` 第 23 项做机器门禁。
- **模型会丢掉段首的 `**加粗主旨**`**（v4.26 新增）：这是**格式守恒**问题，不是文字判断 —— 用脚本机械补回（`restore_bold()`），补的时候先收敛 `****X****` 重复加粗，且不要给已经在加粗范围内的词再加一层。

## v4.27 新增 Gotchas（8 条）

- **机器守恒 ≠ 人读得通**（v4.27 新增）：六重守恒只保证「东西没丢」，压缩过度会产生「守恒但读着别扭」的句子（指代悬空 / 成分残缺 / 并列项残缺 / 因果链断裂 / 半句）。这类问题**机器判不了**，LLM 精炼后必须**人工通读**一遍（清单见 `references/refine-stage.md` §8）。
- **通读报告要分两层**（v4.27 新增）：「真缺陷（普通读者会卡住/误解）」与「可选润色（措辞偏好、行业口语）」必须分开列。把行业口语也报成缺陷，报告就没人信了。
- **别用「空行切块、整体算长度」统计长段落**（v4.27 新增）：这是 v4.26 坑的**复发点**，已工具化 —— `scripts/check_long_paragraphs.py` 按散文段/列表项/表格行**三分**统计，报告三个数字分开列。
- **Edge headless 对中文路径静默失败**（v4.27 新增）：含中文的 `file://` URL 或输出路径 ⇒ `ERR_FILE_NOT_FOUND`，且**不产出文件、退出码仍是 0**。先把 HTML 复制到**纯 ASCII 临时目录**再渲染。
- **平滑滚动不能用固定 sleep 断言**（v4.27 新增）：页面开了 `scroll-behavior: smooth` 后，点了锚点动画还没走完，固定 sleep 会**假失败**。要轮询 `window.scrollY` 直到稳定、并确认目标真的到位。
- **复位滚动会吞掉后续点击**（v4.27 新增）：开了 `scroll-behavior: smooth` 后，测试用的 `scrollTo(0,0)` 本身也是平滑动画；动画未结束就 click 锚点会被吞掉（表现：点了没反应、`scrollY` 停在 0）。复位用 `window.scrollTo({top:0, behavior:'instant'})` 显式覆盖 CSS。
- **只查静态断链 ≠ 锚点能用**（v4.27 新增）：静态检查只证明「锚点 id 存在」，证明不了「点得动、跳得准」。交付带目录的 HTML 时跑 `scripts/edge_interactive_check.mjs`（Edge + CDP 真实点击）。
- **本机 Python 没有 websocket 库**（v4.27 新增）：交互式浏览器验收脚本用 **Node** 写（Node ≥22 自带全局 `WebSocket`，无需 npm 依赖）。
## v4.29 新增 Gotchas（6 条）

- **「有图」不等于「有表达力」**（v4.29 新增）：每个图元必须声明 5 个 `data-visual-*` 属性（id / type / title / relation / source），其中 `relation` 回答「这张图表达什么关系」、`source` 回答「依据哪句原话」。缺任一项 ⇒ 判红。
- **图必须能溯源到逐字子串**（v4.29 新增）：`data-visual-source` 必须是源文的**逐字子串**，机器校验（`scripts/check_visual_diversity.py`）。填不上就**不出图** —— 不要用「自己总结的一句话」凑数，那会让溯源字段退化成装饰。
- **图注覆盖率必须 100%**（v4.29 新增）：每个 `<figure>` 都要有 `<figcaption>`。只有图没有注，读者不知道图想说什么，图就退化成装饰。
- **别把「识别到的结构」直接当图元族**（v4.29 新增）：8 族枚举按**表达价值**选，不按表格结构选。通篇表格都识别成「对照」图 ⇒ 触发 `VISUAL-TYPE-DIVERSITY`（单一类型 >60% 判红）。
- **别在渲染层对每行无条件 escape()**（v4.29 新增 · v4.28 遗留）：inline SVG / figure 块必须**原样透传**（`collect_raw_block()`），否则 `<svg>` 变成可见文本，图等于没画。`scripts/verify_html.py` 第 25 项判红。
- **单行「伪表格」会让渲染器死循环**（v4.29 新增）：`render_table()` 对只有一行的表格返回 `("", start)`，若调用方不推进 `i` 就是**无限循环**（本轮实测复现）。已修：退化为普通段落并强制前进一行。
## v4.30 新增 Gotchas（8 条）

- **recap 不是长文的缩写版**（v4.30 新增）：recap 是**重排 + 图元化 + 语义化**后的独立产物，骨架固定为 kicker → hero H1 → lede → chips → PART → module（`references/recap-spec.md` §2）。把长文删几段当 recap ⇒ 读者仍要逐段扫，recap 失去意义。
- **别拿 refine 的守恒门禁卡 recap**（v4.30 新增）：六重守恒要求「数值/术语零丢失」，recap 要求「提炼」，二者**语义直接冲突**。recap 走 `scripts/check_recap.py` 独立门禁（R1–R15），与长文门禁互不干涉。
- **别改长文的默认渲染行为去适配 recap**（v4.30 新增；v5.12 口径更新）：`markdown_to_html.py` 的 `--recap` 是**可选开关**，默认关闭；v4.30 已回归验证「不带 `--recap` 时输出不受 recap 影响」（v5.12 起共享 CSS 增长文暗色层，长文 HTML 字节会变，见 v5.12 变更块）。改默认路径去迁就 recap 会污染 `_final.html`。
- **recap 的图只能画「原话」**（v4.30 新增）：`data-visual-source` 必须是**原始长文**的逐字子串（`check_recap.py` R3）。LLM 重排时顺手「润色」句子 ⇒ 溯源失效，recap 变成二次创作。
- **recap 必须单文件自包含 + 零位图**（v4.30 新增）：零 `<img>`、零 `<script>`、零外链资源（R1 / R5）。「图文并茂」靠矢量 / HTML 组件，不靠位图；插一张外链配图会让分享立刻挂图。
- **recap 的骨架元素不是可选的**（v4.30 新增）：kicker / 唯一 H1 / lede / PART / module 五者齐备（R6）；每个 module 内洞察 ≤1、关键词 ≤3（R7）。旁注（`> [!note]`）不得承载唯一信息量。
- **`re.split` 的正则别用捕获组**（v4.30 新增 · v4.29 遗留）：`(→|->)` 会把分隔符本身也切出来 ⇒ 流程图里出现只装着「→」的假步骤。必须用非捕获分组 `(?:→|->)`。
- **渲染/门禁脚本必须带超时，且别用管道吞退出码**（v4.30 增补）：`cmd | tail` 的退出码是 **tail 的**（实测 `false | tail` → 0），进程被外部杀掉时 stdout 缓冲一并丢弃 ⇒ 输出为空、退出码"成功"，挂死被伪装成静默失败（v4.28 P1 实测：渲染死循环 → `EXIT=-1` / `exit=127` / 空输出三种假象）。三条纪律：① 长脚本一律 `timeout 20 python scripts/x.py ...`；② 需要管道时用 `${PIPESTATUS[0]}` 取真实退出码，不要用 `echo "exit=$?"`（会取到管道尾的码）；③ 渲染类改动先跑 `tests/test_render_guard.py`（子进程硬超时 + 伪表格/图元密集两个用例），挂死会变成**测试失败**而不是无声卡住。

## v4.31 新增 Gotchas（4 条）

- **recap 的交互一律走纯 CSS**（v4.31 新增）：折叠用 `<details>`、切换用 `:checked`、主题用 `:has()`。**不写 `<script>`、不写 `onclick=`** —— R5 挡 `<script>`、R8 挡内联事件与 `javascript:` URL。理由不是洁癖：recap 是**可分享的单文件**，部分渠道会剥离脚本 ⇒ 交互静默失效而读者以为坏了。
- **折叠靠骨架指令 `<!-- fold -->`，别手搓 HTML**（v4.31 新增）：写在标题**下一行**（`###` / `##` 都行），渲染成 `details.fig-fold` + 标题进 `<summary>`（点标题即折叠）。手写 `<details>` 会让正文**绕过 Markdown 解析**（`collect_raw_block()` 是原样透传，块内 Markdown 不解析）。
- **目录折叠后 R4 仍要能命中 TOC**（v4.31 新增）：`<details class="toc-fold">` 只做**外层**包裹，内层必须保留 `<div class="toc">` —— `check_recap.py` 的 `TOC_RE` 是 `<div class="toc">.*?</div>`，把 class 改成 details 会让 R4 静默变成「0 锚点」（不判红、但门禁形同虚设）。
- **recap 的暗色变量层写在 `RECAP_CSS`**（v4.31 新增；**v5.12 口径更新**）：recap 的手动主题开关（`#rc-theme`）
  仍只由 `RECAP_CSS` 承担 ⇒ **recap 的暗色行为一行未改**。但「暗色模式一律别改共享 `CSS`」这条
  **已被解除**（用户 2026-12-28 拍板走方案①）：共享 `CSS` 里新增了**作用域 `body:not(.recap)`** 的
  长文页暗色 token 层（`@media (prefers-color-scheme: dark)`），由门禁 **V22** 守住
  （作用域逐条隔离 + token 齐套 + 硬编码色全覆盖）。**别把暗色层写成全局选择器** —— 那会抢走 recap 的手动开关。

## v4.33 新增 Gotchas（3 条）

- **图形表达力的差距不在"有没有图"，在"图族 + 版式密度"**（v4.33 新增）：用户拿参考样例一比就嫌"差距很大"，多半不是图太少，而是**每张图承载的信息量太低** —— 一张只有 3 个圆点的"流程图"扛不住一段有层次的讲解。对照口径：参考样本 4 页 / 58 figure / 27 inline SVG / 100% 带 `data-visual-*`，类名密集（`tl-item` `ms-col` `cbar` `pace-bar` `br-card` `para-vs`…）。v4.33 补 8 族**卡片化 + 语义色 + 高密度**版式（配速条 / 并置对比 / 多栏裁定 / 比例柱 / 步骤卡 / 话术拆解 / 情境卡 / 分支卡）。**判据**：每张图能不能一屏读完、能不能替掉一段说明文字。
- **新图族默认只走显式 `--spec`，自动发现要挑"形态明确"的块**（v4.33 新增）：自动发现只能吃**形态歧义小**的源块 —— 有序列表（无箭头 ⇒ 步骤卡）、「标签：说明」无序列表（⇒ 情境卡）。像"配速条""多栏裁定""话术拆解"这类**语义强依赖上下文**的族，自动发现会把普通段落误判成图 ⇒ 一律显式契约。新增族时先想清楚：**自动发现还是契约产出**。
- **`--spec` 图元不靠 `anchor` 字段也能落地**（v4.33 新增）：找不到 `anchor` ⇒ 自动回退到「`source` 逐字子串所在行」；两者都落不到 ⇒ 该图元**跳过并写进报告**（`SKIP_NO_ANCHOR`），**不崩溃**。同一段落里放多个图元互不吞掉（正文默认保留）。写契约时 `source` 必须是源文**逐字子串**，这是唯一的兜底定位依据。

## v5.1 / v5.2 新增 Gotchas（5 条）

- **`data-visual-type` 新契约是「族名｜形态说明」，分族统计必须先拆全角「｜」**（v5.2 新增）：形态变体不另立族；`check_visual_diversity.py` V4 已改为按族名前缀统计，文档/脚本里凡按 `data-visual-type` 分组的地方一律同口径（`split_shape()`）。
- **V13–V16 只对新契约图元生效、V17 只放宽不收紧**（v5.1 新增）：V13–V16 只在 `data-visual-design` 非空时判定；V17（溯源逐段）对所有图元生效，但「整串命中即通过，整串不中才按 `" / "` 拆段逐段逐字」⇒ 老产物不炸红。别把「放宽」误读成「可以分段编造」——每段仍须是原文逐字子串。
- **V18 只在存在编号图元时生效**（v5.2 新增）：文档没有 `data-figure-number` ⇒ `V18 figure refs: SKIPPED (no numbered figures)`；正文「图N」只链接已存在的号，不编造引用。
- **V19 备注去过程化**（v5.5 新增，v5.7 策略升级）：图注 / 结论段不得写「口径：…」「本图无数值换算」「文字均取自原文」「正文披露的约数或确切值」「把原文原句拆成可视化结构」等处理过程话术（单一来源 `scripts/fig_note_policy.py`）；没有可写的就留空（`"caption": ""` ⇒ 隐藏图注）。
- **V20 图元版式防重叠**（v5.7 新增）：SVG 内 `<text>` 文本 bbox 不得越出 viewBox、同图文本两两不得重叠；时间线文字不得含整句标点；`svg_timeline` 按文本宽度自适应画布 + 折行；`validate_spec` 对时间线限 3–6 节点、`time` ≤8 汉字（含数字 ≤12）、禁口语残句、`label` ≤18 汉字（几何估算 `scripts/fig_layout_geom.py`）。
- **正文成句与通顺**（v5.7 新增）：语义阶段（phase-1.7）规约 9 FLUENCY-SUBJECT-INTACT——不得删主语、不得名词化残句、逐段自检；S3 `refine_stage.py` 对疑似残句回填提示重试（`residual_fluency_flags`，最多 3 次，软反馈不判 fallback）。
- **R3 与 V2/V17 同口径**（v5.1 新增）：`check_recap.py` R3 不再是「整串必须逐字」，而是整串优先、否则按 `" / "` 拆段逐段逐字；与图元门禁共用同一判定实现，避免两套口径漂移。
- **交互族逐图定制形态由 shape 驱动且仍零脚本**（v5.2 新增）：`交互` 族的 `data-visual-design` 命中关键词 ⇒ 标签页 / 翻面 / 清单三种纯 CSS 形态；不得为此引入 `<script>` 或内联事件（R5 + R8）。

## v4.32 新增 Gotchas（5 条）

- **剥旧编号别用单条贪婪正则**（v4.32 新增）：`\d+(?:\.\d+)*\s*[.．、:：]\s*` 的 `(?:\.\d+)*` 是**可选**的、而分隔符是**必需的** ⇒ 引擎回溯可选组去满足必需分隔符 ⇒ "2.1 AI 页面操作点击" 被剥成 "2." + "1 AI 页面操作点击"。无空白变体 `^\d+(?:\s*[.．]\s*\d+)*\s*[.．、,，:：·]?\s*` 更狠：把 "3.5G 时代" 剥成 "G 时代"。**正解**：两条互斥规则 —— R1 `^\d+(?:\.\d+)+(?=\s|$)`（多级号后必须是空白/结尾）+ R2 `^\d+\s*[.．、:：](?=\D|$)`（分隔符后必须是非数字），先匹配先剥、互不吞并。已实装为 `scripts/heading_numbering.py`，`restructure_outline.py` / `renumber_headings.py` 一律委托它，**别再各自写正则**。
- **门禁必须盖住"编号形态"，不只是"编号数量"**（v4.32 新增）：此前 `verify_all` 只查 H3 密度/总数，**不查标题里的编号形态** ⇒ 双编号残留（"2.1 1 页面点击自动化的适用范围"）可全量放行。v4.32 新增规则 `HEADING_NUMBER_FORM`，检三类：双编号残留 / 编号层级不符（H3 写成 "2 标题"）/ 编号序列异常（H2 不连续递增、H3·H4 未在父级内从 1 起算）。**注意**：文档若整层不用编号（"## 一章"），该层缺编号**不判红**（否则无编号体例的文档全红）。
- **`html.escape` 不转义换行**（v4.32 新增）：`esc()` 只做 `html.escape` ⇒ 溯源句里的 `\n` 原样进 HTML ⇒ `<figure>` 标签断行 ⇒ `markdown_to_html.collect_raw_block()` 遇标签内空行**放弃透传** ⇒ 整块图元被当普通文本 HTML 转义（`<svg>` 变成可见字符）。修法：转义**之后**再把 `\r\n|\r|\n` 换成 `&#10;`（顺序反了会被二次转义成 `&amp;#10;`）。同类坑：`render_figures` 的任何属性值都必须保证**单行**。
- **SVG 的 z-order 靠"绘制顺序"，不靠 CSS**（v4.32 新增）：流程图的箭头线压住框，是因为 `<rect>` 与 `<path>` 在**同一个循环里**先后绘制 —— 后画的永远在上面。要让线在框**后面**，必须**分两趟**：先画全部连线，再画全部框/节点。`svg_flow()` / `svg_mechanism()` 已改；新增图族时**照抄这个结构**，别把 rect 和 path 混在一个循环里。
- **多级编号的"序号语义"要按文档章序，别按局部编号**（v4.32 新增 · 实战教训）：总结章的"全文要点回顾"列表若直接沿用各场讲座的局部编号（1/3/4/5…），读者看到的是**乱序**。正确口径：**序号 = 该条目对应章节在全文 H2 序里的编号**，标题与对应 H2 **逐字一致**；表格首列同步。凡是"回顾/清单"类聚合结构，序号一律回指章节号，不要新造。

## v5.3 新增（2026-12-26 三胖_全店布局端到端复盘沉淀）

- **术语防线防误替换（P0-1）**：`scripts/post_pass_terms.py` 默认库跳过「≤2 字且无 context」的危险短词规则（`心里→新客`/`心客→新客` 已移出默认库）；新增 `--terms <项目词表.json>`（可重复，显式提供视为人工确认）与 `--no-default-rules`。
- **ASR 模式净化（P0-2）**：raw 转录 `## [HH:MM:SS.cc] 句子` 分段标题（≥80% H2 为时间戳）不再当章节骨架 ⇒ `scripts/purify_v4_4_hierarchical.py` 自动进入 ASR 模式：去掉 `## ` 标记、按字符均分 chunk、LLM 为每块生成 8–18 字实质标题，并用 `is_valid_generated_title` 校验（禁时间戳/口语碎片/疑问句/课堂框架词）。
- **semantic 不自造总结章 + summary 护栏（P0-3）**：`references/phase-1.7-semantic-pass.md` 新增规约 8 · NO-NEW-H2；summary 阶段必须用 `scripts/summary_guard.py --compose`（仅当总结章是文末最后一个 H2 才替换 + 替换后字数守恒 ≥80%，旧章占全文 ≥50% 判红）。不再用无条件 `re.sub` 截断总结章。
- **单条目章自动放行（P1-1）**：`scripts/restructure_outline.py` 的 `validate_plan` 对「只有 1 个条目的章」自动允许单条成组（无需 `--allow-single`）；多条目章拆单条组仍拒绝。
- **V18 图号引用闭环（P1-2）**：`scripts/add_fig_index.py <in_md> <out_md> [--spec spec.json]` 在文末追加 `## N. 图表索引`（`- 图N　标题`），幂等；`render_figures.py --number-figures` 后跑它，再渲染 HTML 即过 `check_visual_diversity.py` V18。

## v5.4 新增（v5.3 遗留三项收口：P1-3 / P1-4 / P2）

- **图元密度下限定稿为 report-only（P1-3）**：`scripts/render_figures.py` 新增 `density_verdict(density, out_figs, cap, cap_explicit)`
  （`status` = `disabled` / `met` / `gap_report_only` / `cap_conflict_report_only`，恒带 `report_only=True`）；报告「## 密度下限」段与
  stdout 的 `[INFO] density:` 行写明 report-only 口径；显式 `--max-figures N < 密度下限` 时**以上限为准**并写「上限冲突」。
  密度缺口不进入门禁判定、不改变退出码（`check_visual_diversity.py` V7 是数值一致，与密度无关 —— `references/figure-grammar.md` §15.3 已更正）。
- **recap 引文质量守卫 + R13（P1-4）**：新增 `scripts/recap_quote_guard.py`（错词库 `references/asr_corrections.yaml` +
  `scripts/safe_replacements_2.json`；长度 8–90 字；悬空标点/连接词结尾的破碎句；口癖碎片；引号括号配对；`--terms` 追加项目词表；
  `--pick-from` 生成侧选句、`--recap` 校验侧单检）；`scripts/check_recap.py` 新增 **R13**（与 R12 同开关 `--input-md`，未传 ⇒ SKIPPED；
  `--quote-terms` 追加词表）。规约已写入 `references/recap-spec.md` §3/§4/§5/§8 与 `references/qa-gates.md`。
- **ASR 热词 / 初始提示词注入（P2）**：`scripts/asr_faster_whisper.py` 新增 `--hotwords` / `--hotwords-file`（逗号/顿号/分号/换行/竖线分隔，
  `#` 注释，去重保序，拼接上限 200 字 `build_hotwords_text`）与 `--initial-prompt` / `--initial-prompt-file`，有值才传
  faster-whisper `hotwords` / `initial_prompt`（缺省不传 ⇒ 旧行为不变）；`faster_whisper` 改为 `transcribe_segment` 内懒加载
  （`HF_HUB_OFFLINE` 之后），无该依赖的环境也能 import 测试。示例已更新 `references/av-end-to-end-checklist.md` §1.2。

## v5.8 新增（2026-12-27 词法保真闭环：自造词 / 同音误听）

- **证据分级与标题替换（`scripts/asr_context_audit.py`）**：同音判定改用 `pypinyin` 模糊音；硬证据满足 **≥2 源一致**（已知规则 / 术语表 / AI 笔记逐字 / 同音近邻+语境自洽 / 同音词正文对齐）才自动替换，**标题行允许替换**（不碰 `#` 数量/编号，锚点由 build 侧复验）；high+1 源或 0 源 → 「待确认」，数值/词边界/代码块拦下 → 「必须修」，低/中置信 → 「待回听」，`keep: true` + `reason` 豁免。
- **词元台账（`scripts/lexicon_lock.py`）**：从 raw + AI 笔记 + 术语表 + 内置词表生成 `tmp/lexicon_lock.json`（`protected_terms` 带来源、`wrong_terms`、`paraphrase_ok`）。
- **自造词审计（`scripts/lexical_fidelity_audit.py`）**：确定性挖掘 `novel_lowfreq + not_in_source + pinyin_near_source + llm_introduced`（只依赖 `pypinyin`，不引入 jieba/opencc）；LLM 可选；≥2 源 high 自动替换（正文+标题），1 源 high / 无源 high → 「必须修」，其余 → 「待确认」或「候选」；输出 `tmp/lexical_report.md` 与 `tmp/lexical_candidates.json`。
- **门禁升级（`scripts/check_quality_gates.py` + `scripts/verify_all.py`）**：G20a（原 G20，含标题行、keep 规则豁免）、**G20b**（`asr_todo_listen.md` / `lexical_report.md` 中「必须修」「待确认」词命中 = 0）、**G23**（`lexical_report.md` 中 `high` 且未处置候选 = 0，豁免计数可见）。
- **下游拦截（`scripts/recap_quote_guard.py`）**：`--terms` 支持直接传 `lexicon_lock.json`（读取 `wrong_terms`），recap / figspec 引文在生成侧即被拦。
- **文档沉淀**：`references/refine-stage.md` §4 新增「词法冻结」硬约束与命令；`references/qa-gates.md` 更新为 G20a/G20b/G21/G22/G23 五项判据与豁免机制；词表 `references/asr_corrections.yaml` 追加 `品位收割→品类收割`、`帕品类收购→品类收购`。
