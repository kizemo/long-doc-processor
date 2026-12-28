# 全文版 v5.7 质量优化计划（2026-12-27）
# 主题：图注去过程化 · 图元版式防重叠 · 正文成句通顺

状态：Phase A/B/C 已实施并通过验收（2026-12-27；仓库改动未 commit，等逐文件点名）
输入用户反馈（2026-12-27）：
1. `final.html` 第一段「标准是在过去一年同时运营这 200 个品牌」不通顺；
2. 图 1 出现文字重叠；
3. 「口径：数据时间范围为10月1日至10月31日；增长比例及降幅为正文披露的约数或确切值。」这类已明确要求删除的
   笔记处理流程备注仍存在。

---

## 一、取证与根因（全部盘上可复核）

### 1.1 首段不通顺：源头在 Phase 1.7 semantic 改写，后续阶段无「成句」检查

证据链（`G:\study\2026-12-26_三胖_全店布局\tmp\`）：

| 阶段 | 文件:行 | 原文 |
|---|---|---|
| prep（原始口语） | `三胖_全店布局_prep.md:10` | 「后面的标准是什么呢？在过去一年当中，我们同时在这些品牌里面打了 200 个品牌。这 200 个品牌能获得增长的，那为什么增长的？我们算了一下，比例是 70%。…」 |
| smoothed（通顺化，仍完整） | `三胖_全店布局_smoothed.md:9` | 「后面的标准是什么呢？在过去一年当中，我们同时在这些品牌里面打了 200 个品牌。这 200 个品牌能获得增长的比例是多少？我们算了一下，是 70%。…」 |
| **semantic（首次变病句）** | `三胖_全店布局_semantic.md:7` | 「**标准是在过去一年同时运营这 200 个品牌**，增长比例约为 70%。…」 |
| 后续全部继承 | `summary.md:7` → `restructured.md:12` → `asr_fixed.md:12` → `grouped.md:12` → `refined_chunk.md:11` → … → `clean_v56.md:11` | 同上 |
| S3 chunk 未修 | `refine_chunk_report.md` c-h2-0 | in=132 → out=132（原样保留） |

根因（4 层叠加）：
1. **源头改写丢主语**：Phase 1.7 semantic 的提示词来自技能 `references/phase-1.7-semantic-pass.md`
   （由项目 `tmp/_llm_stage.py` 的 `build_semantic_prompt()` 读取），要求「深度语义优化 / 不减少信息量 / 改写为陈述式」，
   但没有「不得删主语、不得把问答句压成名词化残句、保留主谓宾」的硬约束；模型把「后面的标准是什么呢？…
   我们同时在这些品牌里面打了 200 个品牌」压成无主语判断句。
2. **S3 精炼不负责病句**：`refine_stage.py` 的 CHUNK_PROMPT 只有「去口语 / 提炼 / 结构化 / 精炼」，
   `validate_chunk` 只校验数值、术语、禁词、H4、表格占位符——**没有任何句法/通顺校验**；LLM 沿用原句即可过。
3. **新门禁维度缺位**：G20 管错词、G22 管口语词（词表）、G21 管段落数；都不检查「缺主语 / 残句 / 名词化堆叠」。
4. **S5 人工通读抽样规则漏了门面**：上轮「每章抽 2 段」没有强制覆盖「全篇首段 / 每章 H2 导语 / 小标题下首段」，
   导致我上轮 S5 写「必须修 0」时漏掉了第一段。

### 1.2 图 1 文字重叠：生成数据超长 + 时间线固定槽位 + 无版式门禁

- 图 1 = `lf-01`，族「时间线｜横向时间轴节点图」，6 个节点（`longfig_spec_v56.json` 第 1 个图元）。
- `scripts/render_figures.py`：`svg_timeline()`（L364–393）：
  - `span = (900 - 2*80) / (6-1) = 148 px` 固定等距；
  - `time` 文字（L385）`font-size=19` **单行、不折行、不截断**：如「10 月 1 日至 10 月 31 日」（12 字≈228px）、
    「AI当前的应用重点是提效，而非提供策略」（18 字≈342px），远超 148px，且首节点 `cx=80` 居中导致向左出画布；
  - `label` 只用 `_wrap(…, 12)` 按**字数**折行（12 字×15px≈180px > 148px），仍必然与邻节点重叠。
- 数据质量层：生成器把整句/非时间内容塞进 `time`（「这个年度不算了」「方法论已持续实践几年」「今天，我们释放一套
  有确定性的增长方法论」），把 intro 段拆成 6 个「时间点」——这不是时间线，是句子切片。
- 根因：
  1. 生成器 data 契约只写 `{"time":"时间或阶段(逐字)","label":"…"}`（`tmp/_longfigs_gen_v52.py:55`），
     **无长度上限、无时间语义校验、无标点/整句禁用**；
  2. 渲染器按固定等分槽位排版，**不按像素测宽、不随文本长度加宽画布、不缩小字号、不竖排错层、不做首尾锚点收边**；
  3. 门禁只查内容（V1–V19 溯源/元话语），**没有图元版式几何检查**（出画布 / 文本 bbox 相交都不判红）；
  4. 无版式单测（时间线长标签夹具）。

### 1.3 「口径：…正文披露的约数或确切值」复发：生成器仍强制口径话术 + V19 黑名单太窄 + 上轮只修了成品

新生成的 `tmp/longfig_spec_v56.json`：**12/16** 张 caption 以「口径：」开头；`recap_spec_v56.json`：**4/8** 张。
典型：`口径：数据时间范围为10月1日至10月31日；增长比例及降幅为正文披露的约数或确切值。`

- **直接根因（生成器）**：`tmp/_longfigs_gen_v52.py`
  - `make_item()` L277–279：`if "口径" not in caption: caption = "口径：" + caption if caption else "口径：本图无数值，内容取自原文逐字。"` —— **强制加「口径：」前缀**；
  - prompt L443 明确要求：`"caption":"口径句：以「口径：」开头，写明单位/时间范围/是约数还是确切值；没有数值就写「本图无数值」"`；
  - L282 insight 兜底 `"该图把原文要点结构化呈现，便于对照正文理解。"` 同样是过程话术；
  - `tmp/_recap_gen_v52.py` 第 23、43 行 `import _longfigs_gen_v52 as G`，复用同一套 prompt/规范化 ⇒ 两套图同病。
- **为什么上轮「全绿」**：
  1. 上轮（handoff §AD）只清了**成品** `longfig_spec_v52.json / recap_spec_v52.json` 和 `figure-contract.md`，
     没改生成器的 prompt 与 `make_item`；本轮重新生成即全部回到旧口径；
  2. 生成器脚本不在技能仓库 `scripts/`（只在项目 `tmp/`），技能维护不到；
  3. V19（`scripts/check_visual_diversity.py:1068` `_META_NOTE_PATTERNS`）只有 12 条精确短语，
     **不包含**：`口径`、`正文披露`、`正文所列`、`正文未注明`、`约数或确切值`、`确切值`、`示例数据`、`文中示例`、
     `非统一时间范围`、`本图涉及`、`便于对照正文理解` —— 用户点名的这句一条都没命中；
  4. V12 要求「量化图元 figcaption 必须写明单位/时间/约数」，与「图注不得写口径话术」的目标冲突未裁决，
     提示词就用「口径句」来满足 V12；
  5. 文档自相矛盾：`references/figure-contract.md:135` 已写「不加『口径：』前缀」，
     但 `references/figure-grammar.md:257/468` 仍以 `"caption": "口径：巡检次数/天"` / 「口径：2026Q3」作示例。

### 1.4 共同系统性根因（为什么"修了又冒出来"）

1. **只修成品，不修生产器**：图注问题和图 1 数据问题都在生成器 prompt/规范化里，成品清理只是临时遮住；
2. **规则没有单一来源**：策略散落在生成器 prompt、`make_item` 兜底、`render_figures.validate_spec`、V19 三处，
   文档两处不一致；
3. **门禁依赖开放世界黑名单**：只列了 12 条短语，换一种同义话术就漏；且没有「用户点名的句子」回归用例；
4. **版式缺陷无自动化验收**：V1–V19 全是内容/溯源性检查，没有几何检查；上轮也没按用户偏好用 Edge 截图肉眼验收；
5. **生成器不在技能仓库**：`_longfigs_gen_v52.py` / `_recap_gen_v52.py` / `_llm_stage.py` 是项目 tmp 副本，
   技能升级触达不到，下次新项目还会复制旧脚本。

---

## 二、目标与验收口径

| 目标 | 可验收判据 |
|---|---|
| G-1 图注/insight 零过程话术 | 新 spec 与最终 HTML 中 caption/insight 不含：`口径`、`正文`、`原文`、`文中`、`本图/本表`、`披露`、`所列`、`逐字`、`取自`、`示例`、`约数`、`确切值`、`假设值`、`样本值`、`对照正文`、`便于…理解`；caption 只允许「单位：…」「时间：…」式读者注或空字符串 |
| G-2 图元无版式溢出/重叠 | 新增版式门禁通过：所有 `<text>` bbox 在 viewBox 内且同图文本互不相交；图 1 经 Edge 截图人工确认无重叠 |
| G-3 时间线数据合法 | 时间线节点 `time` ≤8 汉字、不含 `。？！；`、非整句；`label` ≤18 汉字；生成器校验不过即重试/改族 |
| G-4 首段/导语成句通顺 | semantic prompt 加句法约束；新产物首段主谓完整；抽查每章 H2 导语 + 每个新增小标题首段 + 全篇首段 |
| G-5 防复发 | 用户点名的原句/原图注/原图全部固化为回归测试用例；生成器收编进技能仓库，单测覆盖 prompt/规范化 |

---

## 三、方案（按优先级）

### P0-1 图注/insight 去过程化：单一策略 + 修生产器 + 升级门禁（用户明确要求，优先）

1. **新增单一策略模块** `scripts/fig_note_policy.py`（生成器、render 校验、门禁三处共用）：
   - `BAD_NOTE_PATTERNS`：`口径`、`正文`、`原文`、`文中`、`本图`、`本表`、`披露`、`所列`、`逐字`、`取自`、
     `示例`、`约数`、`确切值`、`假设值`、`样本值`、`对照正文`、`上下文对照`、`便于.*理解`、`处理过程`；
   - `FIG_NOTE_PROMPT_RULES`：给生成器的提示词片段——caption 可省；只写读者需要的**单位/时间窗**
     （例：`单位：元`、`时间：2025 年 8 月至 2026 年 1 月`）；**绝不出现「口径」二字**，不写正文/原文/本图/示例/约数/确切值等；
     无可写 ⇒ `""`（renderer 隐藏图注）；insight 只写业务结论，≤120 字；
   - `sanitize_caption(raw)`：命中任一禁用模式 ⇒ 丢弃（置 `""`），不自动加前缀；
   - `is_meta_note(text)`：给 V19 与 `validate_spec` 共用。
2. **修改生成器**（`_longfigs_gen_v52.py` → 收编为技能 `scripts/figspec_long.py`，详见 P2）：
   - 删除 L278–279 的「口径：」强制前缀与 fallback 文案；改为 `caption = sanitize_caption(...)`；
   - prompt L443 改为上面的 FIG_NOTE_PROMPT_RULES；L282 insight 兜底改为 `relation`（业务结论）或要求重试，不写
     「结构化呈现/便于对照正文理解」；
   - 校验不过时把禁用词回填 prompt 重试（复用 refine_stage 的反馈模式）。
   - `_recap_gen_v52.py` 复用同一模块，改 import 后自动同步。
3. **`render_figures.validate_spec()` 接入 `is_meta_note`**：caption/insight 命中禁用模式即 spec 校验失败
   （带明确错误回给生成器重试），不让坏文案进渲染阶段。
4. **V19 升级**（`scripts/check_visual_diversity.py`）：
   - 由 12 条短语黑名单升级为 `fig_note_policy.BAD_NOTE_PATTERNS`（正则）；
   - 额外规则：caption 若以「口径」「注：」「说明：」开头直接判红；
   - 扩展扫描对象：现有 figcaption/fig-insight 照旧，且扫描 `data-visual-*` 之外的图内文字不误伤；
   - 文档同步：`figure-grammar.md` L257/L468 示例改为 `单位：元` / `时间：2026Q3` 或不写；`figure-contract.md` 补禁用词表；
     `规约清单.md` §79、`qa-gates.md` 更新口径。
5. **V12 联动**：确定「读者注」正例（`单位：…` / `时间：…` 满足量化族 `_units_in`/scope 检查）；
   量化图若无需注，单位必须画进图形标签（如柱状图轴标/铭牌单位），并可调整 V12 判定：caption 或 data 标签含单位即通过。
   不允许再用「口径：…约数或确切值」满足 V12。
6. **测试** `tests/test_fig_note_policy.py`（新）：把用户点名的原句
   「口径：数据时间范围为10月1日至10月31日；增长比例及降幅为正文披露的约数或确切值。」
   与 V19 漏掉的同义句（正文所列/非统一时间范围/本图涉及/示例数据/便于对照正文理解/口径：本图无数值换算…）
   作为反例；「单位：元」「时间：2025 年 8 月至 2026 年 1 月」与空串作为正例。既有 `tests/test_visual_meta_note_gate.py` 扩充。

### P0-2 图元版式防重叠：契约 + 渲染自适应 + 版式门禁（用户点名图 1）

1. **数据契约收紧**（`render_figures.validate_spec` 与生成器共用）：
   - 时间线：`3 ≤ nodes ≤ 6`；`time` 长度 ≤8 汉字/字符（数字与空格可略放宽到 12 字符且不得含 `。？！；`），
     必须形如时间/阶段（含数字+月/年/日/Q/阶段词/第…步/前后 等白名单启发式），不接受整句；
   - `label` ≤18 汉字；任何 `data` 可见文字不得含句号（防句子切片）；
   - 生成器 prompt：时间线只用于**有明确先后顺序**的时间点/阶段；没有时序 ⇒ 换「流程 / 关系机制 / 卡片矩阵 / 步骤卡」；
     每个 `time` 必须是短标签；违规重试。
2. **渲染自适应**（`render_figures.py: svg_timeline`，同类固定槽位模板一并检查）：
   - 按像素估算文本宽度（CJK≈font-size，ASCII≈0.55×font-size）；
   - 槽位宽 `slot = span - 12`；`time` 按槽位宽自动折行（最多 2 行）或自动缩小字号（下限 13px）；
   - 节点数 ≥5 时允许画布加宽（`width = max(900, 2*pad + (n-1)*min_slot)`）或首尾节点 text-anchor 用 start/end 收边，
     避免 x=80 居中向左出画布；
   - 画布高度按最多行数计算，标签错层/加行避免相邻节点同行重叠；
   - 若仍放不下：`validate_spec` 阶段拒收该图元（生成器换短文案或换族），不允许「截断丢字」。
3. **版式门禁 V20「图元版式溢出/重叠」**（`scripts/check_visual_diversity.py` 新增，文档 `qa-gates.md`/`规约清单.md` 同步）：
   - 对每个 `<figure>` 内的 `<svg viewBox>`：提取 `<text x y font-size text-anchor>`，按像素估算 bbox；
   - 判红：① 文本 bbox 超出 viewBox；② 同一图内两段文本 bbox 相交（面积>0）；
   - 附带检查：时间线族 `time` 文本含句末标点或超 10 字符 ⇒ 判红；
   - 输出问题图号+坐标，进 `check_visual_diversity` 报告；对无 svg 的 HTML 卡片模板跳过。
4. **测试** `tests/test_timeline_layout.py`（新）：
   - 夹具 = 现有图 1 的 6 个长 `time`（含「10 月 1 日至 10 月 31 日」「AI当前的应用重点是提效，而非提供策略」），
     断言渲染后无 bbox 相交/无出画布；
   - 反例夹具触发 V20 判红；
   - 生成器校验拒绝 `time="这个年度不算了"`（非时间、口语残句）。

### P0-3 正文成句通顺：源头约束 + 精炼补位 + 通读必读范围

1. **改源头**：`references/phase-1.7-semantic-pass.md`（技能）新增硬约束：
   - 每个保留句必须主谓（或主谓宾）完整；不得为压缩删除主语；口语问答改陈述时补出主体（「我们/团队/该品牌」）；
   - 禁止把动词句压成无谓语名词短语（错误例：「标准是在过去一年同时运营这 200 个品牌」）；
   - 改写后逐段自检「是否有缺主语/残句/两句粘连」，有问题必须重写该段。
   项目 `tmp/_llm_stage.py` 的 semantic 阶段调用该文件，未来重跑自动生效。
2. **S3 精炼补位**：`refine_stage.py`
   - CHUNK_PROMPT 增加「通顺与成句」要求：发现残句/缺主语/病句必须改写为完整句（数值/术语/事实守恒不变）；
   - 校验后增加轻量「残句启发式」告警（如段首「标准是」「是在」「就是」且句内无施事主语、以「是」/「为」开头只有名词短语），
     命中则回填 prompt 重试（不判红）；长期可加一个 LLM 复审员（逐段返回残句清单）作为 S5 前置。
3. **S5 必读范围硬约束**（`references/refine-stage.md §8` + 报告模板）：
   除「每章抽 2 段」外，**必须**逐条列读并给结论：全篇第一段、每章 H2 导语（首个正文块）、每个 S2 新增小标题下的首段、
   S1 改词所在句。S5 报告必须附「已读清单」与行号，漏读即视为 S5 未完成。
4. **本轮产物修复**：首段按原意改写（保留 200 个品牌、70% 两个数字与全部信息），例：
   「我们的判断标准是：过去一年同时运营的这 200 个品牌中，约 70% 实现了增长。虽然无法保证所有企业都增长，但可以让 70% 的企业体量实现增长。」
   改后需重跑 `verify_all` / G20–G22 / recap 引文守卫（若该句被 recap 引用或作 quote 候选需重锚）。
5. **测试**：`tests/test_semantic_prompt_constraints.py`（断言 phase-1.7 文档包含成句约束关键词）；
   `tests/test_refine_fluency.py`（含缺主语样例被启发式命中并触发反馈）。

### P1 立即修复本轮产物（一次重出）

1. 打补丁到 `tmp/_longfigs_gen_v52.py` / 改用技能新版生成器 → 重生成 `longfig_spec_v57.json`、`recap_spec_v57.json`；
2. 按 P0-2 重渲染图 1（及全部图元），生成 `fig_v57.md`、`final.html`、`recap.html`；
3. 修首段 → 依次重跑验证链：G20–G22、`verify_all`、`verify_html`、`check_long_paragraphs`、`check_html_anchors`、
   `check_visual_diversity`（长文+recap，含新 V19/V20）、`check_recap`、`check_summary_schema`、`recap_quote_guard`、`regression_test`；
4. 按用户偏好**用 Edge** 打开 `final.html` 截图核对：第一段文字、图 1 无重叠、所有 figcaption 无「口径」话术；
5. 更新 handoff 与运行状态，数字盘上回读。

### P2 技能层面的结构性优化（防止再复发）

1. **把项目 tmp 的生成器收编进技能仓库**：
   - 新增 `scripts/figspec_long.py`（迁移自 `_longfigs_gen_v52.py`，去「口径」话术、加时间线长度/语义校验与反馈重试）；
   - 新增 `scripts/figspec_recap.py`（迁移自 `_recap_gen_v52.py`，复用同一 `figspec_long` 模块）；
   - 项目 `tmp/` 不再自持旧副本，技能文档写明「spec 生成用技能脚本」。
2. **规则单一来源**：`fig_note_policy.py` 同时被生成器、`render_figures.validate_spec`、`check_visual_diversity`（V19/V20）导入；
   文档 `figure-contract.md` / `figure-grammar.md` / `规约清单.md` / `qa-gates.md` / `SKILL.md` 统一表述，删掉所有「口径：」正例。
3. **质量门禁哲学从「黑名单」转向「策略 + 正反例回归」**：
   - 用户点名的每一句都进测试反例；
   - 对开放类（口语、病句）保留「机器高精度 + LLM 审计员 + S5 必读范围」三层，不让门禁全绿 == 可直接交付的假象。
4. **发布前检查清单**：产物交付前必须做一次 Edge 截图人眼验收（首段 + 首图 + 随机 2 图），写入 `references/refine-stage.md §8`。

---

## 四、受影响文件清单

技能仓库 `F:\soft\00selfmade\long-doc-processor`：
- 新增：`scripts/fig_note_policy.py`、`scripts/figspec_long.py`、`scripts/figspec_recap.py`
- 修改：`scripts/render_figures.py`（timeline 自适应 + validate_spec 接策略 + 时间线约束）、
  `scripts/check_visual_diversity.py`（V19 正则升级 + V20 版式）、
  `scripts/refine_stage.py`（成句要求/残句反馈）、
  `references/phase-1.7-semantic-pass.md`、`references/figure-contract.md`、`references/figure-grammar.md`、
  `references/qa-gates.md`、`references/规约清单.md`、`references/refine-stage.md`、`SKILL.md`
- 测试：`tests/test_fig_note_policy.py`、`tests/test_timeline_layout.py`、`tests/test_semantic_prompt_constraints.py`、
  `tests/test_refine_fluency.py`；扩充 `tests/test_visual_meta_note_gate.py`

测试项目 `G:\study\2026-12-26_三胖_全店布局`：
- `tmp/_longfigs_gen_v52.py`、`tmp/_recap_gen_v52.py`（接技能新模块或删副本改调用）
- 重出：`longfig_spec_v57.json`、`recap_spec_v57.json`、`fig_v57.md`、`output\三胖_全店布局_final.html`、
  `output\三胖_全店布局_cleaned.md`、`output\三胖_全店布局_recap.html`
- 报告/状态：`tmp\semantic_review_2026-12-27.md` 增补、`tmp\_v56_run_state.md`、handoff §AF

---

## 五、验收标准（全部实测并盘上回读）

1. 新 spec caption/insight 命中 `BAD_NOTE_PATTERNS` = 0；caption 非空数 = 真正需要单位/时间说明的图数；
2. V20 版式门禁 PASS；图 1 无文本 bbox 相交、无出 viewBox；Edge 截图人眼确认无重叠；
3. 时间线所有 `time` ≤8 汉字且不含句末标点；`label` ≤18 汉字；
4. 首段为完整主谓句；每章 H2 导语、S2 新增小标题首段经 S5 必读清单逐条记录；
5. 全套门禁 PASS（verify_all 含 G20–G22、verify_html、long_paragraphs、html_anchors、visual 长文/recap 含 V19+V20、
   check_recap、summary_schema、recap_quote_guard、regression_test）；
6. 新测试全绿；仓库改动未 commit（等用户逐文件点名）。

## 六、风险与未决

- 图注禁用词范围较宽，可能误伤合法「示例」（如引用语料术语）；通过正反例清单定稿，必要时给白名单（如「单位」「时间」前缀）。
- V12 与 V19 的联动需实测：量化图无 caption 时是否被 V12 判红；若判红，则要求量化图带「单位：…」读者注，或修改 V12 接受图上标签含单位。
- 时间线数据语义自动判别（是否真时间点）只能启发式，最终靠生成器 prompt + S5 看图确认。
- 重生成 spec 会改变全部图元/引文锚点：必须一次走完 S1 之后的重渲染链并重跑全套门禁；旧 v56 产物保留备份。
- 本计划不含 ASR 重跑与「万元/万人」口径裁决（仍挂起）。

## 七、执行顺序

1. Phase A（仓库修复，先单测）：fig_note_policy → 生成器迁移修复 → render 版式/校验 → V19 升级+V20 → 文档/测试；
2. Phase B（产物重出）：打补丁/换生成器 → 重新生成 spec → 重渲染 → 修首段 → 全套门禁 → Edge 截图验收；
3. Phase C（收口）：handoff §AF + 运行状态 + 交接 prompt（未 commit，等逐文件点名）。

---

## 八、执行结果（2026-12-27 收口 · 全部盘上回读）

### 8.1 状态对照
| 阶段 | 状态 | 证据 |
|---|---|---|
| Phase A 仓库修复 | ✅ 已落盘（未 commit） | `scripts/fig_note_policy.py`、`fig_layout_geom.py`、`figspec_long.py`、`figspec_recap.py`、`render_figures.py`、`check_visual_diversity.py`、`refine_stage.py`、`references/phase-1.7-semantic-pass.md`、`references/refine-stage.md`；新增测试 4 个 |
| Phase B 产物重出 | ✅ 已重出 + 全套门禁 PASS + Edge 截图验收 | 交付物：`G:\study\2026-12-26_三胖_全店布局\output\三胖_全店布局_cleaned.md`（147,631 B）/ `_final.html`（198,098 B）/ `_recap.html`（61,494 B）；备份 `tmp/_bak_v56_output/`；报告 `tmp/v57_build_report.md`（门禁失败数 0） |
| Phase C 收口 | ✅ | handoff §AF、`tmp/_v57_run_state.md`、`tmp/S5_必读清单_v57.md` |

### 8.2 本轮 Phase B 追加的仓库修改（均未 commit）
- `scripts/figspec_long.py`：`fallback_item` 停用 `slice_three` 硬切（凑不够标点分句直接退叙事块）；兜底 `insight = relation`（不再写「这一组要点…速览」套话）；`split_clauses` 过滤 `FILLER_CLAUSES`（例如/比如/同时/因此…）。
- `scripts/render_figures.py`：`svg_mechanism` 跨节点边改 Q 弧线 + 边标签分层错开（修复 V20 首跑判红的 rc-05「约束 × 需要研究」重叠）。
- `references/refine-stage.md` §8.3：补 S5「必读清单」硬约束（全篇首段 / 每章 H2 导语 / 每个 S2 新增小标题首段 / S1 改词所在句）。
- 新增测试：`tests/test_figspec_fallback.py`（4 例）、`tests/test_mechanism_layout.py`（1 例）。

### 8.3 目标验收
| 判据 | 结果 |
|---|---|
| G-1 caption/insight 命中禁用话术 = 0 | ✅ 两份 spec 与最终 HTML 均 0（`fig_note_policy.note_problems`=[]）；可见 caption 长文 3 条、recap 1 条（单位/时间读者注）；全文「口径」仅 CSS 注释 2 处 + 正文表 1 处 |
| G-2 V20 版式门禁 PASS + Edge 截图确认 | ✅ V20：final 16 图 OK / recap 8 图 OK；Edge 截图：首段/图 1/lf-11、recap rc-01 4 框单行流程、rc-05 关系机制无重叠 |
| G-3 时间线数据合法 | ✅ 生成器自校验拒收不合规时间线 ⇒ v57 长文无时间线图元（lf-01 改族叙事块）；时间线自适应由 `tests/test_timeline_layout.py` 覆盖 |
| G-4 首段成句通顺 + S5 必读清单 | ✅ `clean_v57.md` L11 改为「我们的判断标准是：过去一年同时运营的这 200 个品牌中，约 70% 实现了增长。…」；`tmp/S5_必读清单_v57.md`：全篇首段 + 18 章 H2 导语 + 43 个 S2 实际落地小标题首段 + 2 处 S1 改词句逐条列读 |
| G-5 用户点名反例固化 + 生成器收编 | ✅ Phase A 已固化（`tests/test_fig_note_policy.py` 等）；生成器已迁入 `scripts/figspec_long.py` / `figspec_recap.py` 并额外补回归测试 5 例 |
| 全套门禁 PASS | ✅ `v57_build_report.md` 门禁失败数 0：G20–G22（clean+fig）PASS、verify_all rc=0、verify_html PASS、long_paragraphs 956/超 0、html_anchors PASS（断链 0，id 158）、visual final 16/16（V19/V20 OK）、visual recap 8/8（V19/V20 OK）、summary_schema S1–S6 PASS、check_recap R1–R13 PASS、recap_quote_guard md/html 6 quote 0 issue、regression_test 2 pass 0 fail |
| 测试全绿 | ✅ 新增/相关 8 文件 56 passed；figure/recap/visual 17 文件 220 passed（Phase A 全量 346 由用户侧确认） |
| 未 commit | ✅ 仓库改动均未入库（等用户逐文件点名，禁 `git add -A`/`git add .`） |

### 8.4 偏差与遗留
- v57 长文 spec 无时间线图元（LLM 产出多次不满足「逐字 + ≤8 字 + 非整句」被自校验拒收，按 P0-2「换族」处理）；叙事块 4 个（lf-01/lf-11/lf-13 兜底 + lf-16 LLM）。
- `tmp/_v57_patch_specs.py` 对 rc-01 流程、rc-05 关系机制、lf-02 流程、lf-11/lf-13 引文与 4 个长文兜底图元的措辞做确定性修补（未重新调 LLM）。
- `group_headings_report.md` 的 17 个首组标题未在 clean_v57 落地为独立小标题（沿用原编号标题），已在 `S5_必读清单_v57.md` 注明。
- 未做：commit/push、5 部署点同步（Phase A/B 改动未同步）、ASR 重跑、「1.4 万元/65.4 万元 vs 万人」口径裁决、S5 清单摘录之外的逐段通读（沿用 `semantic_review_2026-12-27.md` 12 条可选/待回听）。
- 复现脚本：`tmp/_v57_prep.py` → 生成器（见 `tmp/logs/v57_longfig.log`、`v57_recap.log`）→ `tmp/_v57_patch_specs.py` → `tmp/_v57_build.py` → `tmp/_v57_audit.py`；S5 清单由 `tmp/_v57_s5_extract.py` 生成。

### 8.5 入库与同步状态更新（2026-12-27，待定事项收口）
- 剩余未入库改动已按用户「全部按推荐方案执行」分三组逐文件提交：`90cffc6`（notes 23 文件）、`a70d89a`（figures/recap 20 文件）、`9ab0c74`（docs/evidence 2 文件）；连同 `f5e39bc` 共 **ahead 4**（`git status -sb` 盘上回读）。
- 全量测试 `python -m pytest tests/` → **1055 passed**（提交前工作区）；5 部署点 `sync_v58.py` → 均 `copied=0 total_src=188 dst_files=188 mismatch=none`；mcode 部署点定向 4 文件 **60 passed**。
- push 未成功：本机代理 TLS 握手失败（`git push` 3 次 exit 128）；恢复后执行 `git push origin main`。详见 handoff §AJ。

### 8.6 v57 遗留项「1.4 万元/65.4 万元 vs 万人」口径裁决（2026-12-27）
- 证据：`tmp\part2_transcript_raw.md` 00:40:46–00:40:54「65.4 万 / 66.8 万 / S 干了 0.4 万 / 剩下的流量 65.4 万」+ `tmp\ai_note\frame_text.txt` L93–94「最多承接 1.4 万人（约 2%）」「接住其余 65.4 万人」⇒ 单位应为「万人」。
- 改动：`_v57_unitfix.py`（备份 `tmp\_bak_v57_before_unitfix\`）修正 clean_v57 5.1.7 标题（「人群承接与转化规模」）与三段、5.1.8 一句，及 `recap_v57.md`「1.4万元收入」句；残留 `65.4 万元/1.4 万元` 仅剩 L901 合法金额句。
- 重出：`python tmp\_v57_build.py` exit 0、**gate_fail=0**（18 步全 rc=0）；新产物 cleaned 147,734 B / final 198,225 B / recap 61,563 B；`tmp\v57_build_report.md` 门禁失败 0。
- 遗留：clean_v57 另有多处「66.8 万元 / 515 万元的人群资产」疑似单位问题（L216–L284 等），未在本轮范围内，待另行裁决；push 仍因代理 TLS 失败待重试。详见 handoff §AK。

### 8.7 v5.9 单位保真流程 + 三胖稿单位簇修正（2026-12-27）
- 用户要求「复查可疑问题，最重要是改进 skill 的流程，不能仅仅修改一篇笔记」。
- skill 侧新增 `scripts/unit_fidelity_audit.py` + `G24_UNIT_FIDELITY`（`check_quality_gates.py` / `verify_all.py`）+ `tests/test_unit_fidelity_audit.py`（12 用例）+ 文档（`SKILL.md` v5.9、`references/qa-gates.md`、`references/refine-stage.md`）；全量 `pytest tests/` **1067 passed**；5 部署点 `sync_v58.py` 各 copied=7、`total_src=190 dst_files=190 mismatch=none`。
- 三胖稿：`_v57_unitfix2.py` 把「人群资产/人群资产目标/月度表」语境 万元→万人（15 正则 + 6 表行 + 12 组句 + L1903）；同步更新 `longfig_spec_v57.json` lf-02 source/label；审计修前 high=4（170/2788/66/66.8 万元）→ 修后 **high=0 / medium=54**；`_v57_build.py` exit 0、**gate_fail=0**、G24 PASS，产物 147,734 B / 198,225 B / 61,563 B。
- 仓库 7 文件未提交（等逐文件点名）；push 仍因代理 TLS 失败待重试。详见 handoff §AL。

### 8.8 push 恢复 + v57 遗留项续做（2026-12-27）
- push：默认代理下仍 exit 128（schannel 握手失败）；经代理 curl 200 但耗 13s。改 `git -c http.version=HTTP/1.1 -c http.lowSpeedLimit=0 -c http.lowSpeedTime=999 push origin main` → 成功（`0e33cd1..9ab0c74`）；`git status -sb` 盘上回读 = `## main...origin/main`。
- 7 个 v5.9 文件已按用户逐文件点名提交：`5c681d9`（7 files changed, 489 insertions, 10 deletions；相关测试 28 passed）；push 因本机代理当前不可用（curl 全端口 000）待重试，`git status -sb` 回读 = `## main...origin/main [ahead 1]`。
- v57 遗留项：S5 全篇逐段通读已完成（只读子任务读全 1,926 行），报告 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_full_read_v57.md`（27,276 B / 151 行）：必须修 26 / 建议修 26 / 待回听·待裁决 61；关键项含 L245–L250 月度表合计 442.7≠515 万人、L198/L200「90 年」疑 90 天、L1538 爆发系数算式矛盾、L903–L913 ASR 乱码簇、SAB/SAP/SAT 写法不统一；均未改正文。抽查 L268 65.8 万元为合法金额语境（原转写 00:34:28）。ASR 重跑、12 条待回听、medium 54 逐条确认仍未做。详见 handoff §AM。

### 8.9 push 重试失败 + S5 113 条落地（2026-12-27 晚）
- push 首次重试 exit 128（7897 监听但代理上游与直连均 000/exit 35）；收尾同命令重试成功 `9ab0c74..5c681d9`，`git status -sb` 回读 = `## main...origin/main`。
- `_v57_s5fix.py`（备份 `_bak_v57_before_s5fix`，行号保持 1926 行）+ `_v57_s5sync_spec.py`：必须修 22/26 组、建议修 26/26、待回听定稿 17 条；L1781 经原转写核实保留。
- `_v57_build.py` gate_fail=0；产物 146,688 / 196,876 / 61,600 B；unit_fidelity_audit high=0 / medium=52；待回听清单 `tmp\S5_pending_v57.md`。详见 handoff §AN。

### 8.10 S5 剩余项原音频回听闭环（2026-12-27 第二轮）
- 切 42 段音频 + `connector__matrix__audios_understand` 回听；`_v57_s5fix2.py` + `_v57_s5patch3/4.py`（备份 `_bak_v57_before_s5fix2`，行号 1926 行）。
- 必须修 26/26、建议修 26/26、待回听 61/61 全部处理；纠正第一轮 14 万→1.4 万的误改（音频率 66.8 万×19.7%≈14 万）；L1781 原话保留。
- `_v57_build.py` gate_fail=0（cleaned 146,716 B / final 196,808 B / recap 61,588 B）；unit_fidelity_audit high=0 / medium=53；闭环记录 `tmp\S5_pending_v57.md`。详见 handoff §AO。

### 8.11 medium=53 逐条复核闭环（2026-12-27 第三轮）
- 4 处修正（L223 565→515 万、L227“一万”不补单位、删 L577 混合口径残留行、L1048 35 万个流量算式）+ 48 token 经源/音频确认 --keep 豁免；`unit_fidelity_audit` high=0 / medium=0。
- `_v57_build.py` gate_fail=0（cleaned 146,553 B / final 196,637 B / recap 61,588 B）；复核表 `tmp\unit_review_v57.md`、keep 清单 `tmp\unit_keep_v57.txt`、终版报告 `tmp\unit_report_v57_final.md`。详见 handoff §AP。

### 8.12 遗留口径确认（2026-12-27 晚）
- 回听核查（音频 e1–e4、f2）：c06b 周边只念出 9 月 66.8 万、10 月 147.9 万及“这里”97/66/65 万五项并称合计 515 万，未念其他月份/阶段人数，无 72.3 万相近数字；e3 的“8 月 5.5 / 9 月 10.8”是销售占比百分数不是人数（f2 证实“每个月的销售占比 5.5%”，折算 515 万×5.5%≈28.3 万）。72.3 万差额无音频来源，维持双口径并列 + 待作者核对原 PPT；二选一裁决清单（含 e1–e4/f1–f2 回听证据、折算核验与方案 A/B 落稿动作）已写入 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_pending_v57.md`「待作者二选一裁决清单」节，未改 clean。
- 复核 §AP / §8.11 与 clean L243–L256：唯一待作者裁决项为月度表合计 442.7 万 vs 口播 515 万（差额 72.3 万，音频未解释）；表已并列双口径并注明待核，正文 515 万目标保留，分项未改。其余（L256 10 月 147 万、L1781 原话保留、S5 113 条、medium 53）均已闭环。详见 handoff §AQ。

### 8.13 semantic_review 12 条回听闭环（2026-12-28）
- 背景：§8.4 / §8.8 遗留的最后未闭环项「`semantic_review_2026-12-27.md` 12 条可选润色/待回听」（S5 全篇通读明确排除此 12 条）；月度表 442.7 vs 515 仍待作者裁决，未动。
- 第 5 轮原音频回听（g1–g9、h1–h4、i1 共 14 段）确认全部 12 条：改稿 10 条 19 处 + L98/L100 重复段去重（行数保持 1,926）；关键定稿：L54 量/单店、天猫单店/渠道；L60–L64 访客/客单价/转化率、接受下滑；L70 运营体系/不借助；L76「健康的」+ 下滑 41%；L106 目前是不太可能的；L139 童鞋/童装/婴儿湿巾；L194/L196 用 217 万÷2,190=9.78%；L1642–L1644 算式链（1.5%/11%→7.3→6.3→3.15→315%）；L1652/1656/1659 坑产/淘客/达播/虚胖/没有用/品类里砸钱；L1674 上半场/下半场。
- 未决（不影响门禁）：L76「9.10%」三次听读分歧（9.1/70.4/7.4）保留原值待作者核原 PPT；442.7 vs 515 裁决项维持双口径并列。
- 验证：`tmp\_v57_build.py` gate_fail=0（18 步 rc=0、G20–G24 PASS；产物 cleaned 146,270 B / final 196,354 B / recap 61,588 B）；unit_fidelity_audit（--keep 48）high=0 / medium=0（`tmp\unit_report_v57_s5sem.md`）。详见 handoff §AR、`tmp\S5_sem12_v57.md`。

### 8.14 裁决方案 A 落稿：月度表口径定稿 442.7 万人（2026-12-28）
- 裁决：作者勾选方案 A（定稿 442.7 万，口播 515 万按口误）；作者未提供 L216 新换算依据。
- 改动：`_v57_planA_patch.py`（备份 `_bak_v57_before_planA`）；clean 12 行：L216/218/223/225×2/233/237/262/1849 的 515 万→442.7 万，L250 合计「442.7 万人」并删双口径括注，L252 改单一口径，L227 257 万×2→221.35 万×2，L1903→人群资产442.7万人；`longfig_spec_v57.json` lf-02 3 处同改；行数保持 1,926（121,207 B）。
- 验证：`_v57_build.py` 门禁失败数 0；产物 cleaned 146,205 / final 196,289 / recap 61,588 B；unit_fidelity_audit --keep high=0 / medium=0（token=466，`tmp\unit_report_v57_planA.md`）。
- 遗留：L216 换算比例依据待作者补；L76「9.10%」保留待核原 PPT。详见 handoff §AS、`G:\study\2026-12-26_三胖_全店布局\tmp\S5_decision_AB_v57.md`。

### 8.15 recap 三层样式分层 + 重复强调清理（2026-12-28，第一步）
- 背景：recap 的 6 个 module 固定带「图下结论 + 原文引述 + 洞察」三件套（20 个强调块 / 820 字符，占正文 56%），且 `.fig-insight`、`blockquote.q`、`blockquote.ins` 同为「左色条 + 浅底」卡片，无视觉层级。
- 仓库改动：`scripts/markdown_to_html.py` RECAP_CSS 三层样式（明暗双主题）：L1 `blockquote.ins` 保留金色卡片 + 「洞察」小标；L2 `blockquote.q` 去底色/圆角，改灰字小号 + 2px 灰左边线 + 「原文」标；L3 `body.recap .fig-insight` 去边框底色改 `.88em` 灰字；`h3.module` 去左侧色条改底部细线。`scripts/check_visual_diversity.py` V15 增加 `recap` 参数：recap 模式下允许图下结论留空（结论由节级 `blockquote.ins` 承担），量化图图注口径仍强制；`tests/test_figure_depth_gates.py` 新增 2 个用例。
- 产物改动（备份 `G:\study\2026-12-26_三胖_全店布局\tmp\_bak_v57_before_recap_tier\`）：`tmp/recap_spec_v57.json` 8 条与模块洞察/引述/正文重复的 `insight` 全部置空（HTML 中 `fig-insight` 8→0）；`tmp/recap_v57.md` 删除 4 处与引述/图元重复的分句（转化率 3.5% 重复、渠道无天然优劣、需求覆盖度、第三张地图）。
- 验证（盘上回读）：`python tmp\_v57_build.py` gate_fail=0（18 步 rc=0）；recap HTML 60,833 B；正文可读文本 p 406 字 39%、blockquote.q 242 字 24%（已降级为灰字原文锚点）、blockquote.ins 200 字 19%（唯一高亮）、fig-insight 0；`recap_report_v57.md` R1–R13 PASS（R12 6/6 quote、R13 6 quotes pass）；pytest 1069 passed。
- 未做：生成器 prompt 与新密度门禁 R14/R15（方案第二步）；Edge 截图肉眼验收未做。详见 handoff §AT。

### 8.16 recap 生成器去套话 + R14/R15 门禁 + Edge 肉眼验收（2026-12-28，方案第二步）
- 阈值标定：改前真实 recap 强调密度 **60.4%**（含引述 ~ 图下结论 seq=0.98 / jac=0.90 逐字复读）、改后 **48.0%**（最高 seq=0.33 / jac=0.09）⇒ 密度上限 **55%**、重复阈值 **seq ≥ 0.75 或 bigram Jaccard ≥ 0.60**；常量集中在 `scripts/recap_density_gate.py` 顶部，改口径须重新标定。
- 生成器去套话：新增 `scripts/recap_style_policy.py`（套话单一策略：字面串 + 正则模板）；`scripts/figspec_recap.py` 的 `MOD_PROMPT` 加禁用清单与「洞察必须是新判断、不得复述摘要或引述」两条；洞察兜底改**空**、摘要兜底改**内容型**（`first_concrete_sentence` 取原文首句带事实句），空洞察不落占位块。
- 门禁：`scripts/check_recap.py` 接入 **R14 强调密度**（强调块 ≤ 55%；强调+叙述总字数 < 400 ⇒ SKIPPED 小样本保护）与 **R15 重复度**（同 module / 跨 module 强调块两两 + 强调块 vs 叙述段不得字符级近重复）⇒ **R1–R15**；`check_summary_schema.py` 的 S5 联动自动传导。
- 测试：新增 `tests/test_recap_density_gates.py`（10 例）+ `tests/test_recap_generator_style.py`（6 例）；九段夹具「节级洞察 = 图下结论」逐字重复（真实重复形态）⇒ 改夹具文案而非放宽门禁。收尾补修「LLM 失败兜底仍写结构性占位「本节要点：<标题>」」（⇒ 兜底优先用原文内容句，`figspec_recap.py:296-298`）。全量 `pytest tests/` = **1085 passed / 0 failed**（82.53 s，8 warnings 为既有 gbk 解码告警）。
- 文档与部署：`references/qa-gates.md`（Phase 4「13 项」→「15 项」）、`references/recap-spec.md`（R 表补 R14/R15）、`references/规约清单.md`（83/84 条 + 详细定义）、`SKILL.md`（5.9.0 → **5.10.0**，脚本表 + 门禁计数）；五部署点 `sync_v58.py` 同步后全部 `mismatch=none`（收尾重跑：4 点各 `copied=2` = 最后一处修复 + 新测试文件，C-claude 已同源；SRC 194 文件）。
- Edge 验收：`file://` 被浏览器扩展禁止 ⇒ 本机 http.server 托管**同一份** 60,833 B 成品；明色 ins 金色卡片 +「洞察」标、q 灰字左边线 +「原文」标、h3.module 底部细线；暗色 body `rgb(16,22,31)`、ins 底 `rgb(32,29,19)` + 金字 `rgb(217,180,90)` ⇒ **通过**。遗留：暗色下**图元卡片仍白底**（`references/recap-spec.md` §6 已记录的已知限制，本步未修）。
- 详见 handoff §AU。


