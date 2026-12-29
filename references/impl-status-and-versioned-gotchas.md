# 实现状态、运行时差异与版本化 Gotchas（v4.17 – v5.18）

> 从 SKILL.md 迁出（v5.19.0 skill-forge 瘦身）；逐字保留，按需读取。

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

## v5.16 新增（2026-12-29 降错优化 P0 五项：`docs/plan-2026-12-29-error-reduction.md`）

- **P0-1 四连快速门禁**：新增 `scripts/quick_gate.py`，一条命令汇总 G20–G24（`check_quality_gates.py`）、>120 字散文段（`check_long_paragraphs.py`）、`verify_all.py`（可带 `--raw-md/--html`）、spec V8 标签依据（+ 可选 `check_visual_diversity.py`）；任一非 0 即整体非 0；md 比 recap 新时给 mtime 提示（P2-1 预埋）。
- **P0-2 补丁原子化 + 强制 dry-run**：新增 `scripts/apply_patch.py`（JSON 补丁 `[{"old","new","count"}]`）：全量 dry-run 命中数断言 → 不符整批拒写 → 备份 `.bak.<时间戳>` → LF 写回 → 立刻 quick_gate → 红了自动回滚。
- **P0-3 改句影响面三问**：见「改句三问」节（recap 引用 / 图元依据 / 禁词）；`references/qa-gates.md` 同步沉淀。
- **P0-4 禁词单一数据源**：新增 `references/forbidden-lexicon.yaml`（`role_persona` / `course_lexicon` / `v19` 三组）+ 无依赖加载器 `scripts/forbidden_lexicon.py`；`verify_all.py`、`fig_note_policy.py`、`quick_gate.py`、`apply_patch.py` 全部从它读取，不再各抄一份字面表。
- **P0-5 H3 满额落位配额指南**：`references/qa-gates.md` 新增「H3 预算已满（20）时新内容怎么落」节（含本轮第 18 章 10→8 段 / 1238→≤1200 字正反样例）。

## v5.17 新增（2026-12-29 降错优化 P1 六项：`docs/plan-2026-12-29-error-reduction.md` §5）

- **P1-1 稀缺词审计**：新增 `scripts/hapax_audit.py`（全文仅 1 次 + ≥2 字中文串 + 不在术语表/内置词表；打分：+3 拼音近邻高频词 / +2 罕见字 / +2 邻接数字单位 / +2 邻接英文缩写 / +1 词长 3–5；输出 top-N `hapax_candidates.md`，**只列不改**）。
- **P1-2 单源候选模式**：`scripts/asr_context_audit.py --candidates --src <md> [--lexicon-lock ...]`：只读输出单源 suspected 表（词 / 所在行 / 近邻候选 / 置信度 / 是否被 lexicon 覆盖），不调 LLM、不写 dst、不改正文；原「≥2 源一致才自动替换」逻辑不变。
- **P1-3 同义词漂移**：新增 `scripts/synonym_drift_check.py`（读 `lexicon_lock.json` 的 `protected_terms` / `paraphrase_ok` + `asr_corrections.yaml` 的 `wrong_terms`；旧词残留 + 受保护词被近似改写两类报警；只报不改）。**实测**：AI工作台终版抓到 1 处真实残留「流程SQL」→「流程 Skill」。
- **P1-4 格式自洽**：新增 `scripts/format_sanity_check.py`（IPv4 形状/198.168 误写、模型版本白名单/GPT-6.3/GBT/多宝 DPC、量级异常 ≥100 亿元、英文缩写首现无中文展开、数量词与列举条数不符；只报不改）。
- **P1-5 驱动接线补齐（文档留痕）**：`asr_quality_check.py` / `glossary_expand.py` / `extract_terms.py` / `build_per_lecture_asr_corrections.py` 在项目驱动 `_driver_ai.py` 实测引用 0 次 ⇒ 明确为**可选步骤**，见下表「可选 ASR 脚本与触发时机」。
- **P1-6 错词回填**：`references/asr_corrections.yaml` 追加「v5.16 降错优化 P1-6（AI工作台）」30 条，覆盖纠错清单 §一 25 项（私有岗位认证/岗位认证/女佣护马甲/烟阻/GPT-6.3/GBT/多宝 DPC/198.168/370 亿元/容光分析方法/小 M 等；歧义词带 `context`）。

## v5.18 新增（2026-12-29 降错优化 P2 三项：`docs/plan-2026-12-29-error-reduction.md` §6）

- **P2-1 recap 同步硬门禁**：`scripts/quick_gate.py` 的 recap 判定由 `[WARN]` 提示升级为 `recap_sync` 硬门禁（recap 比正文旧 ⇒ 记 FAIL、整体非 0；`--recap` 显式指定或同目录唯一 `*_recap.html` 自动发现）；`scripts/check_recap.py` 新增 `--main-md <md>`（R16：正文 mtime 晚于 recap.html ⇒ 判红）。改过正文必须重生成 recap 再交付。
- **P2-2 标准补丁入口**：新增 `scripts/apply_patch_and_gate.py`：委托 `apply_patch.py`（不复制逻辑），补丁来源扩为 JSON 文件 / `-`（stdin）/ `--patch-json` 内联；`--recap` 等参数原样转发 quick_gate；一键完成 备份 → dry-run 断言 → 写盘 → 四连门禁 → 失败回滚。
- **P2-3 外部对照抓取手册**：新增 `references/external-ref-capture.md`：飞书 wiki/文档抓取的三条失败路径（lark-cli 未配置 / `query kind=text` 只回视口 / 一次性 `innerText` 虚拟化丢块）与成功路径（内置浏览器滚屏累积 `[data-block-id]` → 会话快照只读复制到项目 tmp → 脚本解析），以及抓取后的固定动作（纠错清单 → `apply_patch_and_gate.py` → 回填 `asr_corrections.yaml` → 重生成 recap）。

## 可选 ASR 脚本与触发时机（v5.17 · P1-5）

以下 4 个脚本**不在主驱动链 step 02 里自动跑**（`_driver_ai.py` 实测 0 次引用），按需选用：

| 脚本 | 做什么 | 何时必须用 |
|---|---|---|
| `scripts/asr_quality_check.py <cleaned.md>` | 3-pass ASR 质量流水线（Pass1 字典替换 / Pass2 孤字·双字候选 review / Pass3 报告 `reports/asr_quality_report.md`） | 成品 `cleaned.md` 交付前做一次 ASR 体检；转写来源没有跑过其它 ASR 纠错手段时必跑 |
| `scripts/glossary_expand.py --out asr_error_dict.json` | 从 `references/电商术语表.md` 的 G 节生成 `asr_error_dict.json`（wrong→right JSON 词典） | 需要离线 JSON 词典（`_post_terms_fix.py` / `strip_asr_terms.py` / `asr_quality_check.py --dict`）时 |
| `scripts/extract_terms.py` | 从 `电商术语表.md` 抽取 ASR 易错映射 JSON | 术语表更新后重新生成词映射时 |
| `scripts/build_per_lecture_asr_corrections.py <cleaned.md> --output-dir reports/` | 扫孤字（1–2 字）+ Jaccard 高相似候选，生成人工 review 报告 | 单讲义首轮 ASR 纠错前，需要人工一次性过目候选时 |
