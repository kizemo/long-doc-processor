# 图元语法（Figure Grammar）· v4.28 P1

> 目标：把「图文并茂」从口号变成**可生成、可校验、可拒绝**的工程契约。
> 上位文档：`references/editorial-grammar.md`（正文语义层 + 图形元数据 5 属性）。
> 本页定义**25 族图元**（8 族基础 + 8 族版式密度 + 8 族结构型 P3 + v5.11 新增 1 族「总览」）的数据契约、渲染实现、自动发现规则、以及每族的**禁用场景与反例**。

---

## 0. 总则

1. **宁缺毋滥**：图元只在「确有表达价值」时生成；匹配不上溯源 ⇒ **不出图**（沿用 v4.20 `NO-FORCE-LOW-QUALITY-IMAGE` 的产品判断）。
2. **零位图**：所有图元是**矢量 / HTML 组件**，不含 `<img>`；recap 产物坚持 0 张位图。
3. **可溯源**：每个图元必须能指回源文的一句原话（`data-visual-source` = 源文**逐字子串**）。
4. **有图注**：每个图元必须有 `<figcaption>`，覆盖率 100%。
5. **多样性**：单一图元类型不得超过全部图元的 **60%**（避免「通篇都是对照图」）。

> 工具：`scripts/render_figures.py`（生成）· `scripts/check_visual_diversity.py`（校验）。

---

## 1. 通用数据契约

每个图元的 **spec**：

```json
{
  "id":        "wang-zhen-timeline",
  "type":      "时间线",
  "title":     "王振的负债时间线",
  "relation":  "29岁自由→2019破产→2024还清",
  "source":    "我29岁财富自由……我是2024年的6月3号还完的",
  "note":      "图注（缺省时用 relation）",
  "anchor":    "## 1.3 时间线",
  "data":      { "…族专属字段…" }
}
```

渲染成：

```html
<figure class="figbox"
        data-visual-id="…"
        data-visual-type="…"
        data-visual-title="…"
        data-visual-relation="…"
        data-visual-source="…">
  …族专属渲染…
  <figcaption class="fig-note">…</figcaption>
</figure>
```

**字段规则**
| 字段 | 规则 |
|---|---|
| `id` | 全局唯一；`slugify` 后仍需唯一（重名自动加 `-2`/`-3`） |
| `type` | 必须取 §2–§9 的 8 族枚举之一 |
| `title` | 图标题（人话，不是字段名） |
| `relation` | **这张图表达什么关系**（不是「这里有个表」） |
| `source` | 源文逐字子串；**匹配不上就丢弃该图** |
| `data` | 族专属契约（见各节） |

---

## 2. 时间线（timeline）

**语义**：同一件事随时间的**变化轨迹**。

```json
"data": {
  "nodes": [
    {"time": "29岁",   "label": "财富自由"},
    {"time": "2019",   "label": "破产，欠债六个多亿"},
    {"time": "2024",   "label": "6月3号还清"}
  ]
}
```

**渲染**：inline SVG 横向轴 + 圆点节点 + 居中标签（`svg_timeline()`）。
**自动发现**：一个自然段里出现 **≥3 个**时间标记（`YYYY年` / `N岁`）⇒ 抽取为节点，节点标签 = 标记到下一个标记之间的文字。
**何时不用**：时间点少于 3 个；时间顺序不重要；只是背景年表而非主线。

> **反例**：把「2018 年成立、2019 年转型、2020 年上市」这种**背景年表**当主线时间线 —— 那是目录信息，不是叙事。

---

## 3. 对照（compare）

**语义**：两个维度 / 两种做法的**并排比较**。

```json
"data": {
  "left":  {"title": "传统做法", "items": ["靠人力巡检", "事后抢修"]},
  "right": {"title": "新做法",   "items": ["机器人自主巡检", "预测性维护"]}
}
```

**渲染**：HTML 两栏卡片（`.fig-two`），每栏一个标题 + 若干条目。
**自动发现**：两列表格 ⇒ 左列 = `left.items`，右列 = `right.items`；两侧各须 **≥2 条**。
**何时不用**：只有一侧；两侧条目数悬殊（3 vs 1）；本质是「列表」而不是「比较」。

> **反例**：把 5 个步骤伪装成「左：现状 / 右：目标」—— 两边不是同类项，比较不成立。

---

## 4. 流程（flow）

**语义**：有**先后次序**的步骤链。

```json
"data": {
  "steps": [
    {"label": "认识到原路走不通", "hint": ""},
    {"label": "砍掉低毛利业务"}
  ]
}
```

**渲染**：inline SVG 横向箭头链（`svg_flow()`），>4 步自动折行。
**自动发现**：有序列表且条目内含箭头（`→` `->` `=>` `⇒` `➜` `➡`）⇒ 按箭头切分为步骤，步骤数须 **≥3**。
**何时不用**：步骤之间没有依赖（那是列表，不是流程）；步骤数 < 3；只是并列清单。

> **反例**：把「四个要点」用箭头串起来 —— 箭头会伪造出原文没有的因果与次序。

---

## 5. 账本铭牌（ledger）

**语义**：一组**数值指标**，数字本身就是主角。

```json
"data": {
  "plaques": [
    {"value": "3.2亿", "label": "A 轮融资", "note": "某某基金领投"},
    {"value": "8.5亿", "label": "B 轮融资", "note": "估值翻三倍"}
  ]
}
```

**渲染**：HTML 指标卡阵列（`.fig-ledger`），大数字 + 小标签 + 备注。
**自动发现**：表格中存在某一列 **≥60% 单元格为数值** ⇒ 该列为铭牌值列，铭牌数须 **≥3**。
**何时不用**：数字没有比较意义（只是编号）；数值单位不统一且无法归一；只有 1–2 个数字。

> **反例**：把「2024 / 2025 / 2026」三个年份做成铭牌 —— 那是时间，不是指标。

---

## 6. 分层架构（layers）

**语义**：自上而下的**层级结构**（每层含若干要素）。

```json
"data": {
  "layers": [
    {"name": "感知层", "items": ["采集温度", "采集振动"]},
    {"name": "决策层", "items": ["异常识别", "风险分级"]}
  ]
}
```

**渲染**：HTML 层条堆叠（`.fig-layers`），左侧色条区分层。
**自动发现**：≥3 列的表格，首列全为 **≤8 字**的短标签 ⇒ 每行一层，其余单元格为该层要素；层数须 **≥3**。
**何时不用**：各行之间不是包含/从属关系；只有 2 层；列名本身就是层（那时是表头不是层）。

> **反例**：把「章节 / 小节 / 段落」三层当架构图 —— 那是目录，不是结构。

---

## 7. 关系机制（mechanism）

**语义**：若干**实体之间的因果 / 作用关系**（带关系标注的图）。

```json
"data": {
  "nodes": [{"id": "a", "label": "降价"}, {"id": "b", "label": "放量"}],
  "edges": [["a", "b", "推高销量"]]
}
```

**渲染**：inline SVG 节点-连线图（`svg_mechanism()`），边上标关系词。
**自动发现**：**不支持自动发现** —— 实体与关系必须由人（LLM）显式给出，走 `--spec`。
**何时不用**：只是流程（用流程族）；只是并列（用分层/对照族）。

> **反例**：把「A 导致 B」画成「A → B → C」但原文只说 A 和 B 有交互 —— 补出来的边是**伪造信息**。

---

## 8. 叙事块（narrative）

**语义**：一段**原话** + 归属 + 编辑者提炼的点。

```json
"data": {
  "quote": "我29岁财富自由……",
  "attribution": "王振",
  "point": "起点比很多人早，终点比很多人狠"
}
```

**渲染**：HTML 引述卡（`.fig-narrative`），金色左边线 + 要点分隔行。
**自动发现**：**不支持自动发现**，走 `--spec`（引述块本身要人挑）。
**何时不用**：没有明确归属；原话只是过渡句；正文已经逐字引用过（重复）。

> **反例**：把编辑者自己的话挂上「——某某说」—— 归属造假是最严重的图元事故。

---

## 9. 交互（interactive）· v4.31 P3 实装（纯 CSS）

交互族**只做纯 CSS 能真做到的事**：折叠、切换、主题。**零 `<script>`、零内联事件**
（`check_recap.py` 的 R5 禁 `<script>`、R8 禁 `onclick=` / `javascript:`）。

| 子类 | 载体 | 契约 |
|---|---|---|
| 折叠（fold） | `details.fig-fold` | 由 recap 骨架的 `<!-- fold -->` 指令生成（见 `recap-spec.md` §2 ⑪）；标题进 `<summary>` |
| 切换（toggle） | `figure.fig-toggle` | `<input type="checkbox">` + `<label for>` + `.tg-on` / `.tg-off` 两态；`:has()` 显隐 |

**切换图元契约**（原始 HTML 块，走既有透传；仍受 5 个 `data-visual-*` 属性 + `<figcaption>` 约束）：

```html
<figure class="fig-toggle" data-visual-id="tg-1" data-visual-type="切换"
        data-visual-title="巡检方式对照" data-visual-relation="传统做法|新做法"
        data-visual-source="靠人力巡检">
  <input type="checkbox" id="tg-1-input">
  <label for="tg-1-input">切换到「新做法」</label>
  <div class="tg-off"><p>靠人力巡检</p></div>
  <div class="tg-on"><p>机器人自主巡检</p></div>
  <figcaption>巡检方式：传统做法 vs 新做法</figcaption>
</figure>
```

**自动发现**：**不支持**（状态型组件必须人挑，走原始 HTML 块）。

**何时不用**：内容本来就短（直接铺开更好）；需要真·计算（试算）或状态机（逐句重放）—— 纯 CSS 做不到，
本轮**明确划线**，若要上须走「放宽 R5 + 脚本白名单审计」的独立提案。

**反例**：用 `onclick="..."` 手搓折叠 —— R8 判红，且违背「单文件自包含」语义。

### 9.1 交互族 JSON 契约（v4.29 P4-2 · 纯 CSS builder）

`render_figures.py` 的 `BUILDERS["交互"]` 已实装（`html_interactive`），走 `--spec` 显式契约：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | string | 是 | 固定 `"交互"` |
| `data.kind` | string | 否（shape 可推导） | 子类：`折叠` / `切换` / `提示`（+ G-48 `标签页` / `翻面` / `清单`）；显式 kind 优先，缺省时由 `shape` 关键词推导；其它值 ⇒ 校验拒绝 |
| `data.summary` | string | 折叠必填 | 折叠标题（进 `<summary>`） |
| `data.items[]` | `{title,text}` 或字符串 | 折叠必填 | 折叠展开后的条目 |
| `data.content` | string | 折叠可选 | 折叠展开后的整段说明（与 `items` 二选一即可） |
| `data.label` | string | 切换必填 | 开关标签文字（`<label for>`） |
| `data.off` | string | 切换必填 | 未勾选态文字 |
| `data.on` | string | 切换必填 | 勾选态文字 |
| `data.tips[]` | `{label,text}` | 提示必填 | 悬停 / 聚焦提示条目 |
| `data.text` | string | 提示可选 | 单条提示正文（与 `label` 配对使用） |

```json
{"id": "inter-1", "type": "交互", "title": "两种巡检方式", "relation": "人工|自动",
 "source": "靠人力巡检", "caption": "单位：次/天",
 "data": {"kind": "切换", "label": "切换到「新做法」", "off": "靠人力巡检", "on": "机器人自主巡检"}}
```

**纯 CSS 机制（零脚本）**：

| 子类 | 机制 | 选择器 |
|---|---|---|
| 折叠 | `<details class="fig-inter-fold">` + `<summary>` | 原生，无 CSS 依赖也能用 |
| 切换 | `<input type="checkbox" class="fig-inter-switch">` + `<label for>` | `.fig-inter-switch:checked ~ .tg-on`（**不用 `:has()`**） |
| 提示 | `<span class="fig-inter-tip" tabindex="0">` + 气泡子元素 | `:hover` / `:focus-within` |

**硬约束**：零 `<script>`、零 `on*=`、零 `javascript:`（`check_recap.py` R5/R8）；基础 CSS 不得出现 `:has()`，
类名不得含 `fig-fold`（长文路径 CSS 契约，见 `tests/test_recap_pipeline.py`）。
打印态：折叠强制展开、两态都显示、提示静态化（`@media print`）；窄屏：气泡改静态展开（`@media (max-width: 560px)`）。

### 9.2 G-48 逐图定制形态（v5.2 L · shape 驱动纯 CSS）

`shape` 的形态说明命中以下关键词时，即使 `data.kind` 缺省也会推导出对应形态（显式 `kind` 优先；
`custom` / 无法推导 ⇒ `validate_spec` 拒绝，不静默降级）：

| 形态关键词 | 变体 | kind | 机制（零脚本、无 `:has()`） | 必需 data |
|---|---|---|---|---|
| 标签页 / 选项卡 / tab | `tabs` | 标签页 | 每组 `radio` + `label` + 面板三元相邻，`.fig-tab-r:checked + .fig-tab-l + .fig-tab-panel` 显隐 | `tabs[]` ≥2 项，每项 `{label,text}` |
| 翻面 / 翻转 / 翻卡 | `flip` | 翻面 | `checkbox` + `label.fig-flip-card` 包正反两面，`:checked + .fig-flip-card` 切换 | `front`、`back` |
| 清单 / 勾选 / 自查 / 核对 | `checklist` | 清单 | 每项 `label` 包 `checkbox` + 文字，`:checked + .fig-check-l` 划线/置灰 | `items[]`（字符串或 `{label,note,checked}`） |
| 手风琴 / 多段折叠 / 折叠 / 展开 | `fold` | 折叠 | 同旧三态 | 同旧三态 |
| 切换 / 开关 | `toggle` | 切换 | 同旧三态 | 同旧三态 |
| 提示 / 气泡 / 悬停 | `hint` | 提示 | 同旧三态 | 同旧三态 |

- 渲染仍走 `html_interactive` / `render_figure`，新增 CSS 全部走 `--ldp-*` token，`body.recap` 走 `--rc-*` 覆盖；
  打印态标签页面板全部展开、翻面正反面都显示，窄屏标签缩小、清单换行。
- **V8 补盲区**：`check_visual_diversity.py` 的 `_extract_claims` 为 `交互` 族抽取 `.fig-inter-t` /
  `.fig-tab-l` / `.fig-check-l` / `.fig-flip-front` / `.fig-flip-back` / `.fig-inter-tip` 直接文本进入逐字校验
  （结构标签「正面 / 反面」不计入内容标签）；`count` 仍为 `None`（不判 V10）。

**族不存在时的行为（v4.29 P4-1）**：`render_figure()` 改为**安全查表**（`BUILDERS.get`）——
族没有 builder ⇒ 返回空串、**不抛 KeyError**、不中断整篇渲染，并在 `--report` 里记 `SKIP_NO_BUILDER`。

---

## 10. 自动发现的判定优先级

`render_figures.py` 扫描 Markdown 时，同一块只出**一个**图元，按此优先级：

```
表格 ──┬─ 存在数值列（≥60% 数值，≥3 行）──▶ 账本铭牌
      ├─ ≥3 列 且 首列全为短标签（≤8 字）──▶ 分层架构
      └─ 恰好 2 列 且 两侧各 ≥2 条 ───────▶ 对照
有序列表 ─┬─ 每条都是「≤8 字且以 层/梯队/层级 收尾」──▶ 分层架构  ← v4.29
          ├─ 每条都含箭头 ─────────────────▶ 流程
          └─ 无箭头（≥3 条）──────────────▶ 步骤卡      ← v4.33
无序列表 ─┬─ 每条都是「标签：说明」（≥3 条）────▶ 情境卡     ← v4.33
          ├─ 每条都是「指标：数值」（≥3 条）────▶ 账本铭牌   ← v4.29
          └─ 纯清单（≥3 条，无标签形态）────────▶ 分支卡     ← v4.29
引用块 ── 非文档首行 ────────────────────▶ 叙事块     ← v4.29
段落 ─┬─ 含「首先/其次/最后」序数推进 ─────▶ 流程       ← v4.29
      ├─ 「A vs B」且两侧各 ≥2 条 ─────────▶ 对照       ← v4.29
      ├─ 「A 与 B 的差别」────────────────▶ 多栏裁定    ← v4.29
      ├─ 「左侧…右侧…」───────────────────▶ 多栏裁定    ← v4.29
      ├─ 含 ①②③ 圈号 ────────────────────▶ 步骤卡      ← v4.29
      └─ 含「**要点**：说明」（≥2 条）───────▶ 情境卡     ← v4.29
```

**两档探测器（v4.29 P2-3）**：

- **基础档**：上表全部判定，恒开。
- **密度补齐档**：仅当基础档产出的图元**不足密度下限**时启用（`--min-figures-per-800-chars`），
  追加三个弱结构判定：无序列表「标签：说明」**≥2 条**、表格 2 行 2 列 → 对照、段落多条「术语：解释」→ 情境卡。
  补齐档**不重复认领**基础档已占用的块，也**不放宽任何校验**（溯源逐字、必填字段、数量下限一律照旧）。

其余一律**不出图**（宁缺毋滥）。全部候选走同一道校验：
① 族契约必填字段齐；② `source` 是源文逐字子串；③ 数量下限（时间线 ≥3 / 对照各 ≥2 / 流程 ≥3 / 铭牌 ≥3 / 层 ≥3）。
任一条不过 ⇒ **丢弃并写进报告**（`--report`）。

配速条 / 并置对比 / 比例柱 / 话术拆解 **只能由显式 `--spec` 契约产出**
（自动发现容易把普通段落误判成图）⇒ 见 §14。多栏裁定、分支卡在 §10 表中列出的**强信号**判定下可自动发现，
其余情形仍走显式契约。

---

## 11. 命令

```bash
# 自动发现：Markdown → 带图元的 Markdown
python scripts/render_figures.py cleaned.md cleaned_fig.md --report tmp/fig_report.md

# 长文密度下限（每 800 字至少 1 个图元；未显式给 --max-figures 时上限自动放宽）
python scripts/render_figures.py cleaned.md cleaned_fig.md --min-figures-per-800-chars 800 --report tmp/fig_report.md

# 关闭密度检查（不设下限）
python scripts/render_figures.py cleaned.md cleaned_fig.md --min-figures-per-800-chars 0

# 用源块替换掉原表格/列表（recap 路线）
python scripts/render_figures.py cleaned.md recap.md --replace --max-figures 20

# 显式契约（关系机制 / 叙事块 / 交互）
python scripts/render_figures.py cleaned.md out.md --spec tmp/figures.json

# 门禁
python scripts/check_visual_diversity.py cleaned_fig.md --source cleaned.md --recap
```

**密度口径**：字数与下限的唯一口径见 §15；报告新增「跳过」与「密度下限」两小节，stdout 在原行之后
另起一行输出密度信息（`[INFO] density: chars=… per=… required=… existing=… generated=… total=… gap=…`）。

**锚点口径（v4.33 修）**：`--spec` 的图元**不依赖 `anchor` 字段**——找不到 `anchor` 时自动回退到
「`source` 逐字子串所在行」；两者都定位不到 ⇒ 该图元**跳过并记入报告**（`SKIP_NO_ANCHOR`），不崩溃。
同一段落里的多个图元互不吞掉（正文默认保留）。

---

## 12. 与既有规约的关系

| 既有规约 | 关系 |
|---|---|
| `NO-FORCE-LOW-QUALITY-IMAGE`（v4.20） | 图元同样「宁缺毋滥」；**匹配不上溯源就不出图** |
| `NO-ESCAPED-INLINE-SVG`（v4.28） | 图元块必须原样透传 ⇒ 依赖 `collect_raw_block()` |
| `NO-SINGLE-LINE-BLOCKQUOTE-CALLOUT`（v4.18） | 叙事块是 `figure`，不是 blockquote，不冲突 |
| v4.26 六重守恒 | 图元**不删正文**（默认保留源块）；`--replace` 模式下**不得**用于需要数值零丢失的长文 |

---

## 13. 必读顺序

1. 本文件
2. `references/editorial-grammar.md`（正文语义层 + 5 属性契约）
3. `scripts/render_figures.py` / `scripts/check_visual_diversity.py`
4. `references/qa-gates.md`「Phase 3 · 图元质量」
5. `optimization-plan-v4.28-2026-12-15.md` §3 方案 B

---

## 14. v4.33 新增 8 族（版式密度）

> 起因（2026-12-18）：用户对比「AI 录音笔 recap」后指出**配图表达力差距大**。
> 取证：参考样本 4 页 / 58 figure / 27 inline SVG / 100% 带 `data-visual-*`，
> 版式类名 `tl-item` `ms-col` `cbar` `pace-bar` `br-card` `para-vs` 等；
> 而 v4.32 只有 8 族基础图元 ⇒ 差距在**图族丰富度 + 版式密度**，不在"有没有图"。

v4.33 新增 8 族，全部为**卡片化 + 语义色 + 高密度**（一次一屏看完，不靠长说明文字）。

| 族 | 版式类 | data 契约（必填） | 最小规模 | 用途 |
|---|---|---|---|---|
| 配速条 | `.fig-pace` | `segments[{value,label,tone}]`（+`reasons[]`） | ≥2 段 | 精力/预算/时间分配，段可带 `tone`（hot/warm） |
| 并置对比 | `.fig-para` | `cards[{label,value,note,tone}]` | ≥2 张 | 2–3 个方案同屏对比，卡间自动插 VS |
| 多栏裁定 | `.fig-ms` | `left/right{tag,items[],verdict{text,tone},new}` | 两侧各 ≥1 条 | 旧法 vs 新法，带结论裁定 |
| 比例柱 | `.fig-cbars` | `bars[{label,value,level}]` | ≥2 根 | 量级对比，`level` 取 low/mid/high 三档高度 |
| 步骤卡 | `.fig-steps` | `steps[{title,detail}]` | ≥3 步 | 编号步骤（自动发现：有序列表无箭头） |
| 话术拆解 | `.fig-rev` | `rows[{said,truth,note}]` | ≥1 行含 said | 原话 → 真实含义 |
| 情境卡 | `.fig-ctx` | `chips[{label,text,highlight}]` | ≥2 张 | 场景条件卡（自动发现：「标签：说明」无序列表） |
| 分支卡 | `.fig-br` | `cards[{title,desc,tag,tone}]` | ≥2 张 | 并列选项 + 判定标签（ok/no） |

**通用规则**（与 §1 一致）：5 个 `data-visual-*` 属性 + 一条图注；`source` 必须是源文**逐字子串**；
`tone` / `level` 取值越界时按默认值降级（不报错）。

**产出方式**：除「步骤卡」「情境卡」外，其余 6 族**必须走显式 `--spec` 契约**：

```json
{"id": "pace-1", "type": "配速条", "title": "预算分配", "relation": "选品/选词/出价",
 "source": "源文逐字子串", "data": {"segments": [{"value": "40%", "label": "选品", "tone": "hot"}]}}
```

**样式落点**：`scripts/markdown_to_html.py` 的 `BASE_CSS` 段（长文与 recap 共用，
新增类不依赖 recap 变量 ⇒ 两种主题下观感一致）。

---

## 15. 长文图元密度下限（v4.29 P2-2）· 门禁侧接口约定

### 15.1 参数语义

| 参数 | 默认 | 语义 |
|---|---|---|
| `--min-figures-per-800-chars N` | 800 | **每 N 个正文字符至少 1 个图元**；`N <= 0` ⇒ 关闭密度检查（`required = 0`） |
| `--max-figures N` | 未显式指定 | 未显式指定 ⇒ 上限自动放宽为 `max(12, 密度下限)`；显式指定 ⇒ 视为**硬上限**，缺口在报告里如实写明 |

下限 = `ceil(正文字数 / N)`。

> 密度缺口 / 上限冲突均为 **report-only**：不进入门禁判定、不改变退出码（v5.4 · P1-3）。

### 15.2 字数口径（唯一来源）

正文字数 = 源 Markdown 的**非空白字符数**，**剔除原始 HTML 行**（含 `<figure>` 块行）与代码围栏内容。
剔除图元行 ⇒ 加图不会抬高字数 ⇒ 下限幂等（重跑不涨门槛）。

**门禁侧必须复用 `render_figures` 的同一口径**，否则密度与图元数不可比：

```python
from scripts import render_figures as rf

chars = rf.count_body_chars(md)         # 正文字数
req = rf.density_requirement(md, 800)   # {"chars", "per_chars", "required", "enabled"}
# required = ceil(chars / per_chars)；enabled = per_chars > 0
```

### 15.3 与门禁 / 退出码的关系（v5.4 · P1-3 定稿）

- 图元数 = 文本中 `<figure ...>` 块数量（与 `render_figures._count_figures` 同口径）。
- **密度下限是 report-only 指标，不是门禁判据**：`render_figures.py` 无论缺口多大都返回退出码 0；
  缺口 / 上限冲突只写进报告的「## 密度下限」段与 stdout 的 `[INFO] density:` 行（带 `report-only` 标记）。
- 显式 `--max-figures N` 是**硬上限**：当 `N < 密度下限` 时**以上限为准**，报告写
  「上限冲突：显式上限 N < 密度下限 R ⇒ 以上限为准（report-only，不判红）」。
- `render_figures.density_verdict()` 给出确定性判定（`status` = `disabled` / `met` /
  `gap_report_only` / `cap_conflict_report_only`，恒带 `report_only=True`、`gap`、`cap_conflict`）。
- 密度**不改变** V1–V6 的任何既有判定；`check_visual_diversity.py` 的 **V7 是「数值一致」**，
  与密度无关 —— 旧版「建议新增一条 V7 做密度」的写法已废弃（v5.4 更正）。
- 门禁侧只需保证「每个 module 有图」（recap 侧 R9）与「图元多样性」（R2），**不得**用密度缺口判红。

### 15.4 `caption` 字段契约（v4.29）

`--spec` 的每个图元可带**可选**字段 `caption`（图注里的阅读提示，例如「单位：万元」「时间：2026 年第三季度」；不得写「口径：」等过程话术；无则留空 `""` ⇒ 隐藏图注）。

- 图注回落链：`caption` → `note` → `relation` → `title`（`caption` 缺省 ⇒ 行为与旧版逐字节一致，向后兼容）。
- 门禁侧可据此加一条检查：**涉及数值 / 口径的图元，其 `caption` 应含口径提示（单位 / 口径 / 时间范围）**。
- 约定：`caption` **只写作者给定的口径**，renderer 不得自动臆造单位。
- 显式写 `"caption": ""` ⇒ 不显示图注（输出空 `<figcaption class="fig-note" hidden>`，V3 仍见标签）。
- **v5.5 · V19**：`caption` 与 `insight` 都不得写**笔记处理过程 / 溯源口吻**（「口径：…」「本图无数值换算」「文字均取自原文」「均为文中数值」「把原文原句拆成可视化结构，便于与上下文对照理解」等）—— 它们只写读者看得懂的内容，没有就留空。
- **v5.7 · V20**：SVG 内 `<text>` 文本 bbox 不得越出 viewBox，同图文本两两不得重叠；时间线文字不得含整句标点（`。？！?!；;`）⇒ 判红（`check_visual_diversity.audit_layout_overflow`；几何估算 `scripts/fig_layout_geom.py`）。时间线 `svg_timeline` 已改为按文本像素宽度自适应画布 + 折行；`validate_spec` 对时间线加 3–6 节点、`time` / `label` 长度与残句收口；`caption` / `insight` 过程话术由 `scripts/fig_note_policy.py` 统一拒收（空 `caption` 合法）。

---

## 16. P3 版式补齐：新增 8 族结构型图元（v4.34 P3）

> 起因：`docs/evidence/gap-matrix.md` 的 G-10~G-27 列了参考样本的 18 种版式类。
> 派工书 `docs/evidence/p3-implementation-spec.md` 把其中 18 项归并为 **8 个新图元族**（避免族爆炸，且每族在样本里都有 ≥2 个实证）。
> 本轮同时交付 **G-04**（图注带口径）与 **G-05**（语义色角色体系）；其余 10 项留后，见 §16.5。

### 16.1 边界：新增族不放宽任何红线

1. **溯源逐字**：`data-visual-source` 必须是源 Markdown 的**逐字连续单行子串**；凑不出 ⇒ 不出图元，绝不为凑密度编造 source。
2. **不伪造关系**：8 族**全部只走显式 `--spec`**，不参与自动发现。`edges` 的反向性、`center`/`spokes` 的从属、`ratio` 的宽窄，都无法从正文安全推导；自动发现只会制造伪造关系。
3. **宁缺毋滥**：数量下限或结构门槛不过 ⇒ **整份 spec 被拒**（`validate_spec()` 返回错误串），不静默丢条。

照旧生效：零位图（R1）、零脚本（R5/R8）、单族占比 ≤60%（V4/R2）、门禁 V1–V11 / R1–R9 全部不变。

**几何比例只写进内联 `style` 属性**（台阶高度、柱高、块宽），不写进正文文本 ⇒ 不触发 V7「数值须在原文出现」。

### 16.2 八族契约

| `data-visual-type` | data 契约（必填 → 可选） | 结构门槛（不过即拒） | builder | CSS 前缀 | 覆盖缺口 |
|---|---|---|---|---|---|
| 阶梯递进 | `steps[]`：每项 `value` → `label` / `note` | ≥3 步（台阶高度/宽度按**序数**递进，不解析数值） | `html_stair` | `.fig-stair` | G-11 |
| 闭环流程 | `nodes[]`：`id` + `label`；`edges[]`：`[a, b, label?]` | ≥2 节点 且 **必须存在反向边对** | `html_loop` | `.fig-loop` | G-12 |
| 汇流机制 | `nodes[]`：`id` + `label`（汇点可带 `tone` = ok/bad）；`edges[]`：`[a, b, label?]` | ≥3 节点 且 **≥2 个来源汇入同一终点** | `html_confluence` | `.fig-conf` | G-13 |
| 辐射拓扑 | `center{label}`；`spokes[]`：`label` → `tag` | center 必须有 label 且 ≥3 个 spoke | `html_hub` | `.fig-hub` | G-14 |
| 卡片矩阵 | `cards[]`：`title` → `icon` / `note` / `tone`(ok\|bad) | ≥3 张 | `html_cards` | `.fig-card` | G-15 |
| 实比柱 | `bars[]`：`value` → `label` / `unit` | ≥2 根 且 **每根 `value` 必须可解析为数字** | `html_rbar` | `.fig-rbar` | G-17 |
| 上下文块 | `blocks[]`：`label` + `kind`(repeat\|new) → `ratio` / `tag` | ≥2 块 且 `kind` 只能是 `repeat`/`new` | `html_context` | `.fig-ctxblock` | G-18 |
| 路径链 | `path[]`：`label` + `kind`(案例\|资源\|节点) | ≥3 段 | `html_path` | `.fig-path` | G-19 |

`type` 字面值即上表首列（写入 `data-visual-type`）；`data` 必填字段见 `scripts/render_figures.py` 的 `REQUIRED_DATA`。

**取值解析**：`parse_figure_number()` 接受阿拉伯数字（`3.2` / `2,800` / `+5%`）与中文数字（`三` / `两百`）；
「两三百万」「几千万」这类**模糊量解析失败** ⇒ 实比柱整份 spec 被拒（真实比例不能靠猜）。
判定规则：中文数字串里出现「几 / 数 / 余 / 若干 / 好几」，或出现**连续两个纯数字字**（`两三`、`三五` ＝ 区间表述）⇒ 判为模糊量。

**结构性图例**：上下文块的 `repeat`/`new` 在图上显示为「重复上下文」/「新增输入」（可用 `tag` 覆盖），
路径链的 `kind` 映射为 `case`/`res`/`node` 三种角色配色（`案例`/`资源`/`节点` 与英文同义）。

> **给门禁写者的一处提醒**：门禁 `_extract_claims` 目前把图元内**相邻兄弟元素无分隔拼接**（`body = "".join(...)`），
> 数字相邻时会拼出原文中不存在的假数值（实测「…ROI 增加 0.2」+「50 元」⇒ `0.250`）⇒ 建议拼接改用 `"\n".join(...)`。
> 本轮新增的 8 族文本节点之间都有非数字文字隔开，未触发该问题。

**示例**：

```json
{"id": "stair-1", "type": "阶梯递进", "title": "授信额度的三档台阶",
 "relation": "300万→600万→1200万",
 "source": "授信从 300万 起步，逐步升到 600万，再到 1200万。",
 "caption": "单位：万元；数值为口述概数",
 "data": {"steps": [{"value": "300万", "label": "起步", "note": "第一档"},
                    {"value": "600万", "label": "第二档"},
                    {"value": "1200万", "label": "第三档"}]}}
```

### 16.3 语义色角色体系（G-05）

**5 个基础角色 × 浅底变体 = 9 个 CSS 变量**（定义在 `scripts/markdown_to_html.py` 的 `BASE_CSS` 段 `:root`）：

| 角色 | 变量 | 浅底 | 语义 |
|---|---|---|---|
| 主强调 | `--fig-accent` | `--fig-accent-soft` | 当前焦点 / 主结论 |
| 次强调 | `--fig-accent-2` | `--fig-accent-2-soft` | 另一条线 / 另一类信息 |
| 正面 | `--fig-ok` | `--fig-ok-soft` | 通过 / 推荐 / 收益 |
| 负面 | `--fig-bad` | `--fig-bad-soft` | 否决 / 风险 / 代价 |
| 中性 | `--fig-muted` | （无） | 辅助信息 / 弱化 |

recap 亮色与暗色两套主题各自覆盖同名变量（`RECAP_CSS` 的 `body.recap` 与
`body.recap:has(.rc-theme-input:checked)`）⇒ 同一份图元在两种主题下都保色。

**每族用到的角色（实测）**：

| 族 | 角色数 | 角色 |
|---|---|---|
| 阶梯递进 | 3 | 主强调 + 次强调 + 中性 |
| 闭环流程 | 4 | 主强调 + 次强调 + 正面 + 中性 |
| 汇流机制 | 5 | 主强调 + 次强调 + 正面 + 负面 + 中性 |
| 辐射拓扑 | 3 | 主强调 + 次强调 + 中性 |
| 卡片矩阵 | 5 | 主强调 + 次强调 + 正面 + 负面 + 中性 |
| 实比柱 | 3 | 主强调 + 次强调 + 中性 |
| 上下文块 | 3 | 主强调 + 次强调 + 中性 |
| 路径链 | 3 | 主强调 + 次强调 + 中性 |

SVG 内的填充色同时写 CSS 类与 SVG 呈现属性（双保险）：CSS `fill` 优先级高于呈现属性 ⇒ 变量生效，
而无 CSS 时仍有回退色。

### 16.4 `caption` 口径约定（G-04）

见 §15.4。P3 补充约定：

- `caption` **只写作者给定的口径**，renderer 不得自动臆造单位。
- 涉及数值 / 口径的族（实比柱、阶梯递进、账本铭牌）应给出 `caption`，内容至少含**单位 / 口径 / 时间范围 / 概数提示**之一。
- 实比柱的 `bars[].unit` 只作用在**数值旁**，`caption` 承担**整体口径**（例：`unit:"亿元"` + `caption:"2026Q3 报价"`）——
  两者是「量纲」与「口径」的不同层，不要互相替代。
- `caption` 不得写处理过程话术（「口径：…」「本图无数值换算」「本图无数值」等，V19 判红）；无可写 ⇒ `"caption": ""` 隐藏图注。

### 16.5 留后缺口（本轮未做）

派工书 §2 给出的理由：**G-21 对话重放 UI 与 G-22/23/24 属记账/表单型版式，与「图示表达力」主线关系较弱；
G-10/G-16/G-20/G-26/G-27 可由既有族变形实现，优先级低于 8 个新族。**

| 缺口 | 版式 | 留后原因 |
|---|---|---|
| G-10 | 竖排里程碑（左年份刻度 + 右金额列） | 可由既有「时间线」变形实现，优先级低于 8 个新族 |
| G-16 | 表格型图元 | 可由既有族变形实现；且表格型图元与正文 Markdown 表格边界易混 |
| G-20 | 角色分工图 | 可由既有族变形实现；与「分层架构」语义相邻 |
| G-21 | 对话重放 UI（手机框 + 聊天气泡） | 记账/表单型，与图示表达力主线关系较弱；另属 P4 交互族授权范围 |
| G-22 | 成本对比图（高/低两档） | 记账/表单型，主线关系较弱；且与「比例柱」「实比柱」语义重复 |
| G-23 | 等宽字体行式账本 | 记账/表单型，主线关系较弱；现有「账本铭牌」已覆盖 |
| G-24 | 来源分行政策账本 | 记账/表单型，主线关系较弱 |
| G-25 | 分组卡组件（两栏分组 + 数字条 + 诉求条） | 可由「卡片矩阵」「多栏裁定」组合实现，优先级低于 8 个新族 |
| G-26 | 滚动横向流程（可横滑条） | 可由既有族变形实现；横滑态在窄屏/打印下的表现尚未验证 |
| G-27 | 面板 / 巡检扫描视图 | 可由既有族变形实现，业务语义专用、通用契约难收敛 |

> 留后不等于放弃：这些版式类在参考样本中各出现 1–2 次，多属「专用版式」而非通用族。
> 若后续正文确有对应结构，应**按 §16.2 的方式新增族**，而不是在既有族里塞参数。

---

## 17. 标签逐字铁律（全族适用 · v4.34 D3）

> 溯源逐字只管住了 `data-visual-source`；**图元里看得见的字**同样是**对原文的断言**，
> 同样必须逐字有据 —— 否则图元就在替原文说话（说错话）。

| 规则 | 说明 |
|---|---|
| **标签逐字** | 可见标签（步骤名 / 层名 / 铭牌名 / 节点名 / 路径节点 / 卡片标题 / 对照左右栏名）必须能在**原文**逐字命中；**同义改写不算**（把「先完成单一动作」写成「明确动作」= 无依据） |
| **无据即不出** | 原文没有对应措辞 ⇒ **不写这个标签**，或**整张图不出**；**宁缺毋滥优先于密度**（见 P2 红线） |
| **归一化比对** | 比对前做标点 / 空白归一化；标签 **≥2 字**才判（1 字标签无信息量，不判） |
| **溯源串完整** | `data-visual-source` 必须是完整片段：长片段（≥40 字符）不得被词内字符截断（`references/recap-spec.md` R11） |

**门禁落点**

| 产物 | 规则 | 工具 |
|---|---|---|
| 长文 / 通用图元 | V8（标签有据）+ V7 / V9 / V10 / V11 | `scripts/check_visual_diversity.py`（图元错误清单，不改正文结论） |
| recap | **R10**（图元保真：V7–V11 零命中）+ **R11**（溯源边界） | `scripts/check_recap.py`（**判红退出码 1**） |

**与「recap 允许改写叙述」的关系**：recap 允许把叙述改写得更短更顺，
但**图元不是叙述** —— 图元是对原文结构的断言（几段、几步、谁到谁、哪个数比哪个数大），
这些断言一旦用词与原文不符，读者就会把图当成原文的原话 ⇒ 判红。

---

## 18. 契约 v2 · shape 形态与主题 token（v5.1 P9 · W1 生成侧）

> §17 管「标签有没有依据」；本节管「**同一条信息能不能讲出不同花样**」与
> 「**颜色从哪来**」。两条都是表达力问题，但都不越红线：形态变体只改**版式**，
> 不改任何可见标签；颜色只走 token 层，不留裸色值。

### 18.1 契约 v2 字段

| 字段 | 写法 | 落点 |
|---|---|---|
| `type` / `family` | 二选一，族名（如 `时间线`） | `data-visual-type` 的「｜」前段 |
| `shape` | **固定「族名｜形态说明」**（全角 `｜`）；只写形态说明时自动补族名前缀 | `data-visual-type` 全文 + `data-visual-design`（尾串） |
| `source` / `sources` | 单串或数组；数组按 `" / "` 连接输出，**每段各自**须逐字出现在原文 | `data-visual-source` |
| `caption` | 图注口径（如「单位：万元」），优先于 `note` | `<figcaption class="fig-note">` |
| `note` | `caption` 缺省时的图注回落项 | 同上（**只出一份**） |
| `insight` | 结论段（深提炼）：**分析性散文**，可改写 | `<div class="fig-insight">` |
| `theme` | 逐图主题预设名 | figure 级 `ldp-theme-*` 作用域 |
| 顶层 `theme` | 整篇主题预设名 | 写入输出 md 的 YAML frontmatter |
| 顶层 `number_figures` | 布尔（默认 false） | 开启后按输出顺序给图元编号 `id="fig-N"` + `data-figure-number="N"` |
| 顶层 `design_direction` | 设计方向文案（≤200 字） | `<meta name="design-direction" content="…">` |

- 图注回落链：`caption` → `note` → `relation` → `title`，**只输出一份**（不重复渲染两段）。
- `insight` 缺省 ⇒ **不渲染** `fig-insight`；新契约图元**必须**提供（V15 门禁）。
- `data-visual-design` 是**额外属性**（不进 `DATA_ATTRS`）：老图元的 5 属性校验不能被撑破；
  老图元的 design 恒为空串 ⇒ V13–V16 只作用于新契约图元。
- `data-visual-type` = `shape` 全文 ⇒ V13 的「type 含 ｜ 且尾串 == design」恒成立。

### 18.2 shape → 版式变体映射

**专属变体**（命中即换 builder，产出**不同结构**）：

| 族 | 形态关键词 → 变体 | 版式差异 |
|---|---|---|
| 时间线 | 刻度 / 比例尺 → `scale` | 等距刻度线 + 下方标签（无节点圆点） |
| 时间线 | 里程碑 → `milestone` | 竖杆 + 菱形旗标，时间移到轴下 |
| 时间线 | 阶段 / 分期 → `stage` | 分段色带，阶段块高度递增 |
| 对照 | 双卡 → `dualcard` | 两张并排大卡 |
| 对照 | 两栏 / 双栏 → `twocol` | 两列有序清单 |
| 对照 | 逐条 / 成对 → `group` | 左右逐条并排成对（行式） |
| 比例柱 / 实比柱 | 横条 / 条形 → `bar` | 横向条，宽度按数值比例 |
| 比例柱 / 实比柱 | 卡 → `card` | 数值卡阵列 |
| 流程 | 编号 / 序号 → `numbered` | 编号方块（**无箭头连线**） |
| 步骤卡 | 编号 / 序号 → `numbered` | 编号行（竖排） |
| 账本铭牌 | 条款 → `clause` / 政策 → `policy` | 逐条列示（左侧色条） |
| 账本铭牌 | 数值 / 数字 → `numeric` | 纯数值大排，标签降为脚注 |
| 关系机制 | 汇 / 汇聚 → `conf` / 环 / 闭环 → `loop` | 复用汇流机制 / 闭环流程版式 |
| 并置对比 / 多栏裁定 | 两栏 → `twocol` / 卡阵 · 矩阵 → `group` | 列式 / 成组版式 |
| 辐射拓扑 | 卡 → `card` | 卡片化辐射版式 |
| 交互 | 标签页 → `tabs` / 翻面 → `flip` / 清单 → `checklist` | 纯 CSS 标签页 / 翻面卡 / 自查清单（G-48，见 §9.2；另 折叠 / 切换 / 提示 关键词 → 旧三态） |

**通用变体层**（专属变体没命中时兜底；**任意族给了 shape 都必须有可观察差异**）：

| 形态关键词 | 变体 | 版式差异 |
|---|---|---|
| 竖排 / 纵向 / 垂直 | `vertical` | 横向排布族改竖排 |
| 横向 / 水平 | `horizontal` | 强制横排 |
| 分组 / 归组 / 成组 | `group` | 各分栏加组标题色条 |
| 强调 / 高亮 / 重点 | `emphasis` | 图元左侧加强调边 |
| 并列 / 并排 / 并行 | `parallel` | 各分栏加并行边条 |
| 递进 / 阶梯 / 渐进 | `ladder` | 分栏逐级右移（阶梯感） |
| 镜像 / 对置 / 对称 | `mirror` | 左右分栏反序 |
| 都没命中 | `custom` | 虚线强调边（仍可观察） |

**落点**：变体以 `fig-v-<变体名>` 包裹图元本体（`data-visual-variant` 同步标注）。
变体只改几何 / 节点顺序 / 强调方式 —— **可见标签仍逐字取自 `data`**（§17 不放宽）。

### 18.3 主题 token

页面所有图元颜色只从 `--ldp-*` 取（`scripts/markdown_to_html.py` 的 `:root`）：

| 变量 | 角色 | default 取值 |
|---|---|---|
| `--ldp-accent` / `--ldp-accent-strong` / `--ldp-accent-soft` | 主强调（深 / 深 / 浅底） | `#1a4480` / `#003070` / `#eef4fb` |
| `--ldp-steel` / `--ldp-steel-soft` / `--ldp-steel-line` | 次强调（深 / 浅底 / 描边） | `#b8860b` / `#fffdf5` / `#e6dcc0` |
| `--ldp-ok` / `--ldp-bad` | 正面 / 负面语义 | `#2e7d4f` / `#c23a2b` |
| `--ldp-tint-a` / `--ldp-tint-b` / `--ldp-tint-g` / `--ldp-tint-r` | 浅底（主 / 次 / 正面 / 负面） | `#eef4fb` / `#f4f8fd` / `#e8f4ec` / `#fbe9e5` |
| `--ldp-tint-n` / `--ldp-tint-w` / `--ldp-tint-w2` | 浅底（中性 / 暖 / 暖 2） | `#f0f4f9` / `#fff6e6` / `#fff8f0` |
| `--ldp-line` / `--ldp-line-soft` / `--ldp-line-strong` | 描边（主 / 弱 / 强） | `#dbe4ef` / `#e6edf5` / `#9fb6d0` |
| `--ldp-line-plaque` / `--ldp-line-accent` | 铭牌 / 强调描边 | `#c9d8ea` / `#d5e3f2` |
| `--ldp-axis` / `--ldp-node-line` | 坐标轴 / 节点描边 | `#c3d0e0` / `#7f9dc4` |
| `--ldp-surface` / `--ldp-surface-2` / `--ldp-grid` | 卡片底 / 图元底 / 网格 | `#ffffff` / `#fbfdff` / `rgba(29,39,51,.045)` |
| `--ldp-text` / `--ldp-text-mid` / `--ldp-text-soft` | 正文 / 次级正文 / 弱正文 | `#222222` / `#2c3e50` / `#43556a` |
| `--ldp-muted` / `--ldp-muted-soft` / `--ldp-faint` | 中性 / 弱中性 / 更弱 | `#5a6b7f` / `#6b7c90` / `#7b8a9b` |
| `--ldp-ink` / `--ldp-on-accent` | 图内正文 / 反白字 | `#333333` / `#ffffff` |
| `--ldp-shadow` | 浮层阴影 | `0 1px 0 rgba(16,24,34,.03), 0 10px 26px rgba(16,24,34,.07)` |

**主题预设**（`THEME_NAMES`）：`default` / `industrial` / `aviation` / `warm`。
- `default` 取值 = 改动前的硬编码值 ⇒ **不传主题时与旧版视觉等价**；
- 主题只改 token 取值，**不改版式**；
- 作用域：整篇 = `body.ldp-theme-<名>`；逐图 = `figure.ldp-theme-<名>`（优先级更高）；
- 主题块只把 `--ldp-*` 映射到 `--fig-*` 语义角色，**`RECAP_CSS` 不动**（recap 明暗两套不受影响）。

**传递链**：契约顶层 `theme` / `design_direction` → `render_figures.py` 写入输出 md 的
YAML frontmatter → `markdown_to_html.py` 读 frontmatter（CLI `--theme` / `--design-direction`
优先）→ 输出 `<meta name="design-direction">` + body 主题类。

### 18.4 门禁落点

| 门禁 | 适用对象 | 规则 |
|---|---|---|
| V13 | 新契约图元（design 非空） | `data-visual-type` 含「｜」且尾串 == `data-visual-design` |
| V14 | 新契约图元 | `relation` 非空、≥8 字、不是图内标签的拼接/复述 |
| V15 | 新契约图元 | 必须有非空 `fig-insight`；量化族图注必须带口径词 |
| V16 | 新契约图元 | figure 块内 `style` / `fill` / `stroke` **不得**有 `#rgb` `#rrggbb` |
| V17 | 全部图元 | 溯源整串逐字优先，否则按 `" / "` 拆段、每段各自逐字 |
| V18 | 编号图元（开启 number_figures） | 文档级六条：编号连续/id-属性一致/不混编/无悬空链接/无悬空「图N」/每图至少被引用一次；无编号图元 SKIPPED；**概览图窄豁免**（`role="overview"` ⇒ 按设计不编号，不算「未编号图元」） |
| V19 | 全部图元 | `caption` / `fig-insight` 不得写笔记处理过程 / 溯源口术（策略单一来源 `scripts/fig_note_policy.py`） |
| V20 | 全部图元 | SVG `<text>` bbox 不越 viewBox、同图文本不重叠（几何估算 `scripts/fig_layout_geom.py`） |
| V21 | 概览图元（`role="overview"`） | 四层 `thesis`/`metrics`/`items`/`path` 齐全、每层元素带 `basis` 且逐字命中原文、数字不漂移、条目数在 `LIMITS` 区间、caption/insight 无过程话术；概览图全文唯一且落在首个 `##` 之前（`scripts/overview_gate.py`） |

老图元（无 shape）**不受 V13–V16 约束**：其 SVG 保留原硬编码色值，输出逐字不变。


### 18.5 逐图主题与图号交叉引用（v5.2 K1/K2 · 生成侧 + 门禁侧）

**K1 逐图主题**：契约 figure 级 `theme` 落成 `figure.ldp-theme-<名>` 类（CSS 已预留
`:is(body.ldp-theme-*, figure.ldp-theme-*)` 作用域，逐图优先级更高）。
- 空串合法（继承整篇）；`default` 合法但不加类（回落到整篇）；非空非 default 必须属于 `THEME_NAMES`
  （`default` / `industrial` / `aviation` / `warm`），否则 `validate_spec` 返回 `unknown theme: <值>`。
- 渲染时未知 theme 忽略（不加类）—— 正常路径已被 `validate_spec` 拦掉。

**K2 图号交叉引用**（默认关闭 · opt-in）：
- 开启方式：CLI `--number-figures`，或契约顶层 `"number_figures": true`。关闭时输出**逐字不变**。
- 开启后：`render_figures.py` 的 `build_output()` 按**输出顺序**给每个成功渲染的图元计数
  （被 `replace` / 丢弃的图不占号），产出 `id="fig-N" data-figure-number="N"`（N 从 1 起）。
- 图号徽标走 CSS：`.figbox[data-figure-number]::before { content: "图" attr(data-figure-number); ... }`
  （放在 CSS 生成，不写进正文文本，避免污染逐字门禁）。
- 正文链接：`markdown_to_html.py` 的 `link_figure_refs()` 仅在页面存在 `data-figure-number` 时生效，
  遍历标签段（跳过 `a`/`code`/`pre`/`script`/`style`/`svg`/`figure` 内部），把「图N」替换为
  `<a class="fig-ref" href="#fig-N">图N</a>`，**只链接已存在的号**；未编号页原样返回。
- 门禁 **V18**（`check_visual_diversity.py` · 文档级，与源文无关 ⇒ 始终生效）：
  - 页面无编号图元 ⇒ SKIPPED（`V18 figure refs: SKIPPED (no numbered figures)`），老产物不炸红；
  - 否则六条：①不得混编（有编号图元时全文档图元都必须编号）；②`id="fig-N"` 与 `data-figure-number`
    成对且一致；③文档序连续 `1..M`；④`href="#fig-N"` 不得悬空；⑤非链接 / 非图元 / 非代码文本里
    的「图N」不得悬空；⑥每个编号图至少被正文引用一次；
  - OK 行格式：`V18 figure refs: OK ({m}/{n} numbered, {k} refs)`；V18 不并入
    `## 图元错误清单（V7–V21）` 报告段，只进门禁 `issues` 与输出行。
- 实测（真实交付物 v438）：13 图 `id="fig-1..13"` + 13 处 `a.fig-ref`，V18 `OK (13/13 numbered, 13 refs)`，
  R1–R12 与 V1–V17 全绿；逐图 theme 未用于该交付物（保持整篇 industrial），K1 由单测覆盖。

---

## 19. 总览（overview）· v5.11 · 头部信息图

### 19.1 定位与落位

「总览」是**全文头部信息图**：一图说完全文的论点、关键指标、要点与路径，放在正文开头，
让读者先拿到全局地图再往下读。

| 字段 | 取值 | 含义 |
|---|---|---|
| `type` | `"总览"` | 族名（`FIG_TYPES` 第 25 族） |
| `role` | `"overview"` | 角色标记；门禁据此切 V21 判定 |
| `placement` | `"head"` | 头部注入：**H1 之后、首个 `##` 之前** |

- **不占图号**：`build_output()` 的头部注入路径**不分配** `id="fig-N"` / `data-figure-number`，
  正文 16 个图元编号零位移（`fig-1..fig-16` 不变）。
- **不参与自动发现**：「总览」只走 `--spec` 契约路线，不从正文表格/列表自动提升。
- **零脚本**：纯内联 SVG + CSS；颜色全部取自 `--ldp-*` token ⇒ **页面一旦提供暗色 token 层即可自适应**
  （**v5.12 起全文页已有暗色层**：`scripts/markdown_to_html.py` 里 `@media (prefers-color-scheme: dark)`
  + `body:not(.recap)` 作用域 ⇒ OS 深色偏好下总览图自动跟随；门禁 **V22** 守住
  「token 齐套 + 硬编码色全覆盖」，见 `references/qa-gates.md` Phase 3 V22）。

### 19.2 四层数据契约

| 层 | 字段 | 条数 | 元素字段 |
|---|---|---|---|
| 论点 | `thesis` | 1 | `text` ≤60 字 + `basis` |
| 指标 | `metrics` | 3–5 | `value` ≤16 字 + `label` ≤8 字 + `basis` |
| 要点 | `items` | 5–8 | `title` ≤10 字 + `text` ≤24 字 + `basis` |
| 路径 | `path` | 3–5 | `label` ≤12 字 + `basis` |

阈值集中在 `scripts/figspec_overview.py` 的 `LIMITS`（**单一来源**），
`scripts/overview_gate.py` 从那里 import —— 改口径只改一处。

### 19.3 basis 溯源层（V21）

「总览」是唯一带 `basis` 层的族：**每层每个元素都必须能落回原文某一句**。

1. `basis` 必填且非空；
2. `basis` 是正文**连续逐字子串**（换行即判漂移）；
3. `basis` 里的数字 token 必须原样出现在该元素可见文字里（`3.5%` 不许写成 `3.5`）；
4. `basis` ≤120 字；
5. 条目数必须落在 19.2 的区间内（少一条、多一条都判红）。

门禁落点：`check_visual_diversity.py` 的 `audit_figures` 内挂 `overview_gate.audit_overview_figure()`；
概览图**唯一性**与**落位（首个 `##` 之前）**由 `audit_overview_placement()` 判定。

### 19.4 示例

```jsonc
{
  "id": "ov-01", "role": "overview", "placement": "head",
  "type": "总览", "shape": "总览｜四层要点卡版式",
  "title": "全文要点总览",
  "relation": "以利润为核心，用人群、货品与价格带联动推动转化和规模增长",
  "caption": "单位：万人、%",          // 只写单位；正文无出处 ⇒ 不写时间窗
  "insight": "增长不能只看规模，必须让客户数、客单价、转化率与利润同步增长。",
  "thesis": { "text": "经营应围绕利润，用人群资产与货品架构持续转化",
              "basis": "用客户数、客单价、转化率和利润同步增长识别真实增长" },
  "metrics": [ { "value": "442.7万人", "label": "人群资产",
                 "basis": "人群资产442.7万人" } ],
  "items":  [ { "title": "利润增长线", "text": "客户、客单、转化与利润同步增长",
                "basis": "用客户数、客单价、转化率和利润同步增长识别真实增长" } ],
  "path":   [ { "label": "核算利润与转化",
                "basis": "复盘客户、转化、客单价与利润，定位下滑原因" } ]
}
```

渲染产物额外带两个属性：`data-visual-role="overview"`、`data-visual-basis`（**可见文字 + basis** 序列化，
供 V21 判数字漂移；不是只给 basis）。

### 19.5 禁用场景与反例

| 反例 | 为什么不行 |
|---|---|
| 图注写「口径：本图数值均取自原文」 | 处理过程话术，V19 / V21 判红；正文无出处就留空或只写单位 |
| `metrics.value` 写「442.7 万」，basis 里是「442.7万人」 | 数字单位漂移，V21 判红 |
| `items[].basis` 跨行拼两句 | 非连续逐字子串，V21 判红 |
| 图注写「时间：2026 年 8 月至 10 月」而正文无此出处 | 造时间窗 ⇒ 溯源红线 |
| 一篇文章放两张总览图 | 概览角色唯一性判红 |
| 把概览图放进正文某个 `##` 之后 | 落位判红（必须在首个 `##` 之前） |

