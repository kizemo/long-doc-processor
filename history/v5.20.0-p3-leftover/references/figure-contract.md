# 图元契约 v2（Figure Contract v2）· 逐图定制路线的唯一接口

> 状态：**已落地** —— `scripts/render_figures.py --spec` 实现 25 族（`FIG_TYPES`）与 `data` 必填字段 / 最小规模校验（`validate_spec`）。
> 2026-12-26 用真实清洗稿（`G:\study\阿伟低价引流\output\低价引流_cleaned.md`）验证全链路通过：3 张图（流程 / 账本铭牌 / 分支卡）、`schema_rc: 0`、S1–S5 全绿（证据：`.tmp_probe/schema-real/`）。
> 2026-12-26 第二份真实清洗稿（`G:\study\老六线上课\2026年最新课程\如何来梳理SOP流程\如何来梳理SOP流程_cleaned.md`，20,986 B）验证 7 module / 7 族（步骤卡 / 时间线 / 对照 / 流程 / 闭环流程 / 账本铭牌 / 分支卡）与 waiver 路径：base 与「缺指标卡 + 合法 waiver」均 `schema_rc=0`（后者 `[WAIVED] 6 指标卡`）；4 个负例（waiver 空理由 / 3 条 waiver / 分支标题脱离 source / 指标卡顺序倒置）全部命中（证据：`.tmp_probe/schema-sop/`）。
> 2026-12-26 第三份真实清洗稿（`G:\study\蒋鹏11月份\01.AI电商货盘运营培训\AI电商货盘运营培训-详细笔记_cleaned.md`，78,966 B / 512 行）验证 17 个未验证族 + 3 个锚点族（流程 / 账本铭牌 / 分支卡），因默认 `--max-figures 12` 分两页：page A 12 图 12 族、page B 11 图 11 族，两页均 `schema_rc=0` / `- PASS 全部通过`；多段 `sources` 正例随页通过（关系机制 / 阶梯递进各一组），改序负例命中 `R12: figure source not verbatim in input md (1/12): figure#4`（证据：`.tmp_probe/schema-hp/`）。
> 2026-12-26 交互族 5 形态补测（同第三份真实稿）：折叠 / 提示 / 标签页 拆到 page A（另含流程 / 账本铭牌 / 分支卡，共 6 图）、翻面 / 清单 拆到 page B（同 3 锚点，共 5 图），两页均 `schema_rc=0` / `- PASS 全部通过`、零脚本；显式 `--max-figures 20` 合并 20 图实渲染 20/20 通过（证据：`.tmp_probe/schema-interactive/`）。至此交互族 6 形态（切换 + 折叠 / 提示 / 标签页 / 翻面 / 清单）全部有真实稿实测。
> 本文件原 12 族表（§2）保留为**选族参考**；机器实际接受的族清单、`data` 必填字段与最小规模以 **§2.1** 为准。
> 对标样本：微信输入法 AI 录音笔《磁悬浮装备企业：融资与政策成长账本》《机场照明巡检机器人合作洽谈纪要》。

---

## 0. 一句话

**契约 = 一份 JSON，把「这一篇要画哪些图、每张图长什么样、讲什么、口径是什么」写死**，交给渲染器出图。
我方现状是「渲染器从正文里自动发现」⇒ 密度够、但**深度与多样性不够**；契约路线把这两件事交给一次 LLM 思考。

---

## 1. Schema

```jsonc
{
  "theme": "industrial",                    // 整篇主题预设：industrial | aviation | warm | default
  "design_direction": "整篇的设计方向一句话（≤200 字）",   // 可选，输出为 <meta name="design-direction">
  "number_figures": true,                   // 可选（默认 false）：图元按输出顺序编号 fig-N，正文「图N」自动链成锚点
  "figures": [
    {
      "id": "venture-timeline",             // slug，唯一；正文可用「图N」引用
      "type": "时间线",                      // 族名（与 family 可互换），取值见 §2.1 的 25 族
      "shape": "时间线｜竖排里程碑",           // 含「｜」⇒ 整串为 data-visual-type；不含 ⇒ 拼成「type｜shape」
      "anchor": "### 模块标题",              // 该图归属的正文行（决定插入位置）
      "title": "融资刻度：四年才到 A 轮",      // 结论性短标题（≤24 字）
      "relation": "天使后约四年才到 A 轮，两道坎分别靠追加天使与 A 轮接住",  // 8–120 字，不许标签堆
      "caption": "年份为受访者口述的约数。",   // 可选：读者需要的单位/时间/约数说明；无则留空（整条图注不显示）
      "insight": "四段跨行经历让他后来判定……",  // 1–2 句提炼（≤120 字）
      "source": "14年特批离岗创业",           // 逐字原话片段（单串）；也可用 sources 数组（见下）
      "theme": "warm",                      // 可选：逐图主题（空串或 default = 继承整篇）
      "data": {                             // 必填：各族结构见 §2.1；图元可见文字全部来自这里
        "nodes": [
          { "label": "14年特批离岗创业" },
          { "label": "16年长租公寓" },
          { "label": "23年估值约 30 亿" }
        ]
      }
    }
  ]
}
```

**实际字段（源码口径：`_build_specs` / `validate_spec`）**：

- 顶层：`theme`、`design_direction`、`number_figures`、`figures`。
- 每项：`id`、`type` 或 `family`（可互换）、`shape`、`source`（单串）或 `sources`（数组，用 `" / "` 连接）、
  `title`、`relation`、`caption`、`insight`、`note`、`theme`、`anchor`、**`data`（必填）**。
- **总览图元专属字段（v5.11）**：`role`（固定 `"overview"`）、`placement`（固定 `"head"`）、
  以及 `data` 顶层的**四层结构** `thesis` / `metrics` / `items` / `path`（每层元素都带 `basis` 原文出处）。
  详见 §7。
- **`labels` 不是 `--spec` 字段**：图上看得见的字一律由 `data` 提供（如 `steps[].label`、`cards[].title`、`plaques[].value/.label`），仍须逐字有据。
- **`sources` 多段的 R12 陷阱（已实测）**：`check_recap.py` 用整串 `data-visual-source`（段间 `" / "` 拼接）比对骨架 md；
  每段各自在 md 里不够 —— 必须让**整串拼接结果**原样出现在骨架 md（可写成 module 内一句正文），否则 `R12: figure source not verbatim in input md`。
  段序改写（每段仍在 md）即触发该 FAIL（`.tmp_probe/schema-hp/neg_multisrc_r12/`）；改序后渲染仍 `rc=0`，只在 S5 被 R12 拦下。
  ⇒ 能不用多段就**优先单串 `source`**；必须多段时把 `" / ".join(sources)` 放正文或 quote 内。
- **`anchor` 行为**：与行内容比较时两端忽略 `#` 与空白；命中 `### 标题` ⇒ 图插在标题之后（不改 module 数）；
  命中正文行且 `--replace` ⇒ 该行被图替换。**同一 anchor 行放多张图会重复输出该行** ⇒ 一图一锚点行；同模块第二张图锚到可被替换的正文句行。
- **每篇图元硬上限（实测）**：`render_figures.py` 默认 `--max-figures 12`（口径 `max(12, ceil(正文字数/800))`），超出按 `exceeds --max-figures (12)` 整条拒绝且不报错退出；图元超过上限时拆成多页 recap，或显式传 `--max-figures`（显式 `--max-figures 20` 合并 20 图实测 20/20 全出，证据 `.tmp_probe/schema-interactive/merged/`）。
- **quote 与 R7 实测坑**：`> [!quote]` 引文若带 markdown 加粗/列表标记，`check_recap.py` 清洗后与原始 `cleaned.md` 对不上，报 `R12: quote block not verbatim in origin` ⇒ 引文选源稿里**无 `**` / 无前导 `- `** 的纯文本行，带标记的行改放正文（`data-visual-source` 仍可与正文原样字符串匹配）。另 `R7` 的 keyword 即 HTML `<strong class="k">`（由 `**…**` 生成），同一 module 加粗块超过 3 处就判红。

**渲染映射**（W1 已实现）：
`shape` → `data-visual-type` 的「｜」尾串 + `data-visual-design`；`caption`/`note` → `<figcaption class="fig-note">`；
`insight` → `<div class="fig-insight">`；`source`/`sources` → `data-visual-source`。
图号（v5.2 K2，需 `number_figures: true` 或 `--number-figures`）：`<figure id="fig-N" data-figure-number="N">`，正文「图N」→ `<a class="fig-ref" href="#fig-N">图N</a>`（只链接已存在的号）；逐图 `theme`（v5.2 K1）→ `figure` 加 `ldp-theme-<名>` 类（空 / `default` 不加）。

---

## 2. 12 个族（选族参考）

| 族 | 适用内容 | 常见形态（shape 关键词） |
|---|---|---|
| 时间线 / 里程碑 | 履历、融资轮次、部署节点 | 刻度式横向、竖排里程碑、流程时间线 |
| 阶梯递进 | 规模逐级放大、授信阶梯 | 单向阶梯、对比阶梯 |
| 闭环 / 联锁 | 检测—调光这类自反馈系统 | 闭环、联锁 |
| 机制 / 关系 / 连线 | 因果、数据流向、模块互连 | 连线、汇流、辐射、拓扑 |
| 架构 / 分层 / 分工 | 系统分层、四方分工 | 分层、分工、泳道 |
| 对比 / 对照 | 两种方案、两种打法 | 双卡、双栏、分组卡 |
| 比例 / 柱 / 条 | 占比、金额、价格三级降 | 柱、条、对比条、实比柱 |
| 账本 / 铭牌 / 条款 / 政策 | 资金条款、政策清单、专利家底 | 条款铭牌、政策账本、数字铭牌 |
| 步骤 / 流程 | 操作步骤、部署流程 | 编号步骤、流程箭头 |
| 表格型 | 对象—方式对照 | 表格 |
| 卡片矩阵 | 多个并列实体 | 卡片、宫格 |
| 交互试算 / 切换 | 可操作的演示 | 试算、切换（**只许纯 CSS**） |

### 2.1 实现族（25 族）与 `data` 必填字段 / 最小规模

`FIG_TYPES` 全量 25 族；`validate_spec` 先查必填键存在（缺失报 `missing data.<key>`），再查最小规模：

| 族 | `data` 必填键 | 最小规模 / 结构门槛 |
|---|---|---|
| 时间线 | `nodes` | ≥3 节点 |
| 对照 | `left` / `right` | 两侧各 ≥2 `items` |
| 流程 | `steps` | ≥3 步（>4 步 SVG 自动折行；`hint` 可省） |
| 账本铭牌 | `plaques` | ≥3 铭牌（`{value, label}`；渲染 `.fig-plaque/.v/.l/.n`） |
| 分层架构 | `layers` | ≥3 层 |
| 关系机制 | `nodes` / `edges` | 节点 ≥2 且边 ≥1 |
| 叙事块 | `quote` | 非空 |
| 交互 | `kind` | `kind` 受支持；折叠需 `items`/`content`/`summary`；切换需 `off`+`on`；提示需 `tips` 或 `label`+`text`；标签页 ≥2 且各带 `label`+`text`；翻面需 `front`+`back`；清单需 `items` |
| 配速条 | `segments` | ≥2 段 |
| 并置对比 | `cards` | ≥2 卡 |
| 多栏裁定 | `left` / `right` | 两侧均需 `items` |
| 比例柱 | `bars` | ≥2 柱 |
| 步骤卡 | `steps` | ≥3 步 |
| 话术拆解 | `rows` | ≥1 行且含 `said` |
| 情境卡 | `chips` | ≥2 枚 |
| **分支卡** | `cards` | **≥2 卡**（`{title, desc, tag, tone}`；`tone` 如 `ok`/`no`；标签须逐字有据） |
| 阶梯递进 | `steps` | ≥3 阶 |
| 闭环流程 | `nodes` / `edges` | 节点 ≥2 且至少一对双向边 |
| 汇流机制 | `nodes` / `edges` | 节点 ≥3 且 ≥2 源汇入同一目标 |
| 辐射拓扑 | `center` / `spokes` | `center.label` 非空、`spokes` ≥3 |
| 卡片矩阵 | `cards` | ≥3 卡 |
| 实比柱 | `bars` | ≥2 柱且每柱 `value` 可解析为数值 |
| 上下文块 | `blocks` | ≥2 块且每块 `kind` ∈ `repeat`/`new` |
| 路径链 | `path` | ≥3 节点 |
| **总览**（v5.11） | `thesis` / `metrics` / `items` / `path` | 四层齐全；`thesis.text` ≤60 字；`metrics` 3–5 条（`value` ≤16 字、`label` ≤8 字）；`items` 5–8 条（`title` ≤10 字、`text` ≤24 字）；`path` 3–5 步（`label` ≤12 字）；每层元素必带 `basis`（≤120 字、原文逐字连续子串） |

> **分支卡的额外约束（S5）**：分支卡渲染的 `fig-br-h`（若无则 `fig-br-d`）文本去空白后须逐字出现在该图
> `data-visual-source` 中（≥2 条）⇒ 卡片的 `title`/`desc` 直接取原文短句，不要改写。

---

## 3. 字段准则（写错就判红）

| 字段 | 准则 | 反例 |
|---|---|---|
| `title` | **结论性**，≤24 字 | 「自动化流程图」 |
| `shape` | 一句话描述**版式**（不是内容），≥12 字；**同族不同图必须换 shape** | 「时间线」 |
| `relation` | 一句**关系/结论**，8–120 字；**不许**是标签堆 | `"推广打标 / 计划上下架"` |
| `data` | 填 §2.1 的必填键并达到最小规模；**图上可见文字（`label`/`value`/`title`/`desc`）逐字来自原文**；数字必须带它自己的口径词 | 把「2 万家」写成「两万家」 |
| `source` / `sources` | 每段各自是原文**连续**子串；**不许**跨行拼接；`sources` 多段受 R12 整串约束，建议单串 `source` | `"A / B"` 拼接两个非连续片段 |
| `caption` | 只在读者需要时写：**单位 / 时间范围**（平实表述，不加「口径：」前缀）；**不得写笔记处理过程 / 溯源口吻**（「口径：…」「本图无数值换算」「文字均取自原文」「均为文中数值」「正文披露的约数或确切值」「示例口径」「以正文数据为准」等；v5.7 起策略单一来源 `scripts/fig_note_policy.py`，V19 判红）；无可写 ⇒ **留空**（不显示图注） | 「口径：本图无数值换算，文字均取自原文逐字片段。」 |
| `insight` | 1–2 句**业务 / 知识结论**，≤120 字；把图与正文结论连起来；**不得写处理过程自述** | 「把原文原句拆成可视化结构，便于与上下文对照理解。」 |
| `role` / `placement`（v5.11，仅「总览」族） | `role` 固定 `"overview"`、`placement` 固定 `"head"`；头部注入，**不占图号** | `placement: "body"` |

**宁缺毋滥**：口径写不出、关系句写不出、或标签无据 ⇒ **不出这张图**，不许编。
（注：本表原 `labels` 行的准则现由 `data` 承载；`labels` 不是 `--spec` 字段。）

---

## 4. 生成提示词（可直接喂 LLM）

```text
你在为一份整理好的中文长文（下方正文）设计"图元契约"。

目标：输出 JSON，让渲染器画出一组图。要求每张图 =
  图形本体 + 口径句(caption) + 关系句(relation) + 结论段(insight)。

硬规则：
1. 每个 ### 模块至少 1 张图；一张图只服务一个模块；全篇图元总数 ≥ ceil(总字数/800)。
2. 族只能从下面 25 族里选，且 data 必填键齐全、达到最小规模：{族清单 + figure-contract.md §2.1}。
3. shape 用一句话描述版式（≤40 字）。同一族出现多张时，每张的 shape 必须不同。
4. data 里的每个可见字符串（label/value/title/desc/tag）都必须在正文中逐字出现（不得改写、不得换算单位、不得加词）。
5. source 用单串，且是正文中的一段连续原文（单行，不许用省略号或斜杠拼接）；同时写进 recap 骨架的 > [!quote]。
6. relation 写一句"这条图说明了什么关系或结论"（8–120 字），不许罗列标签。
7. caption 只在读者需要时写单位 / 时间范围（平实表述，不加「口径：」前缀；「约数 / 确切值 / 正文披露」等溯源词同样判红）；
   图上没有数值或不需要说明就留空（不写 caption）；
   绝不写「本图无数值换算」「文字均取自原文」「均为文中数值」「示例口径」「以正文数据为准」这类笔记处理过程说明。
8. insight 写 1–2 句业务 / 知识结论，把图和该模块的结论连起来；
   绝不写「把原文原句拆成可视化结构，便于与上下文对照理解」这类处理过程自述。
9. 绝不编造原文没有的数字、人名、机构名。
10. anchor 指向 ### 标题；同模块多图锚不同行。
11. 只输出 JSON，不要解释。

正文：
<<<
{{正文}}
>>>
```

---

## 5. 提交前自检（17 条）

1. 每个 `###` 模块 ≥1 图；`anchor` 与正文模块标题一致。
2. 图元数 ≥ `ceil(总字数/800)`。
3. `data` 里可见文字（`label`/`value`/`title`/`desc`/`tag`）全部逐字命中原文（归一化后比对）。
4. `source`（或 `sources` 每段）逐字命中原文，且是**连续**子串；优先单串 `source`。
5. `relation` 不是标签堆（V14 会判红）。
6. `caption` 对量化图元写明单位 / 时间 / 约数（V15 会判红）；不得写笔记处理过程 / 溯源口吻（V19 会判红）；无可写就留空。
7. `insight` 非空且 ≤120 字（V15 会判红）；且是业务结论，不得写处理过程自述（V19 会判红）。
8. `shape` 非空、`data-visual-design` 与 type 尾串一致（V13 会判红）。
9. 同族图元的 `shape` 两两不同（否则多样性不达标）。
10. `theme` 在四套预设内；`design_direction` ≤200 字。
11. 产出 HTML 的 figure 块内**无硬编码颜色**（V16 会判红）。
12. 渲染后 `check_recap.py` / `check_visual_diversity.py` 双绿、退出码 0。
13. 逐图 `theme` 只能是空串 / `default` / 四套预设之一（其它值 `validate_spec` 报 `unknown theme`）。
14. 开启 `number_figures` 时：所有图元按输出顺序连续编号 `fig-1..fig-M`（不许混编未编号图）；
    正文每个「图N」都能解析到已有图，且每个编号图至少被引用一次（V18 判红）。
15. 每张图 `data` 含 §2.1 必填键且达到最小规模（否则渲染被拒、不出图，日志写 rejected=N）。
16. 走总结九段模板时另跑 `check_summary_schema.py --summary-schema`（见 `references/recap-spec.md` §9）。
17. 有「总览」图元时：四层（`thesis`/`metrics`/`items`/`path`）齐全且每层元素带 `basis`；
    每条 `basis` 逐字命中正文、数字不漂移；`role`=`"overview"`、`placement`=`"head"`；
    全文仅一张概览图且落在首个 `##` 之前；概览图**不带** `data-figure-number`（V21 + V18 窄豁免会判红）。

---

## 6. 与既有门禁的关系

| 门禁 | 管什么 | 对契约的要求 |
|---|---|---|
| V2 / R3 | 溯源逐字（**逐段**） | `source`/`sources` 每段各自逐字 |
| V7 / R10 | 数值有据 | `data` 里的数字逐字 |
| V8 | 关系有据 | `relation` 不得是原文没有的"关系断言"？—— **注意**：关系句是分析句，**不参与逐字扫描** |
| V13 | 形态说明一致 | `shape` ⇒ type 尾串 + design |
| V14 | 关系句质量 | `relation` 非空、≥8 字、非标签堆 |
| V15 | 深提炼双段 | `caption` 有口径 + `insight` 非空 |
| V16 | token 层 | 颜色全部走 `var(--ldp-*)` |
| §17 标签逐字铁律 | 图元本体标签 | `data` 里的可见文字逐字；**无据即不出** |
| V18 | 图号交叉引用（仅编号图元） | `number_figures` 开启 ⇒ id/data-figure-number 一致且连续、无悬空「图N」、每图至少被引用一次 |
| V19 | 备注去过程化 | 图注 / `fig-insight` 不得写「口径：…」「本图无数值换算」「文字均取自原文」「均为文中数值」「正文披露的约数或确切值」「把原文原句拆成可视化结构」等处理过程话术 |
| V20 | 版式防重叠（v5.7） | SVG `<text>` 文本 bbox 不得越出 viewBox，同图文本两两不得重叠；时间线文字不得含整句标点（`。？！?!；;`）⇒ 判红（`check_visual_diversity.audit_layout_overflow`；几何估算 `fig_layout_geom.py`；时间线数据契约 3–6 节点、`time` ≤8 汉字/≤12 含数字、禁句末标点与口语残句、`label` ≤18 汉字） |
| V21 | 概览图元门禁（v5.11，仅「总览」族） | 四层（`thesis`/`metrics`/`items`/`path`）齐全且每层元素带 `basis`；`basis` 逐字命中正文且数字不漂移；条目数在 `LIMITS` 区间；`caption`/`insight` 无处理过程话术；概览图全文唯一且落在首个 `##` 之前（`check_visual_diversity.overview_gate`） |
| S1–S6 | 总结九段结构（`check_summary_schema.py --summary-schema`，默认 SKIPPED） | 流程族 / 账本铭牌 / 分支卡 / 洞察各有最低规模与顺序要求 |

> 红线不变：溯源逐字、标签逐字、不伪造关系、宁缺毋滥、recap 零脚本。

---

## 7. 概览图的 basis 契约（v5.11 ·「总览」族）

「总览」是**唯一带 `basis` 溯源层**的族：它一次说完全文的论点、指标、要点、路径，
所以每一处可见文字都必须能落回原文某一句 —— 没有 `basis` 的概览图 **不出**。

### 7.1 角色与落位

| 字段 | 取值 | 含义 |
|---|---|---|
| `role` | `"overview"` | 标记这是总览图元；门禁据此切换到 V21 判定 |
| `placement` | `"head"` | 头部注入：**H1 之后、首个 `##` 之前**；不分配 `data-figure-number`、**不占图号** |

- 全文**只允许一张**概览图（`overview_gate.MAX_OVERVIEW_FIGURES = 1`）。
- 概览图**不参与图号编排**：正文 16 个图元编号零位移（`fig-1..fig-16` 不变）。
- V18 因此对概览图**窄豁免**：它不是「忘了编号的图元」，而是「按设计不编号」。

### 7.2 四层结构与 basis 规则

| 层 | 字段 | 条数 | 每条必带 |
|---|---|---|---|
| 论点 | `thesis` | 1 | `text`（≤60 字）+ `basis` |
| 指标 | `metrics` | 3–5 | `value`（≤16 字）+ `label`（≤8 字）+ `basis` |
| 要点 | `items` | 5–8 | `title`（≤10 字）+ `text`（≤24 字）+ `basis` |
| 路径 | `path` | 3–5 | `label`（≤12 字）+ `basis` |

`basis` 规则（V21 判定，与生成器 `figspec_overview.py` 的校验同口径）：

1. **存在**：每层每个元素都必须有非空 `basis`；缺一个即判红。
2. **逐字**：`basis` 必须是正文的**连续逐字子串**（换行也算漂移）。
3. **数字不漂移**：`basis` 里出现的数字 token 必须原样出现在该元素可见文字里
   （`442.7万人` 不能由 basis 里的 `442.7` 改写单位，`3.5%` 不能写成 `3.5`）。
4. **长度**：`basis` ≤120 字。

### 7.3 最小示例

```jsonc
{
  "id": "ov-01",
  "role": "overview",
  "placement": "head",
  "type": "总览",
  "shape": "总览｜四层要点卡版式",
  "title": "全文要点总览",
  "relation": "以利润为核心，用人群、货品与价格带联动推动转化和规模增长",
  "caption": "单位：万人、%",                  // 只写单位，不写时间窗（正文无出处 ⇒ 不造）
  "insight": "增长不能只看规模，必须让客户数、客单价、转化率与利润同步增长。",
  "source": "用客户数、客单价、转化率和利润同步增长识别真实增长",
  "thesis": { "text": "经营应围绕利润，用人群资产与货品架构持续转化",
              "basis": "用客户数、客单价、转化率和利润同步增长识别真实增长" },
  "metrics": [ { "value": "442.7万人", "label": "人群资产",
                 "basis": "人群资产442.7万人" } ],
  "items": [ { "title": "利润增长线", "text": "客户、客单、转化与利润同步增长",
               "basis": "用客户数、客单价、转化率和利润同步增长识别真实增长" } ],
  "path": [ { "label": "核算利润与转化",
              "basis": "复盘客户、转化、客单价与利润，定位下滑原因" } ]
}
```

> 图注**不写**「口径：」前缀、不写时间窗（除非正文有出处）、不写处理过程话术
> （V19 策略单一来源 `scripts/fig_note_policy.py`，V21 同时校验）。

### 7.4 生成与门禁入口

| 环节 | 脚本 | 说明 |
|---|---|---|
| 生成 | `scripts/figspec_overview.py` | 提示词 → 规范化 → 校验 → 重试；阈值 `LIMITS` **单一来源** |
| 门禁 | `scripts/overview_gate.py` | V21 判定 + 概览角色/落位约束；阈值从 `figspec_overview.LIMITS` **import**（不另立一份） |
| 挂载 | `scripts/check_visual_diversity.py` | `audit_figures` 内挂 V21；`audit_figure_refs` 内做 V18 窄豁免 |
