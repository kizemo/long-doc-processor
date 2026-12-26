# P9 · 图示表达力 v5.1 规格 —— 深提炼 + 逐图定制

> 取证来源：`C:\Temp\vt2_frame.html`（磁悬浮装备企业：融资与政策成长账本，19 图）
> 与 `C:\Temp\vt3_frame.html`（机场照明巡检机器人合作洽谈纪要，16 图）。
> 原始数据：`docs/evidence/_vt_deep_raw.json`；人读摘要：`docs/evidence/_vt_deep_summary.txt`。
> 探针：`.tmp_probe/vt_deep_probe.py`（只读，未入库）。
> 本规格 = 2026-12-25 计划 `plan-2026-12-25-ai-recorder-reverse.md` 的 **P9（新增）**，
> 承接 H 段（P3–P8 已收口，P5/P6/P7 待授权）。

---

## 1. 取证结论：对方图示系统的解剖（8 件套）

两篇样本共同的结构（逐条实测）：

| # | 机制 | vt2（磁悬浮） | vt3（机场照明） | 我方现状（`scripts/` 实测） |
|---|---|---|---|---|
| 1 | 每篇一个**设计方向** | `<meta name="design-direction">` **166 字** | 无（该属性可选） | **无** |
| 2 | 每篇一套 **CSS token** | 15 个 | 20 个 | 硬编码色值（`#1a4480` / `#f4f8fd` / `#5a6b7f`…）散在 `markdown_to_html.py` 与 SVG `fill` 里 |
| 3 | **逐图形态说明** | `data-visual-type="族名｜形态说明"` + `data-visual-design`（同文） | `data-visual-type` 只写族名；有 `data-visual-relation` | type 只写族名；**无 design** |
| 4 | **关系/结论句** | `data-visual-relation`（如"价格从十几万一路降到约 3 万"） | 同左，16 图全有 | 多为 `" / ".join(标签)` ⇒ **标签复述，不是关系句** |
| 5 | **溯源串（多片段）** | `"我在他那儿看的那个磁悬浮…/ 成本差不多有一半"` ⇒ **多片段用 ` / ` 连接**，非单段连续子串 | 同左 | 只支持单段连续逐字子串 |
| 6 | **图注 = 口径 + 结论** | 长段，含"（受访者口径）""年份为约数" | 长段，含"量级决定流向" | figcaption 短注（实测 14.3 字） |
| 7 | **逐图定制 CSS** | 19 图 → 12 种类组合（组件复用） | 16 图 → **16 种（100% 唯一）** | 24 族固定类（`fig-*`），同族图长得一样 |
| 8 | **正文引用图号** | 正文出现"图13" | 同左 | 无（图/文脱节） |

### 1.1 对方图元的"深度"来自哪里（不是来自好看）

实测其图元的**信息结构**（以 vt2 #06 双卡对照、#13 政策账本为例）：

```
figure
├─ data-visual-id / title / type(｜形态说明) / design / relation / source
├─ 图形本体：节点标签 + 数值标签（105+ / 200+ / 近20 / 40+ …）
├─ 口径层：单位、时间范围、概数声明（"年份为约数"、"受访者口径"、"约 30%"）
└─ 结论层：一段提炼（"研发、人才、工厂、税收多线政策共同支撑近 10 倍营收增长"）
```

⇒ **可复制的三点**：
1. **形态说明**＝把"用哪种图"写成一句话（"竖排里程碑｜左侧年份刻度加橙点逐轮列金额，红点标出资金紧张阶段"），
   这是**多样性**的来源：同一个族按内容换形态。
2. **口径层**＝数值必须带口径声明 ⇒ 这是"深度"的来源：读者知道这个数能不能信。
3. **结论层**＝图元自带一段提炼 ⇒ 图不只是装饰，是论证的一环。

### 1.2 对方"多样性"的技术真相

- 不是模板库（4 样本 278 种版式类）⇒ **是"逐图定制 CSS"**。
- 可复制性靠 **"族 + 形态说明"** 两个维度：族决定语义骨架，形态说明决定版式变体。
- 主题层（token + design-direction）负责"整篇观感一致"。

---

## 2. 差距清单（G-40 ~ G-48，接续 `gap-matrix.md` 的 G-01~G-35）

| 编号 | 缺口 | 实测依据 | 优先级 |
|---|---|---|---|
| G-40 | **无形态说明通道** | 对方 `type="族名｜形态说明"` + `data-visual-design`；我方 type 只有族名 | P0 |
| G-41 | **无设计方向层** | 对方有 `<meta name="design-direction">`（166 字）；我方无 | P1 |
| G-42 | **无 token 层 / 无正负语义色对** | 对方 15–20 token 含 `--ok/--bad/--tint-g/--tint-r`、次强调 `--steel`；我方硬编码 | P0 |
| G-43 | **图注过浅、无口径位** | 我方 14.3 字；对方"年份为约数""（受访者口径）" | P0 |
| G-44 | **relation 是标签复述** | `render_figures.py` 多处 `" / ".join(...)` | P0 |
| G-45 | **版式类固定** | 24 族固定类；同族图同貌（对方 vt3 16/16 唯一组合） | P1 |
| G-46 | **正文不引用图号** | ✅ 已清零（v5.2 K：`fig-N` 编号 + `a.fig-ref` + V18；v438 实测 13/13 编号、13 引用） | P2 ✅ |
| G-47 | **溯源只支持单段连续子串** | 对方多片段 ` / ` 连接；我方 V2/R3 整串比对 | P0 |
| G-48 | **交互 Demo 不是逐图定制** | ✅ 已清零（v5.2 L：交互族 shape → 标签页 / 翻面 / 清单 三种纯 CSS 定制形态，旧三态也可由 shape 推导；V8 补齐交互族标签抽取；`tests/test_figure_interactive_variants.py`） | P2 ✅ |

---

## 3. 目标架构（四层，按依赖顺序）

```
L0 主题层  token 体系 + 主题预设 + <meta name="design-direction">
L1 形态层  family + shape（形态说明） → builder 变体
L2 深提炼层  caption（口径） + insight（结论） + relation（关系句）
L3 契约层  图元契约 JSON v2（sources[] 片段数组 + shape + theme + insight）
```

### L0 · 主题层（token 契约）

统一到一组 CSS 变量（变量名沿用现有 `--ldp-*` 前缀避免与 recap 的 `--rc-*` 冲突）：

```
--ldp-accent        主强调      --ldp-accent-soft   主强调浅底
--ldp-steel         次强调      --ldp-ok / --ldp-bad 正/负语义色
--ldp-tint-a/b/g/r  四类浅底    --ldp-line / --ldp-line-strong  边线
--ldp-surface / --ldp-surface-2 底面     --ldp-grid  极淡坐标网格
--ldp-text / --ldp-muted / --ldp-shadow
```

- 主题预设 4 套：`industrial`（冷灰蓝底 + 极淡网格 + 工业橙强调）、`aviation`（航空纪要：靛蓝 + 钢蓝次强调）、
  `warm`（暖色商务）、`default`（现行蓝）。
- 主题选择：CLI `--theme <name>`；或图元契约里的 `theme` 字段；缺省 `default`。
- `<meta name="design-direction" content="…">`：有设计方向文本时输出（CLI `--design-direction` 或契约 `design_direction`）。
- SVG 内联颜色**必须**改用 `var(--ldp-*)`（HTML 内联 SVG 支持 CSS 变量）。

### L1 · 形态层（family + shape → 变体）

契约字段 `shape`（形态说明）用关键词映射到 builder 变体；先做 6 族 × 2–3 变体：

| 族 | 变体（形态说明关键词） |
|---|---|
| 时间线 | 横刻度（"刻度/横向"）· 竖排里程碑（"竖排/里程碑"）· 流程时间线（"流程/部署"） |
| 对照 / 对比 | 双卡（"双卡"）· 双栏（"双栏"）· 分组卡（"分组"） |
| 比例 / 柱 / 条 | 柱状（"柱"）· 条形（"条"）· 对比条（"对比条"）· 卡片（"卡片"） |
| 机制 / 关系 | 连线（"连线"）· 汇流（"汇流"）· 辐射（"辐射"）· 闭环（"闭环"） |
| 账本 / 铭牌 | 条款铭牌（"条款"）· 政策账本（"政策"）· 数字铭牌（"数字"） |
| 步骤 / 流程 | 编号步骤（"编号/步骤"）· 流程箭头（"流程箭头"） |

**约束**：变体只能改版式与容器，**不得引入无据标签**（§17 逐字铁律）、**不得改写数据**。

### L2 · 深提炼层（三种"说清楚"）

1. `data-visual-relation`：**一句关系/结论**（≥8 字，≤120 字），**不许**是标签的拼接或标签子集。
2. `<figcaption class="fig-note">`：**口径句**（单位 / 时间范围 / 概数声明 / 明确写"无数值"）。
3. `<div class="fig-insight">`（可选，位于图形与 figcaption 之间）：**结论句**（1–2 句提炼，≤120 字）。

### L3 · 契约层（图元契约 JSON v2）

```jsonc
{
  "theme": "industrial",
  "design_direction": "延续精密工业图鉴风：冷灰蓝底叠极淡坐标网格……",
  "figures": [{
    "id": "venture-timeline",
    "title": "离岗创业四段履历时间线",
    "family": "时间线",
    "shape": "刻度式横向时间线｜橙色年份节点按真实先后排列",
    "relation": "机器人→长租公寓→新能源→养老→回学校，严格先后顺序",
    "labels": ["14年特批离岗创业", "16年长租公寓"],
    "sources": ["14年特批离岗创业", "16年长租公寓"],   // 片段数组，逐段逐字
    "caption": "年份为受访者口述的约数。",
    "insight": "四段跨行经历让他后来判定「每个行业都能做一点，但不至于特别跨行」。"
  }]
}
```

---

## 4. 门禁（S1–S3 同步生效；老图元不受影响）

**迁移原则**：严格规则只对**新契约图元**（`data-visual-design` 非空）生效 ⇒ 老产物不炸红。

| 门禁 | 判红条件（仅新契约图元） |
|---|---|
| **V13 形态说明一致** | type 含"｜"时 `data-visual-design` 必须等于尾串；design 非空而 type 无"｜" ⇒ 红 |
| **V14 关系句质量** | relation 为空 / <8 字 / 是图内标签的拼接或子集 ⇒ 红 |
| **V15 深提炼双段** | 量化族：caption 必须带口径词（单位/时间/约/概数/口径/受访者…）；有 shape 的图元：insight 缺失 ⇒ 红 |
| **V16 token 层完整** | 产出 HTML 里不得残留硬编码颜色（`#[0-9a-f]{3,6}` 出现在 style/svg fill）⇒ 抽样红 |
| **V17 溯源逐段** | `sources[]` 每段各自必须是原文逐字子串（替代"整串必须连续"）⇒ 任一段不在 ⇒ 红 |

**recap 侧**：R3 同步支持"逐段比对"（每段各自逐字）；R10/R11/R12 语义不变。
**红线不变**：溯源逐字、标签逐字、不伪造关系、宁缺毋滥（写不出口径/关系句 ⇒ 不出该图元）。

---

## 5. 实施拆分（文件所有权互斥）

| 批次 | 范围 | 拥有文件 |
|---|---|---|
| **W1 生成侧** | L0 token + L1 形态变体 + L2 深提炼（caption/insight）+ meta design-direction | `scripts/render_figures.py`、`scripts/markdown_to_html.py`、`references/figure-grammar.md`、`tests/test_figure_depth_theme.py`（新建） |
| **W2 门禁侧** | V13–V17 + R3 逐段 + 文档同步 | `scripts/check_visual_diversity.py`、`scripts/check_recap.py`、`references/qa-gates.md`、`references/规约清单.md`、`tests/test_figure_depth_gates.py`（新建） |

W2 依赖 W1 的属性名（W1 不得改下列名字）：
`data-visual-design`、`data-visual-type`（"族名｜形态说明"）、`data-visual-relation`、
`data-visual-source`（多片段用 ` / `）、`<figcaption class="fig-note">`、`<div class="fig-insight">`、
`<meta name="design-direction">`。

---

## 6. 验收口径

1. 全量回归：`python -m pytest tests -q --continue-on-collection-errors`
   ⇒ **failed ≤ 46、errors ≤ 16**（不得变多），passed 只增不减。
2. 长文密度不回退：`G:\study\阿伟低价引流\output\低价引流_cleaned.md`
   ⇒ 图元数 ≥ 29（800 字口径），`gap=0`。
3. recap 不回退：`check_recap.py` 对交付物 **R1–R12 全绿 exit=0**；`check_visual_diversity.py` **V1–V17 全绿**。
4. 版式多样性：同族同形态重复率下降；目标"逐图组合唯一率 ≥ 60%"（对方 vt3 = 100%）。
5. 观感盲评（P7）：并排材料包 + 评分表，见 `docs/evidence/`。

---

## 7. 未决与授权

- **P5 / P6 / P7** 仍待用户授权（2026-12-25 20:4x 已发问卷 `ask_388ae0af286747526bb3b57e`）。
  - P5：本机运行微信输入法客户端、观察请求构造与分享图生成（**不再挖版式** —— P0 已证排版在服务端）。
  - P6：样例音频喂腾讯流程反推分段/配图决策。
  - P7：并排盲评（我方 recap vs 对方 vt2/vt3），**须用户本人打分**。
- **路线选择**（同一问卷）：两段走（规则侧 → 契约路线）/ 只做规则侧 / 直接上契约路线。
  ⇒ 本轮先做 **W1+W2**（L0–L2 + 门禁），它们是三条路线的**共同前置**；L3 契约路线待答复。
- `SKILL.md` 版本漂移（仍 v4.33、门禁清单仍写 R1–R7）仍未修（G7-2 / H7-2），需用户点名才改。
