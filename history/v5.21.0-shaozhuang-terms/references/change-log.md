# long-doc-processor 重大变更记录（v4.3 – v5.21）

> 从 SKILL.md 迁出（v5.19.0 skill-forge 瘦身）；内容逐字保留，供追溯设计沿革，运行任务时不需要读取。

> **v5.21 变更**（2026-12-30「少壮飞书对照飞书课堂记录纠错入表」沉淀）：
> 1. **内置 ASR 错词表新增 20 条**（`references/asr_corrections.yaml`，v5.21 段）：
>    电商运营口径（降价换搜索 / 推广换搜索 / 万相贯通 / 设定必报SKU / 商品速爆 / 新访资产 /
>    只依赖新访 / 生意参谋 / 自拍杆 / 轮播图 / 报款复盘 / 一品多链）+ AI 模型口径
>    （Send Dream→Seedream / 基本耐模型→Gemini 模型 / 跨类）；
>    短词（龙鞍 / 基本耐 / 夸类）带 `context` 语境保护。
> 2. **来源**：少壮项目对照飞书课堂记录《2026-12-29_少壮：利润破局》纠错清单 §一；
>    句式级改写（DPC → 中性表述）与未核实专名不进词表。
> 3. **版本号** 5.20.0 → 5.21.0；5 个部署点与 `history/v5.21.0-shaozhuang-terms/` 备份快照同步。
>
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
