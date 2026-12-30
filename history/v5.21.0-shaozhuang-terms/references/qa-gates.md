# 统一验收与退出条件

所有阶段的验收规则与退出条件以本文件为唯一权威来源；其他 reference 仅引用不复制。

## 通用退出条件

```text
执行 → 验收 → 通过则继续
             ↓
          失败则最多修正 2 次
             ↓
      连续 3 次同类失败 → 暂停并请求人工介入
```

## Phase 0 · 目录与命名决策（Step 0.5 / 0.6）· 3 项

1. `OUT` 已由用户在三个选项中选定，绝对路径写入 handoff；
2. `AV_DIR/tmp/` 已创建，所有中间文件与脚本都落在这里；
3. `OUTPUT_STEM` 已确认，交付物文件名与之一致。

## Phase 0 内容抽查 · 4 项

1. 表格已转为 Markdown 表格格式；
2. 段落结构保留，标题层级正确；
3. 字符数与原始差异 < 5%；
4. 图片位置已标注。

## Phase 1 Step 2 · 14 项

1. 4 类噪声已删除（纪律语/引导语/寒暄/口语填充）；
2. 人称转换正确（第一人称→讲师，你们→学员）；
3. 广告与水话段已删除；
4. 5 类资产完整保留（概念/案例/数据/逻辑/表格）；
5. 使用 4 级标题；
6. 每个 H3 至少 2 段正文；
7. 保留率 ≥ 55%（不达则必须解释）；
8. 末尾 `<!-- CURRENT_BATCH_END -->` 已就位；
9. **8 类实质内容覆盖**（理论/概念/实操/推导逻辑/案例/数据/分析/观点，详见 `references/content-rules.md` §1）；
10. **引导语已去除**（无"讲师说 / 讲师认为 / 讲师提到 / 讲师分享 / 讲师强调"等，详见 `content-rules.md` §3）；
11. **培训机构 / 讲师 / 课程介绍已去除**（课程计划/课堂纪律/上课安排已删除，详见 `content-rules.md` §2.1–§2.2）；
12. **直播广告 7 类已扫描删除**（含直播间互动 100% 删除，详见 `content-rules.md` §2.3–§2.4）；
13. **口语填充词词典已清理**（同口头禅 ≥ 3 次重复整段删除，详见 `content-rules.md` §4）；
14. **课程广告 / 讲师自介按渐进式规则处理**（首次可保留建立权威，后续重复删除，详见 `content-rules.md` §6）。

## Phase 1 Step 4 · 6 项

1. H1 编号连续；
2. 每个 H1 下 H2 编号连续；
3. 每个 H2 下 H3 编号连续；
4. 无编号标题数 = 0；
5. 无旧编号残留；
6. 无 `h2_chapter_mismatches`。

## Phase 2 Step 7 · 4 项

1. 章节映射正确；
2. 无遗漏；
3. 无重复；
4. 顺序正确。

## Phase 2 Step 10 · 16 项（合并后结构自检）

1. H1/H2/H3/H4 数量符合预期；
2. H2 编号连续（1-N，无跳跃）；
3. 每个 H2 下 H3 编号连续；
4. 每个 H3 下 H4 编号连续；
5. 空行数 ≤ 文档数 + 10；
6. 无编号 H2 = 0；
7. 无编号 H3 = 0；
8. H4 可接受无编号（视场景定）；
9. 总字符数偏差 ≤ 5%；
10. 文档开头有且仅有一个 H1；
11. 旧编号已清除；
12. 无 `## 统计` 区块残留；
13. H2 编号唯一；
14. H3 编号唯一；
15. H4 编号唯一；
16. 无 `h2_chapter_mismatches`。

## Phase 2.5 结构重排（v4.24 新增）· 6 项

1. **H3 总量达标**：全文 H3 ≤ `max(20, 字符数/3000)`（19.4 万字符 ⇒ ≤ 66）；
2. **单章 H3 达标**：任一 H2 下 H3 ≤ 18；
3. **H4 已启用**：文档存在 H4，且每个 H3 下 H4 ≤ 10（v5.6 与 `verify_all.H4_PER_H3_MAX` 同步）；
4. **守恒**：分组计划 idx 并集 = 原 H3 全集，无重复、无遗漏、章节归属正确、序号递增；
5. **无场次标签**：任何标题不含 `第一天上午 / 第一天下午 / 第二天上午 / 第二天下午` 等 ASR 场次前缀；
6. **每组有导语**：新 H3 下第一个元素是 1–2 句 `intro` 正文段，而不是直接进 H4。

> 工具：`scripts/restructure_outline.py --audit` 诊断、`--plan-out` 导出清单、
> `--apply-plan` 校验并应用（`--check-only` 只校验不写盘）。
> 完整流程、四步操作与陷阱表见 `references/phase-2.5-restructure.md`。

## Phase 2.6 长文体例（v4.25 新增）· 3 项

1. **零课堂框架词**：成品全文（含 H1 / 标题 / 正文）无 `课程 / 讲师 / 讲课 / 课堂 / 授课 / 同学们 / 学员 / 分享者 / 本次课 / 本节课 / 本次分享 / 开场白 / 教学策略`
   —— `scripts/verify_all.py` 的 `NO_COURSE_LEXICON` 必须 PASS；
2. **标题即论点**：H2/H3 不用 `开场 / 答疑 / 课程缘起 / 教学策略` 等讲座结构词，软提示词（`答疑 / 开场 / 本次`）逐条人工确认；
3. **改写不丢信息**：改写后守恒体检通过（数值 / 术语 / 案例 100% 守恒），没有整节被删。

> 落地方式：定点改写（禁止 `sed` 批量替换）；豁免：`LDP_ALLOW_COURSE_LEXICON=1`。

## Phase 2.7 LLM 精炼（v4.26 新增）· 6 项

1. **数值零丢失**：精炼前后数值 token 集合逐项比对，缺失 = 0；
2. **术语零丢失**：关键术语表命中项全部仍在；
3. **H4 与表格零改动**：H4 标题集合与顺序逐字一致；表格逐字一致（占位符全部回贴）；
4. **禁用词零命中**：课堂框架词 + 口语填充词在成品中 0 命中；
5. **长段落清零**：散文段 > 120 字 = 0（**列表按项计、表格行不计入** —— 口径见 `references/refine-stage.md` §1）；
6. **失败即回退**：任一块校验不过 → 重试一次 → 仍不过保留原文；报告里 fallback / error 数必须为 0。

> 工具：`scripts/refine_stage.py --mode chunk|long`；报告落 `refine_report.md` / `refine2_report.md`。
> 完整提示词、六重守恒口径与 6 条踩坑见 `references/refine-stage.md`。

## Phase 2.7 LLM 精炼 · 人工通读（v4.27 新增）· 4 项

> **机器守恒 ≠ 人读得通。** 上面的 6 项只保证「东西没丢」，不保证「每句话读起来更好」。压缩过度会出现「守恒但读着别扭」的句子。这一关**必须人判**，机器无法替代。

7. **指代悬空** = 0 —— 「这个 / 它 / 该指标」没有明确对象（上一句无可指代之物）；
8. **成分残缺** = 0 —— 「包括 / 比如 / 如下」后面没有内容；句子在逗号/顿号处被截断（半句）；
9. **并列项残缺** = 0 —— 并列项缺一、或某项只剩半句；「因为…」与「所以…」对不上；
10. **可读性判定分层** —— 真缺陷（普通读者会卡住/误解）与「可选润色」（措辞偏好）**分开列**，只对真缺陷判红。

> 报告落 `tmp/semantic_review_<日期>.md`；清单与口径见 `references/refine-stage.md` §「人工通读工序」。
> 机器可做**筛选**（正则筛指代悬空 / 成分残缺 / 半句），但「语义是否通顺」必须人判。

## Phase 2.7 · 质量门禁 G20a/G20b/G21/G22/G23/G24（v5.6 新增 · v5.8 词法保真扩展 · v5.9 单位保真）· 6 项

> 机器查不出的「表达质量」交给上面 4 项人工通读；机器**查得出**的六类回归落成硬门禁，
> 由 `scripts/check_quality_gates.py` 实现并挂入 `scripts/verify_all.py`
> （规则名 `G20_ASR_SUSPECT` / `G20B_PENDING_TERMS` / `G21_SECTION_PARAGRAPHS` / `G22_ORAL_RESIDUE` / `G23_LEXICAL_HIGH_CONF` / `G24_UNIT_FIDELITY`）。

- **G20a 疑似误听词 = 0**：全文（**含标题行**）扫描内置 `references/asr_corrections.yaml` + 项目级 `tmp/asr_corrections.yaml` 错词表的 `from` 命中 = 0（带 `context` 的规则按前后 ±50 字符窗口判定；标 `keep: true` 的规则视为项目豁免、可带 `reason` 留档，不进错词表）；`tmp/asr_todo_listen.md` 中标记为「必须修」的条目在正文命中 = 0；代码围栏（``` / ~~~）内豁免；命中即红。
- **G20b 未裁决词 = 0（v5.8 新增）**：`tmp/asr_todo_listen.md` 中状态为「必须修」「待确认」的词 + `tmp/lexical_report.md` 中处置为「必须修」「待确认」的候选词，在正文或标题命中 = 0；防止高置信误听 / 自造词以「待回听 / 待确认」名义静默交付。
- **G21 单节段落数受控**：任一叶子节（H4，或无 H4 的 H3）下连续散文段 > 8 段，或该节正文（去空白）> 1,200 字，判红；列表 / 表格 / 引用 / 代码块**不计入**散文段（阈值常量 `G21_MAX_PROSE_PARAS=8`、`G21_MAX_SECTION_CHARS=1200`）。
- **G22 口语残留 = 0**：`refine_stage.ORAL` + 扩展口语词（能理解吗 / 我们来看 / 刚才说过 / 对不对 / 是吧 / 你会发现 / 我举个例子 / 说白了 / 讲白了 / 你们知道 / 是不是这样 / 怎么办呢）正文命中 = 0；行首时间戳（`^\s*\*{0,2}\[?\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d{1,3})?\]?\*{0,2}\s`）= 0；代码围栏内豁免；命中即红。
- **G23 词法保真 = 0 高置信未处置（v5.8 新增）**：`tmp/lexical_report.md` 中证据等级为 `high` 且处置不属于「已改 / 已豁免 / 正常」的候选 = 0；keep 豁免条数在 PASS 消息中显示（`PASS（豁免 N）`），保证豁免可见。
- **G24 单位保真 = 0 高置信未处置（v5.9 新增）**：`tmp/unit_report.md` 中等级为 `high` 且处置不属于「已改 / 已豁免 / 已确认 / 正常」的单位冲突 = 0（已豁免在 PASS 消息显示 `PASS（豁免 N）`）。判据只比较同量级「元↔人」对（`万元↔万人`、`亿元↔亿人`）：源（raw 转写/AI 笔记）对同一数值有对侧单位而成品写成另一侧 ⇒ `unit_conflict` high；成品处于支出/利润/金额等金额语境 ⇒ 降为 `unit_context_money` 待确认不判红；源仅见裸「X 万/亿」成品擅自补单位 ⇒ `unit_unattested` 待确认；成品内同数值混用对侧单位 ⇒ `internal_conflict` 待确认。项目确认保留可 `--keep 66.8万元` 标已豁免。

> **词法保真工具链（v5.8）**：`scripts/lexicon_lock.py` 生成 `tmp/lexicon_lock.json`（`protected_terms` / `wrong_terms` / `paraphrase_ok`）；
> `scripts/lexical_fidelity_audit.py` 按 raw + AI 笔记 + 术语表做低频词 / 词表外 / 同音近邻 / 后段新增审计，输出 `tmp/lexical_report.md` 与 `tmp/lexical_candidates.json`；
> `scripts/recap_quote_guard.py --terms tmp/lexicon_lock.json` 让 recap / figspec 引文在生成侧就被错词库拦截。
> 项目确认保留的词写进项目级 `asr_corrections.yaml`（`keep: true` + `reason`）。
>
> **单位保真工具链（v5.9）**：`scripts/unit_fidelity_audit.py --cleaned <md> --raw <raw.md> --note <ai_note/frame_text.txt> --report tmp/unit_report.md --json tmp/unit_candidates.json`
> 抽取成品中「数值 + 单位（亿元/万元/万人/亿人/元/人）」，与 raw + AI 笔记对照，输出 `unit_report.md`；
> 典型拦截：原文 57 次「66.8 万人」、0 次「66.8 万元」，成品却写成「66.8 万元的人群资产」⇒ G24 红。该脚本需在 `check_quality_gates` / `verify_all` 之前跑。
>
> **顺序约束**：G20a 的 S1 语境审查（`scripts/asr_context_audit.py`）与 G21 的分组小标题（`scripts/group_headings.py`）
> 必须在 `refine_stage --mode chunk` **之前**完成 —— chunk 模式把 H4 当受保护片段且禁止新增标题。
> 单跑：`python scripts/check_quality_gates.py <md> [--todo tmp/asr_todo_listen.md] [--lexical-report tmp/lexical_report.md] [--unit-report tmp/unit_report.md] [--json out.json]`。
> 完整口径见 `references/refine-stage.md` §4 词法冻结与头部顺序硬约束、`references/规约清单.md` 第 80–82 条。

### 改句影响面三问（v5.16 · P0-3）

任何正文 `old→new` 写盘前必须过三问（配合 `scripts/apply_patch.py` + `scripts/quick_gate.py`）：

1. **recap 引用** —— 该句是否被 recap 引用？跑 `python scripts/recap_quote_guard.py --terms tmp/lexicon_lock.json`；改了被 recap 逐字引用的句子 ⇒ 重生成 recap 并复核 R12/R13。
2. **图元依据** —— 该句是否被 figure spec 的 label / 节点 / 步骤标签引用？V8 会判红（`quick_gate.py --spec` 直接查 spec 标签；`check_visual_diversity.py --source` 查渲染产物）；改原文前先决定「同步改 spec label」还是「保留原句」。
3. **禁词** —— 新句子是否带进 `讲师 / 学员 / 课堂 / 课程 / 授课…` 或 V19 过程话术（`口径 / 正文 / 原文 / 本图…`）？唯一词表 `references/forbidden-lexicon.yaml`（`role_persona` / `course_lexicon` / `v19` 三组）；`apply_patch.py` 在 dry-run 阶段就拒绝命中项，`quick_gate.py --patch` 同样预扫。

> 本轮（2026-12-28 AI工作台）四起事故逐条对位：课堂推演 → 第 3 问（NO_COURSE_LEXICON）；L1437 讲师 → 第 3 问（NO_ROLE_PERSONA_EXTENDED）；L1450 学员 → 第 3 问；figure#4 标签「私有岗位认证负责承担专业工作」→ 第 2 问（V8 图元依据）。
> 四连快速门禁：`python scripts/quick_gate.py --md <md> --spec <spec.json> --html <final.html> --raw-md <raw.md>`（G20–G24 / >120 字散文段 / verify_all / V8 标签依据 / 可选 check_visual_diversity / v5.18 起 recap_sync 硬门禁：recap 比正文旧 ⇒ FAIL；任一非 0 即整体非 0）。

### H3 预算已满（20）时新内容怎么落（v5.16 · P0-5）

`verify_all.py` 的 `H3_TOTAL_MAX = 20` 已满时，**不许新增 H3**。新内容只有两条路：

1. **挂到既有 `####` 叶子节**：找主题最贴近的现有 H4，在它下面续写（不新建标题）；
2. **无 H3 的 H2 下新增 `####`**：只有该 H2 下完全没有 H3 时才允许（例：本轮第 18 章「工具验证与工作台开发路径」无 H3，整章即一个叶子节，细节只能加 `-` 列表项或分点，不能加 H3）。

落笔前先算**叶子节配额**（G21 当前常量见 `scripts/check_quality_gates.py`：`G21_MAX_PROSE_PARAS = 8`、`G21_MAX_SECTION_CHARS = 1200`）：

- 散文段 ≤ 8 段（按空行分块；块首非 `- ` / `1. ` / `|` / `>` / `#` / `<figure` 即算散文段）；列表 / 表格 / 引用 / 代码块**不占**散文段；
- 该叶子节正文去空白字符 ≤ 1,200 字（**含**列表项 / 表格 / 标题行，不是只算散文段）。

> **反例（本轮首版 `AI工作台_refined2.patch1.md` 实测）**：H2 第 18 章被塞成
> `散文段 10>8、正文 1238>1200 字` ⇒ G21 判红
> （`H2 '18. 工具验证与工作台开发路径': 散文段 10>8、正文 1238>1200 字`）。
>
> **正例（同轮压回后 `AI工作台_refined2.md` 实测，G21 PASS）**：
> - 10 段 → **8 段**：把「第 7 步通过后…」与「工作台把已验证的方法…五个阶段：」两段合并成 1 段（合并短段）；把「以下能力已沉淀到具体岗位：」并入列表（列表行不算散文段；散述改 `-` 列表项）；
> - 1238 字 → **≤1200 字**：删重复句（「失败两张且损耗可接受属正常」等旁枝）、压缩修饰（「这些方法收录在工作区文档中，含一万多字、八千多字、六千多字材料」→「含多份万字级材料」）、删「任务执行方式 / 每次执行临时生成合同」这类重复限定；
> - 细节**不加 H3**、不拆新节：同一 H2 内用 `-` 列表承接（该章无 H3，整章即一个叶子节）。
>
> **压缩手法三招**：① 合并短段（两段各 ≤2 句且同主题 ⇒ 并成 1 段）；② 列表替代散述（≥3 项并列或步骤 ⇒ `-` / `1.` 列表，不占散文段）；③ 删重复句 / 修饰性旁枝（同一意思出现两次只留信息量大的一句）。改完立刻 `python scripts/quick_gate.py --md <md>` 或 `python scripts/check_quality_gates.py <md>` 复验。

## Phase 3 · 10 项（HTML 输出）

17. HTML 文件可解析（无语法错误）；
17b. **无 YAML frontmatter 残留**（`markdown_to_html.py` 已自动剥离输入 markdown 头部的 `---` 元数据块；`verify_html.py` 17b 项确认无 `<p>---</p>` 或 `<p>title:/source:/date:/author:` 等伪段落）；
18. `<title>` 与首个 H1 一致；
19. 所有 `<img>` 引用的文件存在；
20. 所有 `<img>` 含 `alt` 属性；
21. `img/` 子目录与 HTML 在同一父目录；
22. 顶层 H1 有且仅有一个；
23. **有序列表编号连续**：HTML 中不出现相邻 `<ol>` 块（否则浏览器里每项都从 1 重新编号）—— `scripts/verify_html.py` 第 23 项判红。
24. **目录锚点跳转样式**：`<style>` 里必须同时含 `scroll-behavior: smooth` 与 `scroll-margin-top`（缺 `scroll-margin-top` ⇒ 标题被吸顶栏遮住；缺 `scroll-behavior` ⇒ 锚点瞬移）—— `scripts/verify_html.py` 第 24 项判红。
24b. **inline SVG / 原始 HTML 未被转义**（v4.28 新增）：Markdown 里的 `<svg>` 块必须原样渲染成 SVG，不能变成可见的 `&lt;svg…` 文本 —— `scripts/verify_html.py` 第 25 项判红（代码块内的源码不受此限）。

## Phase 3 · 目录锚点交互式验收（v4.27 新增）· 4 项

> 规约 `ANCHOR-INTERACTIVE-CHECK`：静态断链检查**不能替代**真实点击验收。

25. **静态断链 = 0** —— `scripts/check_html_anchors.py --html <html>`（有断链 ⇒ 退出码 1）；
26. **真实点击后 hash 正确** —— Edge + CDP 实点每个目录锚点，`location.hash` 与锚点 id 逐条一致；
27. **真实点击后滚到位** —— 页面确实滚动，且目标标题进入视口（不是「点完没反应」）；
28. **无横向溢出** —— `documentElement.scrollWidth ≤ innerWidth`。

> 工具：`scripts/edge_interactive_check.mjs <html> [--out <report.json>]`（用 Edge；Node ≥22 自带全局 WebSocket，无需 npm 依赖）。
> 断言要**等滚动稳定/目标到位**，不要固定 sleep。

## Phase 3 · 图元质量（v4.28 P1 新增 · v4.33 P1 补 V7–V11 · v4.34 补 V12 · v5.1 P9 补 V13–V17 · v5.2 K 补 V18 · v5.5 补 V19 · v5.7 补 V20 · v5.11 补 V21 · v5.12 补 V22）· 22 项

> 规约 `VISUAL-*`（`references/规约清单.md` 54–56、62–69、73–78、85）。工具：`scripts/check_visual_diversity.py`。
> V1–V22 任一项不过 ⇒ 该**图元门禁**退出码 1。生成侧：`scripts/render_figures.py`（契约见 `references/figure-grammar.md`）。

- **V1 · 元数据完整性** —— 每个 `<figure>` 带齐 5 个 `data-visual-*` 属性（且非空），覆盖率 100%；
- **V2 · 溯源有效性** —— `data-visual-source` 必须是源文（cleaned.md）的**逐字子串**，覆盖率 100%
  （v5.1 P9：**整串优先**；整串不中才按 `" / "` 拆段，每段各自须是原文逐字子串 ⇒ 与 V17 / R3 同口径）；
- **V3 · 图注覆盖率** —— 每个 `<figure>` 有 `<figcaption>`，覆盖率 100%；
- **V4 · 类型多样性** —— 单一**图元族**占比 ≤ 60%（v5.2 起**按族名统计**：`data-visual-type` 新契约为「族名｜形态说明」，取全角「｜」前族名前缀分组，形态变体不另立族）；
- **V5 · id 唯一性** —— `data-visual-id` 无重复；
- **V6 · 零位图** —— recap 路线下图元内不得出现 `<img>`，全文不得出现 Markdown 图片；
- **V7 · 数值一致**（v4.33 P1 新增）—— 图元 `data` / 标题 / 关系句里的**数字**必须在原文**逐字出现**（token 级比对，不做裸子串）；
  **图注口径句与结论段 `fig-insight` 是分析性散文，不参与逐字比对**（v5.1 P9：只管图元**本体**）；
- **V8 · 关系有据**（v4.33 P1 新增）—— 图元的节点 / 边 / 步骤标签必须在原文命中（归一化后比对；并列标签按 `·、,；/` 逐项拆开比对）；
- **V9 · 引用归属**（v4.33 P1 新增）—— 图元里的归属（「— 某人」「某某认为/说/表示」）必须在原文命中；
- **V10 · 标题图注与 data 一致**（v4.33 P1 新增）—— 标题 / 图注里的**总数型**数量词（「共 3 项」）必须等于图元实际条目数（序数「第 3 步」不判）；
- **V11 · 单位口径一致**（v4.33 P1 新增）—— 图元里的计量单位（% / 元 / 万 / 亿 / 天 / 年 / 次 / 倍 …）必须在原文出现**同种单位**（原文用「万」而图元写「亿」⇒ 命中）；
- **V12 · 图注口径**（v4.34 新增）—— **量化族**（实比柱 / 阶梯递进 / 账本铭牌）的图注必须写明口径（单位 / 时间范围 / 概数）；缺图注或无口径标记 ⇒ 命中。**只对量化族生效**：对照 / 叙事块没有单位语义，做成全族规则误伤面大。
- **V13 · 形态说明一致**（v5.1 P9 新增）—— **只对新契约图元**（`data-visual-design` 非空）生效：
  `data-visual-type` 含「｜」时 `data-visual-design` 必须等于「｜」之后的尾串（去空白后比较）；
  `data-visual-type` **不含**「｜」⇒ 判红（形态说明与 type 写法不一致）；
- **V14 · 关系句质量**（v5.1 P9 新增）—— **只对新契约图元**生效：`data-visual-relation` 为空 / 长度 < 8 字 /
  是图内可见标签的**拼接或复述**（按 `" / "`、`"→"`、`"，"`、`";"` 拆段后**每段都是标签**）⇒ 判红；
  真关系句（写关系或结论，如「价格从十几万一路降到约 3 万」）⇒ 放行；
- **V15 · 深提炼双段**（v5.1 P9 新增）—— **只对新契约图元**生效：
  ① **量化族**的 `<figcaption>` 必须带口径词（单位 / 时间 / 约 / 概数 / 口径 / 受访者 / 预计 / 区间 …）；
  ② 图元内必须存在 `<div class="fig-insight">` 且其文本非空 ⇒ 否则判红；
- **V16 · token 层完整**（v5.1 P9 新增）—— **只对新契约图元**生效：`<figure>` 块内的 `style="…"` 属性与
  内联 `<svg>` 的 `fill=` / `stroke=` 属性值里不得出现 `#rgb` / `#rrggbb` 硬编码色值（须写 `var(--ldp-*)`）；
  **扫描范围只在 figure 块内** —— 页面级 CSS 不在本规则范围；
- **V17 · 溯源逐段**（v5.1 P9 新增）—— **对所有图元生效**：`data-visual-source` 先**整串**与原文比对；
  整串不在原文时按 `" / "` 拆段，**每段各自**须是原文逐字子串；任一段不在 ⇒ 判红。
  ⚠️ 原文本身含 `" / "` 时不得误拆 ⇒ **先整串、再拆段**，两步都失败才红。
- **V18 · 图号交叉引用**（v5.2 K 新增 · 文档级）—— **仅当文档内存在编号图元**（带 `data-figure-number`）时生效：
  ① 不得混编（有编号图元时全文档图元都必须编号）；
  ② 每个编号图必须同时有 `id="fig-N"` 与 `data-figure-number="N"` 且两者一致；
  ③ 文档序连续 `1..M`；
  ④ `href="#fig-N"` 不得指向不存在的图；
  ⑤ 正文（非链接 / 非图元 / 非代码）里的「图N」不得悬空；
  ⑥ 每个编号图至少被正文引用一次；违者判红（计入 `issues`）。
  无编号图元 ⇒ `V18 figure refs: SKIPPED (no numbered figures)`（老产物不炸红）；OK 行 `V18 figure refs: OK (m/n numbered, k refs)`。
  **v5.11 窄豁免（概览角色）**：带 `data-visual-role="overview"` 的图元**不占图号** ⇒ 豁免 ①「未编号图元」与 ⑥「必须被正文引用」两条；
  反向约束：**全文 `role="overview"` 的图元有且仅有 1 个**，且必须出现在**第一个 `<h2>` 章节之前**（位置错 ⇒ 判红）。豁免仅限该角色，不放开混编。
- **V19 · 备注去过程化**（v5.5 新增 · 文档级）—— 图注（`figcaption`）与结论段（`fig-insight`）不得写**笔记处理过程 / 溯源口吻**
  （「本图无数值换算」「文字均取自原文」「均为文中数值」「示例口径」「以正文数据为准」「把原文原句拆成可视化结构，便于与上下文对照理解」等）⇒ 命中判红；
  没有可写的就留空（`caption=""` ⇒ 隐藏图注）；OK 行 `V19 meta note: OK (no process-meta wording)`。
  v5.7 起判定策略单一来源 `scripts/fig_note_policy.py`（新增禁「口径 / 正文 / 原文 / 披露 / 约数 / 确切值 / 便于…理解」等）。
- **V20 · 图元版式（溢出 / 重叠）**（v5.7 新增 · 文档级）—— SVG 内 `<text>` 文本 bbox 越出 viewBox、或同一张图内两段文本相交重叠 ⇒ 判红；
  时间线文字含整句标点（`。？！?!；;`）同样判红；OK 行 `V20 figure layout: OK (n figure(s), no overflow/overlap)`。
- **V21 · 聚合图元逐项有据**（v5.11 新增 · 只对 `data-visual-role="overview"` 的图元生效）——
  概览图元把每一条内容（thesis / metrics / items / path）的「可见文字 + 逐字依据」序列化进 `data-visual-basis` 属性，门禁逐条核对：
  ① 每条都有 basis；② basis 必须是源文的**逐字单行子串**（逐字比对须带 `--source`，否则跳过）；
  ③ 条目里的**每个数字**必须出现在自己的 basis 内（拦截数字漂移）；
  ④ caption / insight 不得含处理过程话术（复用 `scripts/fig_note_policy.py`，**不新增词表**）；
  ⑤ 缺 `data-visual-basis` / 条目数为 0 / 条目数超上限 ⇒ 判红。
  判定逻辑在 `scripts/overview_gate.py`（阈值从 `scripts/figspec_overview.py` 的 `LIMITS` **import**，单一来源）；
  OK 行 `V21 overview per-item evidence: n overview figure(s) checked`。
- **V22 · 页面级暗色 token 层**（v5.12 新增 · 文档级 · 只对 HTML 页面生效）——
  全文版笔记页提供 `@media (prefers-color-scheme: dark)` 暗色层（作用域 `body:not(.recap)`），
  门禁逐条核对：① 长文页声明 `<meta name="color-scheme" content="light dark">`
  （**recap 页不得有** —— 它有 `#rc-theme` 手动开关，交给 UA 自动适配会与手动切换打架）；
  ② 暗色块内**每条选择器**都带 `body:not(.recap)`，且源序上**晚于**主题预设（`ldp-theme-*`）、
  token 规则同时命中 **figure 级**主题预设；③ 暗色 token 集合与亮色 `:root` **完全一致**（不缺、不多）；
  ④ 亮色 CSS 里所有带硬编码色的选择器（页面骨架 / `.fig-inter-*` 交互族 / SVG 族写死填色）
  暗色块**逐条覆盖**（选择器归一化后一一对应）。
  判定逻辑在 `scripts/dark_token_gate.py`；
  OK 行 `V22 dark token layer: OK (n tokens, m hardcoded selectors covered)`。

> **迁移原则（v5.1 P9）**：V13 / V14 / V15 / V16 只对**新契约图元**（`data-visual-design` 非空）生效
> ⇒ 老图元（design 为空）、老产物与老夹具**不炸红**；V17 对所有图元生效，但它**只放宽不收紧**
> （整串优先，整串不中才拆段逐段逐字）；V18（v5.2 K）只在存在编号图元时生效，无编号的老产物 SKIPPED；V19（v5.5）与 V20（v5.7）对所有图元生效、与源文无关（始终生效）。
> **V21（v5.11）** 只对 `role="overview"` 的图元生效；其中「逐字比对」部分须带 `--source`（与 V2 / V7–V11 / V17 同口径），结构与话术判定始终生效。

```bash
python scripts/render_figures.py cleaned.md cleaned_fig.md --report tmp/fig_report.md
# V13–V16 / V18 / V19 / V20 与源文无关 ⇒ 没有 --source 也生效；V2 / V7–V11 / V17 须带 --source
# V21（聚合图元）只有「basis 逐字比对」须带 --source；结构与话术判定始终生效
python scripts/check_visual_diversity.py cleaned_fig.md --source cleaned.md --recap
```

> **宁缺毋滥**：匹配不上溯源的候选图元**不出图**（`render_figures.py` 自动丢弃并写进报告），
> 而不是"差不多就算"。8 族枚举与自动发现判定优先级见 `references/figure-grammar.md` §10。

### 图元错误清单与正文结论解耦（v4.33 P1 新增）

- **两张清单**：正文门禁（`scripts/verify_all.py` 的各规则 PASS/FAIL）与图元错误清单**分表**；
- 图元错误**不计入**正文结论与退出码 —— 图元再差也不改「正文 PASS/FAIL」，退出码语义保持向后兼容；
- 图元错误单列一段：`=== 图元错误清单（图元问题不计入正文结论）===`，
  每条带 `figure#N` + `id` + `type` + 命中规则 + 原因 + **溯源串 + 正文行号**（跨门禁溯源锚点）；
- 处置口径：图元错误 ⇒ **丢图或修图**（重生成 / 改写图元），不回头改正文结论；
- V7–V11 **只在提供了 `--source` 时生效**（没有原文就没有比对基准 ⇒ SKIPPED，与 V2 同口径）；**V12 只看图注，与源文无关 ⇒ 始终生效**；
- v5.1 P9：**V13–V16 是契约类判据（与源文无关）⇒ 始终生效**（但只对新契约图元 `data-visual-design` 非空生效）；
  **V17 与 V2 同口径（整串优先、否则逐段逐字）⇒ 须带 `--source`**；
- v5.2 K：**V18 只看文档自身（编号 / 链接 / 文本引用），与源文无关 ⇒ 始终生效**（仅当存在编号图元）；
  V18 不并入 `## 图元错误清单（V7–V17）` 报告段，只在门禁输出的 `V18 figure refs:` 行单列；
- 图元门禁自身的报告单列一段 `## 图元错误清单（V7–V17）`（v5.1 P9 起由 V7–V12 扩到 V17；旧标题锚点保留）；
- v5.5：**V19 只看图注 / 结论段文本，与源文无关 ⇒ 始终生效**；
- v5.7：**V20 只看 SVG 文本几何（bbox 出画布 / 两两相交 / 时间线整句标点），与源文无关 ⇒ 始终生效**；
- 图元门禁自身（`scripts/check_visual_diversity.py`）仍按 V1–V20 判红退出码 1 —— 两套门禁各自独立。


## Phase 4 · recap 产物（v4.30 P2 新增 · v4.31 P3 补 R8 · v4.33 P2 补 R9 · v4.34 D3 补 R10/R11 · v4.35 F2 补 R12 · v5.1 P9 R3 改逐段口径 · v5.4 P1-4 补 R13 · v5.10 补 R14/R15 · v5.18 P2-1 补 R16）· 16 项

> recap 是**独立产物**，走**独立门禁**；**不得**套用长文的六重守恒门禁（v4.26）——
> 守恒要求「零丢失」，recap 要求「提炼」，二者语义冲突。规约见 `references/规约清单.md` 57–60、68、70–71。
> 工具：`scripts/check_recap.py <recap.html> --source <cleaned.md> [--report <report.md>]`，任一项不过 ⇒ 退出码 1。

- **R1 · 零位图** —— 全文不得出现 `<img>`（recap 坚持矢量 / HTML 组件）；
- **R2 · 图元多样性** —— ≥1 个图元，且单一 `data-visual-type` 占比 ≤ 60%；
- **R3 · 溯源有效性** —— 5 个 `data-visual-*` 属性齐备 + 有 `<figcaption>`，
  且 `data-visual-source` 是**原始长文**的逐字子串（覆盖率 100%）；
  v5.1 P9 起为「**整串优先、否则逐段**」口径：整串是原文逐字子串 ⇒ 通过；整串不中才按 `" / "` 拆段，
  **每段各自**须是原文逐字子串 ⇒ 任一段不中即判红（语义仍是「逐字有据」，**不放宽为「非空即过」**；
  与 V2 / V17 同一判定实现，避免两套口径漂移）；
- **R4 · 目录锚点** —— 目录里每个 href 都有对应 id，且全文 id 不重复；
- **R5 · 单文件自包含** —— 无外部资源引用（`src`/`href`/`url()` → `//` 或 `http:`），且无 `<script>`；
- **R6 · 骨架完整** —— kicker ≥1、唯一 H1、lede ≥1、PART ≥1、module ≥1；
- **R7 · 语义块密度** —— 单个 module 内洞察（`> [!insight]`）≤1、关键词（`**词**`）≤3；
- **R8 · 零脚本纪律**（v4.31 P3 新增）—— 不得含内联事件属性（`onclick=` 等 `on*=`）、
  不得含 `javascript:` URL；交互只许走纯 CSS（`<details>` / `:checked` / `:has()`）。
  R5 只挡 `<script>`，R8 挡「把脚本塞进属性」—— 两者合起来才是完整的零脚本约束；
- **R9 · 图元密度**（v4.33 P2 新增）—— 每个 module 至少 1 个图元（缺图的 module 序号写进报告与退出码）；
  与 R2 **独立判定**：R2 管「图元够不够多样」，R9 管「每个 module 有没有图」。
- **R10 · 图元保真**（v4.34 D3 新增）—— 图元错误清单（V7–V11）必须**零命中**：
  图元里的**数字 / 标签 / 归属 / 单位**都要能在原文逐字命中（复用 `check_visual_diversity` 的同一套判定）。
  recap 允许改写**叙述**，但**不允许图元说原文没说的话** ⇒ 判红并点名 figure#N。
- **R11 · 溯源边界**（v4.34 D3 新增）—— 溯源字段不得在句中截断：
  长片段（≥40 字符）若在原文里的**每一处**出现都被词内字符紧接着切断 ⇒ 判红（典型：写源串时硬截 60 字）；
  短引述（如「靠人力巡检」）是合法用法，不判。
- **R12 · 流水线可复现**（v4.35 F2 新增）—— recap 必须能从「流水线输入骨架 md」端到端重建
  （须传 `--input-md <recap.md>`；未传 ⇒ SKIPPED，向后兼容）：
  ① 骨架 md 每个 `###` module 至少 1 个 `> [!quote]` **逐字引述块**；
  ② 每个图元的 `data-visual-source` 必须是**骨架 md**的逐字子串（溯源串要写进骨架，
     通常取本 module 引述块原句）⇒ 换机器重跑能复现同一张图；
  ③ 每个引述块必须是**原始长文**的逐字子串（须带 `--source`）；
  ④ HTML 的 module 数与骨架 md 一致，且每个 module 都渲染出 `<blockquote class="q">`。
- **R13 · 引文质量**（v5.4 P1-4 新增）—— 骨架 md 的 `> [!quote]` 引述块必须是**好引文**
  （须传 `--input-md`，与 R12 同开关；未传 ⇒ SKIPPED；可加 `--quote-terms <json>` 追加项目词表）：
  含已知 ASR/领域错词（默认库 `references/asr_corrections.yaml` + `scripts/safe_replacements_2.json`）/
  长度不在 8–90 字符 / 以悬空标点或连接词结尾的破碎句 / 口癖碎片 / 引号括号不配对 ⇒ 判红并点名 module 与引文。
- **R14 · 强调密度**（v5.10 新增）—— recap 正文的**强调块**（`blockquote.q` 引述 + `blockquote.ins` 洞察 +
  `div.fig-insight` 图下结论）字数不得超过「强调 + 叙述」总字数的 **55%**：
  强调块不得淹没叙述正文。标定：三胖 v57 **改前**真实 recap = 60.4%（判红）、**改后** = 48.0%（通过），
  两侧余量均 ≥ 5 个百分点。**小样本保护**：强调+叙述总字数 < **400** 时 SKIPPED（不判红）——
  微型夹具的密度比没有统计意义。阈值常量 `MAX_EMPHASIS_RATIO` 在 `scripts/recap_density_gate.py` 顶部。
- **R15 · 重复度**（v5.10 新增）—— 同一 module 内「强调块两两」「强调块 vs 叙述段」，
  以及跨 module「强调块两两」之间不得出现**字符级近重复**
  （SequenceMatcher ≥ **0.75** 或 bigram Jaccard ≥ **0.60**）：
  典型形态是「图下结论把引述逐字复读一遍」或「洞察复述本 module 正文」。
  标定：改前最高 seq = 0.98 / jac = 0.90（判红）、改后最高 seq = 0.33 / jac = 0.09（通过）。
  阈值常量 `DUP_SEQ_THRESHOLD` / `DUP_JACCARD_THRESHOLD`。
- **R16 · 同步门禁**（v5.18 · P2-1 新增）—— 正文 md（`check_recap.py --main-md <md>`）的 mtime 晚于
  recap.html ⇒ 判红（`R16: stale recap`）：改过正文未重生成 recap 视为陈旧产物，不靠人记。
  未传 `--main-md` ⇒ SKIPPED（向后兼容）；`quick_gate.py` 同口径（命中同目录唯一 `*_recap.html`
  或显式 `--recap`，recap 比正文旧 ⇒ `recap_sync` FAIL，整体非 0）。

```bash
python scripts/render_figures.py recap.md recap_fig.md --replace --report tmp/recap_fig_report.md
# --spec 契约路线必须显式 --max-figures 20：默认上限 max(12, 密度下限) 会静默丢弃第 13 个图元 ⇒ R9 判红
python scripts/render_figures.py recap.md recap_fig.md --spec tmp/recap_spec.json --max-figures 20 --report tmp/recap_fig_report.md
python scripts/markdown_to_html.py recap_fig.md recap.html --recap
python scripts/check_recap.py recap.html --source cleaned.md --input-md recap.md --report tmp/recap_report.md
python scripts/recap_quote_guard.py --recap recap.md --report tmp/quote_quality_report.md
```

> 骨架语法、两类产物的关系表与反模式见 `references/recap-spec.md`。
> **反模式**：只跑长文的 `verify_all.py` 就宣称「recap 也过了」—— 那是两套门禁，长文过不代表 recap 过。


## OCR 改写 · 3 项

23. 冲突项均以 OCR 文本为准；
24. 补充项已插入并标 `[来源：图片OCR]`；
25. 差异清单写入本文件报告行。

## 配图生成 · 4 项

26. 必要性判定按清单逐项比对；
27. 生成图保存到 `img/`；
28. 文件名遵循 `fig-X-Y-语义.png`；
29. 不覆盖原始输入图。

## 视频关键帧再生 · 5 项

30. 关键帧 OCR 抽取完成；
31. 重要辅助帧已按 4 类清单判定（概念/理论/实操/OCR 强相关）；
32. 装饰帧（讲师头像/片头片尾/空白）已跳过，未入 `img/`；
33. 重新生成的图片保存到 `img/`，命名遵循 `fig-keyframe-NN.png`；
34. HTML 中按 OCR 文本与正文匹配位置插入，含 `alt` 与 `data-source="generated-from-keyframe"`。

## 原帧智能裁剪与插入（Phase 1.8 · v4.19 新增）· 4 项

35. **cleaned.md 中 `![]()` 引用数 ≤ 8**（8 张硬上限，超过则截断；qa-gates 强制数字 ≥ 0 且 ≤ 8）；
36. **`img/fig-crop-*.jpg` 文件存在且每张 ≤ 200KB**（JPEG quality=85 + optimize=True 强制保证，超则 quality 递减重压）；
37. **每张图对应 H3 在 cleaned.md 中存在**（h3_target 必为 cleaned.md 中实际存在的 H3 编号，缺失则该帧跳过，图片保留在 `img/` 但不入 md）；
38. **每张图 caption ≥ 5 字**（非空占位，防止 LLM 返回空字符串或单字 caption）。

> 完整定义与失败模式处理见 `references/phase-1.8-frame-crop.md` §6 硬约束 + §8 验收。

## 配图视觉规范（人工验收，原 35-38，v4.19 起重编号为 39-42）· 4 项

39. **文字未溢出容器**（容器宽度 ≥ 文字宽度 × 1.2；长文本自动换行）；
40. **文字与背景对比度 ≥ 4.5:1**（深色背景配浅色文字，浅色背景配深色文字）；
41. **字号充足**（标题 ≥ 36px / 正文 ≥ 24px）；
42. **禁止"深+深"或"浅+浅"组合**。

> 此 4 项由人工验收覆盖，详见 `references/image-style.md` §5。`scripts/generate_image.py` 已自动注入视觉规范段到每个 prompt。

## 整体退出

所有阶段验收通过后，最终会话总结（**非文档内**）必须包含：

- HTML 实际输出路径；
- `img/` 中已生成的图片清单（或明确说明无配图）；
- **净化统计**（4 类噪声清理估算、字符数、保留率、保留率异常说明）—— **不得写入最终 HTML**；
- 任何警告项与残留的人工介入建议。

> 净化统计从 `references/purification-prompt.md` "净化统计" 节取数；最终 HTML 不含 `## 统计` 区块（对应 Step 10 #12）。
## Phase 3 · 标题编号形态（v4.32 新增）· 1 项

> 规约 `HEADING-NUMBER-FORM`（`references/规约清单.md` 61）。工具：`scripts/verify_all.py` 规则 `HEADING_NUMBER_FORM`
> （判定逻辑：`scripts/heading_numbering.py`）。

- **N1 · 编号形态合法** —— 全文 H2~H5 标题不得出现三类问题：
  ① **双编号残留**（`2.1 1 页面点击…`）② **编号层级不符**（H3 写成 `2 标题`）③ **编号序列异常**
  （H2 不连续递增 / H3·H4 未在父级内从 1 起算）。
  整层不使用编号的文档（`## 一章`）豁免缺编号；年份式标题（`## 2024 年度总结`）不参与序列判定。

```bash
python scripts/verify_all.py cleaned.md --raw-md raw.md --html final.html
```

> 实战来源：2026-12-18「低价引流」项目 —— 此前 `verify_all` 查 H3 密度/总数却**不查编号形态**，
> 贪心正则回溯造成的 `2.1 1 页面点击…` 全量放行。
