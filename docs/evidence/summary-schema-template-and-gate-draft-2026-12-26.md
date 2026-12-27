# 总结+图示 schema 模板与结构门禁草案（基于 P5 §9.6 录音笔分享结构）

> 状态：**草案 · 仅文档**。未修改 `scripts/**`、`tests/**`、`references/**` 任何文件，未 `git add`/`commit`；未触碰 P6/P7/P8 未授权阶段；未改 `G:\` 下交付物。
> 日期：2026-12-26
> 依据：`docs/evidence/p5-dynamic-capture-2026-12-26.md` §9.6（九段结构）、§9.9（借鉴结论 1/3）；`handoff-2026-12-25-ai-recorder-v5.md` 第十二段 · R1–R6。
> 样本：`.tmp_probe/share_frame.html`（24,811 B / 22,973 字符，实测 31 个去重 class；未入库）。

---

## 1. 目标与边界

把 §9.6 的九段 schema（**分类标签 → 标题 → 总述 → 流程图 → 编号分节要点 → 指标卡 → 判定分支 → 洞察 → 收束**）落成两件交付物：

1. **模板**：可复制进 long-doc-processor recap 流水线的源 Markdown 骨架 + `--spec` 图元契约 JSON 片段（§3）。
2. **结构门禁草案**：新增 S1–S6 规则（§4），默认不启用、显式开关开启（旧 recap 零回归），并与既有 R1–R12 / V1–V18 联动。

**不做什么**：不新增版式 class、不加图元族、不修改现有检查和渲染器、不启动 P7 人工盲评。所需代码改动全部列在 §5 实施清单，待授权。

---

## 2. 九段 schema → 现有承运件映射（实测）

实测依据：`scripts/check_recap.py`（R1–R12）、`scripts/render_figures.py`（`FIG_TYPES` 24 族、`REQUIRED_DATA`、`BUILDERS`、最小规模门槛）、`scripts/markdown_to_html.py`（recap 分支 class）、`references/recap-spec.md`、`references/figure-contract.md`。

| # | §9.6 段 | 样本实测（`share_frame.html`） | long-doc-processor 现有承载 | 复用 / 缺口 |
|---|---|---|---|---|
| 1 | 分类标签 | `<span class="eyebrow">运营复盘</span>` | recap **kicker**（首行 `> 文字`，R6 骨架五件之一） | 复用；不新增 `eyebrow` 类，kicker 文案即分类标签（建议 ≤8 字） |
| 2 | 标题 | `<h1>低价引流计划搭建：三步落地与测试标准</h1>` | 唯一 **H1**（`.hero-title`，R6） | 复用 |
| 3 | 总述 | `<p class="lede">…先……再……按……决定去留。</p>` | H1 后首段 **lede**（`.lede`，R6） | 复用；建议 ≤120 字、只给路径不铺背景 |
| 4 | 流程图 | `<figure class="flow">` `.flow-row` + `.flow-node`×4（`num` 01–04 / `name` / `desc`）+ `.flow-arrow` | 图元族 **「流程」**（`FIG_TYPES` 有「流程」「步骤卡」「闭环流程」；`REQUIRED_DATA["流程"]=("steps",)`；最小规模 ≥3 步） | 复用；模板走 `--spec` 显式契约（字段 `labels`/`sources`/`relation`/`caption`/`insight`/`anchor`，见 §3.2）。自动发现无法保证 num/name/desc 语义 |
| 5 | 编号分节要点 | `<h2><span class="num">1</span>…</h2>` ×3；`prep-grid[data-grid]` > `prep-item`（`tag` 事前 + `.t` 小标题 + `.d` 描述） | **`###` module**（R6；R12 要求每 module ≥1 逐字 `> [!quote]`；`**关键词**`→`.k`，R7 每 module ≤3） | 复用；样本的 `prep-grid`（事前/事后标签卡）映射为 module 内要点列表或图元族「步骤卡」（≥3 步）/「卡片矩阵」（≥3 卡） |
| 6 | 指标卡 | `<div class="param-grid">` > `.param`（`.k` 每日消耗 / 测试周期 / 保留门槛 + `.v` 5–10 元/天、7 天、CTR ≥ 3%）×3 | 图元族 **「账本铭牌」**（`REQUIRED_DATA["账本铭牌"]=("plaques",)`；numeric 变体；最小规模 ≥3 枚） | 复用；`labels` 里数值必须带口径词（V7/R10 + §17 标签逐字） |
| 7 | 判定分支 | `<figure class="decision">` `.d-box` → `.split-arms` → `.d-branch`，`.col.keep`（点击率 ≥ 3% → 保留计划）/ `.col.stop`（点击率偏低 → 直接关闭） | 图元族 **「分支卡」**（`FIG_TYPES` 有，`REQUIRED_DATA["分支卡"]=("cards",)`；最小规模 ≥2 卡；v4.33 对标录音笔 recap 新增） | 有族可用；**契约缺口**：`figure-contract.md` §2 的 12 族表未单列「分支卡」（最近的是「对比/对照」「多栏裁定」）；且 `分支卡` 是否属契约 12 族需后续对齐（见 §5） |
| 8 | 洞察句 | `<div class="insight">这套打法的逻辑是：<b>小额试错、数据说话</b>——…</div>` | `> [!insight]` → `<blockquote class="ins">`（`.ins`；R7 每 module ≤1） | 复用；图元自身的 `insight` 字段亦受 V15 约束（非空 ≤120 字，见 `figure-contract.md` §5） |
| 9 | 收束句 | `<p class="note">每日消耗控制在 5–10 元以内，避免测试期过度投入。</p>`（样本位置在 param-grid 后，非文末） | `> [!note]` → `.dim`（`> [!note]` 语法见 `recap-spec.md`）；或文末收束段落 | 复用；**注意样本顺序**：`note` 在 `insight` 之前，收束由文末 `insight` 承担。规则按「最后一个或倒数第二个顶层块是 insight/note 且非空」判定，不硬性要求 note 在末位 |

**实测缺口清单**
- `markdown_to_html.py` **没有** `eyebrow` / `prep-grid` / `param-grid` / `decision` / `flow` 等样本类名（grep 0 命中；仅有 `.hero-title`/`.lede`/`.chips`/`.part-no`/`.kicker` 等 recap 既有样式）。⇒ 草案走「零新版式」路线：九段全部用 recap 既有骨架 + 现有 24 族图元表达；要逐像素复刻样本版式须新增 class，属后续代码授权。
- `references/figure-contract.md` 顶部标注「L3 层，规格已定、待路线确认后启用」；其 §2 是 12 族名（如「步骤 / 流程」「账本 / 铭牌 / 条款 / 政策」），而 `render_figures.py` 的 `FIG_TYPES` 是 24 族精确名（「流程」「步骤卡」「账本铭牌」「分支卡」…）。`--spec` 的 `family` 必须写**实现精确名**；契约表与实现族名的对齐列为待办，不在草案内擅改。
- 契约 §1 JSON 未列 `data` 字段，但 `render_figures.py` 的 `REQUIRED_DATA` 要求各族具备 `steps`/`plaques`/`cards` 等数据。模板 §3.2 只写契约 §1 已列字段；`data` 的填充路径以渲染器当前实现为准，列为未验证项（本轮不改代码、不跑全链路）。
- 最小规模门槛（实测）：流程 ≥3 步、步骤卡 ≥3 步、账本铭牌 ≥3 枚、分支卡 ≥2 卡、卡片矩阵 ≥3 卡。样本 4 节点 / 3 指标 / 2 分支全部达到门槛。

---

## 3. 模板（可直接复制）

### 3.1 recap 源 Markdown 骨架（流水线输入，满足 R1–R12 + 九段）

```markdown
> 【分类标签：≤8 字，如 运营复盘】

# 【结论性标题：一句话点题，尽量含关键数字】

【一句总述：≤120 字，给路径不给背景。先……再……按……决定去留。】

## PART 01 · 【总路径与要点】

### 【总路径：N 步】
> [!quote]
> 【逐字引用源文的一句，R12 必填】

- **【步骤一】**：【一句说明】
- **【步骤二】**：【一句说明】

<!-- figure: 流程，anchor="### 【总路径：N 步】"，≥3 步，编号+名称+说明 -->

### 【准备与做法】
> [!quote]
> 【逐字引用源文的一句，R12 必填】

- **【要点一】**：【说明，可带 事前/事后 标签】
- **【要点二】**：【说明】

<!-- figure: 步骤卡（可选）或保持纯正文，视内容是否够 ≥3 步 -->

### 【指标与判定】
> [!quote]
> 【逐字引用源文的一句，R12 必填】

<!-- figure: 账本铭牌（numeric），anchor 指向本节，≥3 枚 k/v；数值带口径 -->
<!-- figure: 分支卡，anchor 指向本节，≥2 卡：条件 → 保留 / 关闭 -->

> [!insight]
> 【洞察句：1 句把图与结论连起来；每 module ≤1 条】

> [!note]
> 【收束句：口径提醒或行动收尾（可放文末，也可紧邻指标卡后）】
```

> 写法红线：`> [!quote]` 与所有图元的 `sources`/`labels` 必须逐字来自清洗后正文；原文取不到依据就不出图（宁缺毋滥），改走 §4.3 的 waiver。每 module 至少 1 张图（R9）；单一 `data-visual-type` ≤60%（R2/V4）；recap 零位图零脚本（R1/R5/R8）。

### 3.2 `--spec` 图元契约片段（草案 · 字段取自 `figure-contract.md` §1）

```jsonc
{
  "theme": "default",
  "design_direction": "结论先行、路径用流程、指标用铭牌、去留用分支，全篇矢量零脚本",
  "number_figures": false,
  "figures": [
    {
      "id": "overall-flow",
      "title": "【结论性短标题 ≤24 字】",
      "family": "流程",                      // 实现精确名
      "shape": "【版式一句话 ≥12 字，同族不同图必须换 shape】",
      "relation": "【一句关系/结论，8–120 字，不许标签堆】",
      "labels": ["【节点 01 名称】", "【节点 02 名称】", "【节点 03 名称】"],
      "sources": ["【源文逐字连续子串 1】", "【源文逐字连续子串 2】"],
      "caption": "【口径句：单位 / 时间范围 / 概数 / 无数值】",
      "insight": "【1–2 句提炼 ≤120 字】",
      "anchor": "### 【总路径：N 步】"
    },
    {
      "id": "key-metrics",
      "title": "【指标卡结论标题】",
      "family": "账本铭牌",
      "shape": "【数字铭牌版式描述】",
      "relation": "【指标之间的门槛关系】",
      "labels": ["【每日消耗】", "【测试周期】", "【保留门槛】"],
      "sources": ["【含 5–10 元/天 原句】", "【含 7 天 原句】", "【含 CTR ≥ 3% 原句】"],
      "caption": "【数值口径句】",
      "insight": "【指标与判定的联系】",
      "anchor": "### 【指标与判定】"
    },
    {
      "id": "keep-stop-decision",
      "title": "【去留判定结论标题】",
      "family": "分支卡",
      "shape": "【上线 → 两分支：保留 / 关闭 版式描述】",
      "relation": "【条件 → 去留的关系句】",
      "labels": ["【条件 A 逐字】", "【结果 A 逐字】", "【条件 B 逐字】", "【结果 B 逐字】"],
      "sources": ["【含 达到阈值就保留 原句】", "【含 低了就直接关闭 原句】"],
      "caption": "【周期与阈值口径句】",
      "insight": "【判定逻辑提炼】",
      "anchor": "### 【指标与判定】"
    }
  ]
}
```

> 注：`data` 字段（各族必填：流程=`steps`、账本铭牌=`plaques`、分支卡=`cards`）未在 `figure-contract.md` §1 示例中出现，填充方式待实现确认（§2 缺口）。若原文没有 3 枚以上可逐字溯源的指标，则不出指标卡，按 waiver 处理，**不凑数**。

### 3.3 流水线命令（既有 4 步的总结 schema 用法）

```powershell
python scripts/render_figures.py <recap.md> <recap.with-figures.md> --spec <spec.json> --replace --report <fig-report.md>
python scripts/markdown_to_html.py <recap.with-figures.md> --recap --out <recap.html>
python scripts/check_recap.py <recap.html> --source <cleaned.md> --input-md <recap.md> --report <gate-report.md>
python scripts/check_visual_diversity.py <recap.html> --source <cleaned.md> --recap
# 新门禁（待授权实现后）：python scripts/check_summary_schema.py <recap.html> --source <cleaned.md> --input-md <recap.md>
```

---

## 4. 结构门禁草案（S1–S6）

**接入方式（推荐方案 A，待授权）**：新增独立脚本 `scripts/check_summary_schema.py`，只读 `recap.html` + `cleaned.md` + `recap.md`，输出 markdown 报告与退出码；在 `check_recap.py` 之后执行、不改变 R1–R12 语义，旧 recap 零回归。
备选方案 B：并入 `check_recap.py` 作 R13+，以 `--summary-schema` 开关门控，未传时 SKIPPED（同 R12 的 `--input-md` 惯例）。
**默认关闭**：未传 `--summary-schema` 的旧流水线一律 SKIPPED，避免历史文档回归变红。开启后任一 S 规则 FAIL ⇒ 总结结构整体 FAIL（不因其余规则 PASS 而放行）。

### S1 最低硬门槛（对应 §9.9.3「必须含流程图/指标卡/判定/洞察之一」）

四类结构里**至少命中 1 类**，否则 FAIL：
- **流程图**：≥1 个图元，`data-visual-type` 属 {流程, 步骤卡, 闭环流程} 且步骤数 ≥3；
- **指标卡**：≥1 个图元，`data-visual-type` = 账本铭牌 且铭牌数 ≥3；
- **判定分支**：≥1 个图元，`data-visual-type` = 分支卡 且卡片数 ≥2；
- **洞察**：≥1 个 `blockquote.ins` 非空（或图元 `fig-insight` 非空）。

报告须列出命中哪几类。命中 0 ⇒ FAIL（理由：「九段结构无任何结构图元/洞察」）。

### S2 完整九段（模板目标，严格档）

按 DOM 顺序核对 §9.6 的 9 段，逐段判定 PASS / WAIVED / FAIL：

| 段 | 判定信号（HTML 侧） | 约束 |
|---|---|---|
| 1 分类 | 首个 kicker / `blockquote` 非空 | 1–12 字，不得为空 |
| 2 标题 | 全文唯一 `h1.hero-title` 非空 | 不得为空 |
| 3 总述 | H1 后首段 `p.lede` 非空 | ≤120 字（软上限，超出给 NOTE 不 FAIL；空 ⇒ FAIL） |
| 4 流程图 | 存在 §S1 定义的流程类图元 | ≥3 步 |
| 5 分节要点 | `h3.module` ≥3 个（对应样本编号 1/2/3），每 module 正文非空 | 每 module 有 `blockquote.q`（R12 已管）与要点（列表/段落） |
| 6 指标卡 | 存在 §S1 定义的账本铭牌图元（≥3 枚） | 数值带口径（V15/R10） |
| 7 判定分支 | 存在 §S1 定义的分支卡图元（≥2 卡） | 两分支的判定条件须在 `data-visual-source` 中出现 |
| 8 洞察 | ≥1 个 `blockquote.ins` 非空或图元 `insight` 非空 | R7：每 module ≤1 |
| 9 收束 | 最后一个或倒数第二个顶层块是 `blockquote.ins` / `blockquote.dim`（`> [!note]`）/ 非空收束段 | 非空 |

缺项若无法从原文取到逐字依据，允许用 HTML 注释 waiver 声明：`<!-- schema-waiver: <段名> | <理由> -->`。
- 有 waiver 的缺项 ⇒ 该段 WAIVED（报告注明），不计 FAIL；
- waiver 总数 ≤2，且理由非空（无理由或空理由 ⇒ FAIL）；
- 无 waiver 的缺项 ⇒ FAIL；waiver >2 ⇒ FAIL（防止整篇用 waiver 掏空结构）。

### S3 顺序与归属

只查相对顺序，不锁死绝对位置（样本本身 `note` 在 `insight` 前）：
1. 流程图图元必须在指标卡、判定分支之前出现（DOM 顺序）；
2. 判定分支图元必须在洞察/收束块之前出现；
3. 流程图、指标卡、判定分支三者的 `anchor`（`data-visual-anchor` 或正文锚点）必须指向存在的 `###` module；且不得三项全部挂在同一个 module 上（样本分属总路径节与指标判定节；若全文只有 1 个 `###` module，则 S2「module ≥3」已 FAIL）；
4. 收束块位于 DOM 最后两个顶层块之内。

### S4 图元族不重复（防九段退化为同一图形）

1. 流程图、指标卡、判定分支三者**至少使用 2 个不同 family**（理想为 流程/账本铭牌/分支卡 各 1），全三类同族 ⇒ FAIL；
2. 同族出现多张时 `shape` 两两不同（沿用 `figure-contract.md` §5 自检 4/9 与 V13）；
3. 单一 `data-visual-type` 占比 ≤60%（直接沿用 R2/V4 的结果，不重复计算）。

### S5 逐字溯源联动（不新增宽松口径）

1. S1–S4 全部检查通过的 HTML，必须同时满足 R1–R12 与 `check_visual_diversity.py`（V1–V18）全绿；任一既有门禁 FAIL ⇒ 总结结构整体 FAIL；
2. 图元 `labels` 逐字、`sources` 每段连续逐字（V2/R3、V7/R10、§17）；阈值/数字标签（如「≥ 3%」「5–10 元/天」「7 天」）不得改写、换算或加词；
3. 判定分支的 `keep`/`stop` 两个条件必须能各自映射到 `data-visual-source` 内的逐字片段；
4. 无逐字依据 ⇒ 不出图，按 S2 waiver 或直接缺该段 FAIL（宁缺毋滥，禁止编造数值/分支）。

### S6 报告与退出码

- 报告固定三段：`S1 最低硬门槛`、`S2 九段判定`（逐段 PASS/WAIVED/FAIL + 理由）、`S3–S5 顺序/多样性/联动`；末尾给 `notes`（如 lede 超长 NOTE、waiver 列表）。
- 退出码：全部 PASS/WAIVED ⇒ 0；任一 FAIL ⇒ 非 0；未传 `--summary-schema` ⇒ 0 且报告首行 `summary schema: SKIPPED`。
- 参数复用：`<recap.html> --source <cleaned.md> --input-md <recap.md> [--report <report.md>] [--summary-schema]`。

### 规则与既有门禁的关系

| 草案规则 | 复用的既有能力 | 新增点 |
|---|---|---|
| S1 | `data-visual-type` 解析、figure 计数 | 四类结构至少命中 1 类的门槛 |
| S2 | R6 骨架（kicker/H1/lede/PART/module）、R12 module 与 quote 对齐 | 九段齐备 + waiver 机制 |
| S3 | anchor（`figure-contract.md` `anchor` 字段）、DOM 顺序 | 结构段的相对顺序 |
| S4 | R2/V4 单一类型 ≤60%、V13 shape 一致 | 三类结构不得同族 |
| S5 | R1–R12、V1–V18、R12 逐字溯源 | 无（仅联动强制） |

---

## 5. 后续实施清单（全部待授权，本轮未做）

1. **新增门禁脚本**：`scripts/check_summary_schema.py`（S1–S6），新建文件不改 `check_recap.py`（方案 A）。
2. **新增测试**（先写测试再实现）：`tests/test_check_summary_schema.py`，至少覆盖：
   - 九段完整样本（用本仓库 fixture 造，非第三方 HTML）⇒ PASS 退出码 0；
   - 缺流程图且无 waiver ⇒ FAIL；
   - 缺指标卡但有合法 waiver ⇒ WAIVED、退出码 0；waiver 理由为空 ⇒ FAIL；waiver 3 条 ⇒ FAIL；
   - `labels` 非逐字（改写数字）⇒ 被既有门禁或 S5 拦截；
   - 单一类型 100% ⇒ FAIL；
   - 未传 `--summary-schema` ⇒ SKIPPED、退出码 0（旧 recap 零回归基线）。
3. **文档更新（逐文件点名，用户批准后）**：`references/recap-spec.md`（增补 §「总结 schema 模板」）、`references/figure-contract.md`（§2 族表与 `FIG_TYPES` 对齐，确认「分支卡」归属；补 `data` 字段说明）。并执行 `SKILL.md` 版本与**四部署点同步**（见 handoff §N 纪律）。
4. **流水线接线**：在 recap 流水线文档/脚本里提醒开启 `--summary-schema`（是否默认开启由用户决定）。
5. **P7 效果评估**（仍未授权）：等模板与门禁实现后再评盲评方案，不提前做。

---

## 6. 已验证 / 推断 / 未验证

- **已验证（盘上回读）**：§9.6 九段原文（`p5-dynamic-capture-2026-12-26.md` 176–187 行）；`share_frame.html` 结构（9 节实测，见 §2 表）；`check_recap.py` R1–R12 定义；`render_figures.py` 24 族 `FIG_TYPES` 与 `REQUIRED_DATA`；`markdown_to_html.py` 无样本类名；`figure-contract.md` 12 族表为「规格待启用」状态、字段准则与 14 条自检；`recap-spec.md` recap 骨架语法。
- **推断**：`data` 字段的填充方式（契约示例未列，但 `REQUIRED_DATA` 需要）；分支卡属 `FIG_TYPES` 但未列进契约 12 族表（按两文件实测对照）。
- **未验证 / 未做**：未跑 `render_figures.py --spec` 实则验证 §3.2 模板能否渲染（本轮不改代码、不跑新产物）；未实际生成一份九段 recap HTML；S1–S6 仅有规则文字，未写代码、未跑测试；未做任何 commit。
- **红线遵守**：未 `git add`/`commit`；未改 `scripts/**`、`tests/**`、`references/**`；未读跨项目交接卡；未触碰 P6/P7/P8。
