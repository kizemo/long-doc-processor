# 图元语法（Figure Grammar）· v4.28 P1

> 目标：把「图文并茂」从口号变成**可生成、可校验、可拒绝**的工程契约。
> 上位文档：`references/editorial-grammar.md`（正文语义层 + 图形元数据 5 属性）。
> 本页定义**8 族图元**的数据契约、渲染实现、自动发现规则、以及每族的**禁用场景与反例**。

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

---

## 10. 自动发现的判定优先级

`render_figures.py` 扫描 Markdown 时，同一块只出**一个**图元，按此优先级：

```
表格 ──┬─ 存在数值列（≥60% 数值，≥3 行）──▶ 账本铭牌
      ├─ ≥3 列 且 首列全为短标签（≤8 字）──▶ 分层架构
      └─ 恰好 2 列 且 两侧各 ≥2 条 ───────▶ 对照
有序列表 ─┬─ 每条都含箭头 ─────────────────▶ 流程
          └─ 无箭头（≥3 条）──────────────▶ 步骤卡      ← v4.33
无序列表 ── 每条都是「标签：说明」（≥3 条）──▶ 情境卡     ← v4.33
段落（≥3 个时间标记）───────────────────▶ 时间线
```

其余一律**不出图**（宁缺毋滥）。全部候选走同一道校验：
① 族契约必填字段齐；② `source` 是源文逐字子串；③ 数量下限（时间线 ≥3 / 对照各 ≥2 / 流程 ≥3 / 铭牌 ≥3 / 层 ≥3）。
任一条不过 ⇒ **丢弃并写进报告**（`--report`）。

其余 6 族（配速条 / 并置对比 / 多栏裁定 / 比例柱 / 话术拆解 / 分支卡）**只能由显式 `--spec` 契约产出**
（自动发现容易把普通段落误判成图）⇒ 见 §14。

---

## 11. 命令

```bash
# 自动发现：Markdown → 带图元的 Markdown
python scripts/render_figures.py cleaned.md cleaned_fig.md --report tmp/fig_report.md

# 用源块替换掉原表格/列表（recap 路线）
python scripts/render_figures.py cleaned.md recap.md --replace --max-figures 20

# 显式契约（关系机制 / 叙事块）
python scripts/render_figures.py cleaned.md out.md --spec tmp/figures.json

# 门禁
python scripts/check_visual_diversity.py cleaned_fig.md --source cleaned.md --recap
```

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
