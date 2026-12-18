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
3. **H4 已启用**：文档存在 H4，且每个 H3 下 H4 ≤ 18；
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

## Phase 3 · 图元质量（v4.28 P1 新增）· 6 项

> 规约 `VISUAL-*`（`references/规约清单.md` 54–56）。工具：`scripts/check_visual_diversity.py`。
> 任一项不过 ⇒ 退出码 1。生成侧：`scripts/render_figures.py`（契约见 `references/figure-grammar.md`）。

- **V1 · 元数据完整性** —— 每个 `<figure>` 带齐 5 个 `data-visual-*` 属性（且非空），覆盖率 100%；
- **V2 · 溯源有效性** —— `data-visual-source` 必须是源文（cleaned.md）的**逐字子串**，覆盖率 100%；
- **V3 · 图注覆盖率** —— 每个 `<figure>` 有 `<figcaption>`，覆盖率 100%；
- **V4 · 类型多样性** —— 单一 `data-visual-type` 占比 ≤ 60%；
- **V5 · id 唯一性** —— `data-visual-id` 无重复；
- **V6 · 零位图** —— recap 路线下图元内不得出现 `<img>`，全文不得出现 Markdown 图片。

```bash
python scripts/render_figures.py cleaned.md cleaned_fig.md --report tmp/fig_report.md
python scripts/check_visual_diversity.py cleaned_fig.md --source cleaned.md --recap
```

> **宁缺毋滥**：匹配不上溯源的候选图元**不出图**（`render_figures.py` 自动丢弃并写进报告），
> 而不是"差不多就算"。8 族枚举与自动发现判定优先级见 `references/figure-grammar.md` §10。


## Phase 4 · recap 产物（v4.30 P2 新增 · v4.31 P3 补 R8）· 8 项

> recap 是**独立产物**，走**独立门禁**；**不得**套用长文的六重守恒门禁（v4.26）——
> 守恒要求「零丢失」，recap 要求「提炼」，二者语义冲突。规约见 `references/规约清单.md` 57–60。
> 工具：`scripts/check_recap.py <recap.html> --source <cleaned.md> [--report <report.md>]`，任一项不过 ⇒ 退出码 1。

- **R1 · 零位图** —— 全文不得出现 `<img>`（recap 坚持矢量 / HTML 组件）；
- **R2 · 图元多样性** —— ≥1 个图元，且单一 `data-visual-type` 占比 ≤ 60%；
- **R3 · 溯源有效性** —— 5 个 `data-visual-*` 属性齐备 + 有 `<figcaption>`，
  且 `data-visual-source` 是**原始长文**的逐字子串（覆盖率 100%）；
- **R4 · 目录锚点** —— 目录里每个 href 都有对应 id，且全文 id 不重复；
- **R5 · 单文件自包含** —— 无外部资源引用（`src`/`href`/`url()` → `//` 或 `http:`），且无 `<script>`；
- **R6 · 骨架完整** —— kicker ≥1、唯一 H1、lede ≥1、PART ≥1、module ≥1；
- **R7 · 语义块密度** —— 单个 module 内洞察（`> [!insight]`）≤1、关键词（`**词**`）≤3；
- **R8 · 零脚本纪律**（v4.31 P3 新增）—— 不得含内联事件属性（`onclick=` 等 `on*=`）、
  不得含 `javascript:` URL；交互只许走纯 CSS（`<details>` / `:checked` / `:has()`）。
  R5 只挡 `<script>`，R8 挡「把脚本塞进属性」—— 两者合起来才是完整的零脚本约束。

```bash
python scripts/render_figures.py recap.md recap_fig.md --replace --report tmp/recap_fig_report.md
python scripts/markdown_to_html.py recap_fig.md recap.html --recap
python scripts/check_recap.py recap.html --source cleaned.md --report tmp/recap_report.md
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
