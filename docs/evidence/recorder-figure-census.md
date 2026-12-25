# 取证 · AI 录音笔 recap 图元与版式 census（P0-1）

> 样本：`C:\Temp\vt1..vt4_frame.html`（服务端渲染的自包含 recap 页面）
> 本文件所有数字由 `scripts/_vt_census_probe.py` 从盘上样本当场读回后生成；
> 原始结构化数据见 `docs/evidence/_vt_census_raw.json`。

## 1. 样本规模总表

| 样本 | 字节 | 内联 CSS 字节 | figure | 真实内容 SVG | 分享封面 SVG | h3 模块 | 版式类数 |
|---|---|---|---|---|---|---|---|
| vt1_frame.html | 38,618 | 17,094 | 10 | 0 | 1 | 14 | 71 |
| vt2_frame.html | 65,786 | 14,344 | 19 | 9 | 1 | 16 | 51 |
| vt3_frame.html | 54,077 | 13,794 | 16 | 13 | 1 | 15 | 74 |
| vt4_frame.html | 48,433 | 20,848 | 13 | 1 | 1 | 12 | 120 |
| **合计** | — | — | **58** | — | — | **57** | **316**（去重后 278） |

- 58 个 figure / 27 个 inline SVG —— 与计划第 1 节的「对照样本 4 页 58 figure / 27 inline SVG」一致。
- 内容 SVG 合计 23 个（每份样本另有 1 个 `<template id="share-cover">` 封面 SVG，不计入内容图元）。
- **图元/模块密度 = 58 / 57 ≈ 1.02**（样本几乎每个 h3 模块配 1 个图元）。

## 2. 图元类型全表（样本原值 + 归一化族）

| 样本 | data-visual-type 原值 | 归一化族 |
|---|---|---|
| vt1_frame.html | 时间线 | 里程碑/时间线 |
| vt1_frame.html | 对照关系图 | 机制/关系/连线/生态 |
| vt1_frame.html | 流程图 | 步骤/流程 |
| vt1_frame.html | 交互对话重放 | 交互/试算/切换 |
| vt1_frame.html | 对应关系图 | 机制/关系/连线/生态 |
| vt1_frame.html | 比例图 | 比例/柱/条形 |
| vt1_frame.html | 步骤图 | 步骤/流程 |
| vt1_frame.html | 对比图 | 对比/对照 |
| vt1_frame.html | 对比图 | 对比/对照 |
| vt1_frame.html | 成本对比图 | 对比/对照 |
| vt2_frame.html | 机制示意插画｜底座与悬浮模块间以磁场弧线连接，模块缓慢浮动 | 机制/关系/连线/生态 |
| vt2_frame.html | 三柱阶梯图｜报价口径、当时实际成交与国产现价三柱对比，虚线箭头标出下行 | 阶梯/递进 |
| vt2_frame.html | 双景对比插画｜左固定皮带线、右悬浮模块线，各挂复用性结论短标签 | 对比/对照 |
| vt2_frame.html | 刻度式横向时间线｜橙色年份节点按真实先后排列，末段回到学校 | 里程碑/时间线 |
| vt2_frame.html | 机制连线图｜上方模式框，两支破坏因素箭头汇入崩塌框，再落爆雷标签 | 机制/关系/连线/生态 |
| vt2_frame.html | 双卡对照组件｜左灰卡进太早亏大钱，右橙卡正当时挂三个关键大数 | 对比/对照 |
| vt2_frame.html | 闭环机制图｜「走得准」与「看得准」双向闭环，下挂精度与振动要求 | 闭环/联锁/循环 |
| vt2_frame.html | 条款铭牌卡｜等宽字体行式账本，资金、股权、机制分段虚线分隔 | 机制/关系/连线/生态 |
| vt2_frame.html | 竖排里程碑｜左侧年份刻度加橙点逐轮列金额，红点标出资金紧张阶段 | 里程碑/时间线 |
| vt2_frame.html | 双卡对照组件｜左筛掉的互联网式快钱，右选进的长期陪跑股东 | 对比/对照 |
| vt2_frame.html | 阶梯图｜四格台阶示意授信从两三百万逐步升到几千万 | 阶梯/递进 |
| vt2_frame.html | 交互试算组件｜切换是否叠加流贷，月度资金柱状图即时重绘并给出结论 | 交互/试算/切换 |
| vt2_frame.html | 政策账本卡｜按来源分行列示已享受的政策与对应内容 | 机制/关系/连线/生态 |
| vt2_frame.html | 交互切换组件｜切换有无执行订单，即时显示申报资格结论 | 交互/试算/切换 |
| vt2_frame.html | 数字铭牌卡｜四个授权数字块下挂海外封展风险条 | 账本/铭牌/条款/政策 |
| vt2_frame.html | 双栏对照组件｜左列顺畅体验，右列申报堵点 | 对比/对照 |
| vt2_frame.html | 分组卡组件｜多用与少用两栏分组，下挂数字条与诉求条 | 对比/对照 |
| vt2_frame.html | 双卡对照组件｜左现状分散租楼，右规划一条线工业上楼 | 对比/对照 |
| vt2_frame.html | 机制连线图｜定子传感器汇入数据基座，再分流三个 AI 用途 | 机制/关系/连线/生态 |
| vt3_frame.html | 关系示意图 | 机制/关系/连线/生态 |
| vt3_frame.html | 时间线对比图 | 里程碑/时间线 |
| vt3_frame.html | 机制对比图 | 机制/关系/连线/生态 |
| vt3_frame.html | 闭环流程图 | 闭环/联锁/循环 |
| vt3_frame.html | 流程时间线 | 里程碑/时间线 |
| vt3_frame.html | 对比示意图 | 对比/对照 |
| vt3_frame.html | 对比卡片 | 对比/对照 |
| vt3_frame.html | 架构示意图 | 架构/分层/分工 |
| vt3_frame.html | 联锁流程图 | 闭环/联锁/循环 |
| vt3_frame.html | 角色分工图 | 架构/分层/分工 |
| vt3_frame.html | 流程步骤 | 步骤/流程 |
| vt3_frame.html | 关系示意图 | 机制/关系/连线/生态 |
| vt3_frame.html | 对照表 | 对比/对照 |
| vt3_frame.html | 对比图 | 对比/对照 |
| vt3_frame.html | 对比条形图 | 对比/对照 |
| vt3_frame.html | 时间线 | 里程碑/时间线 |
| vt4_frame.html | 时间线 | 里程碑/时间线 |
| vt4_frame.html | 演进流程图 | 阶梯/递进 |
| vt4_frame.html | 机制示意图 | 机制/关系/连线/生态 |
| vt4_frame.html | 对比条形图 | 对比/对照 |
| vt4_frame.html | 架构分层图 | 架构/分层/分工 |
| vt4_frame.html | 机制示意图 | 机制/关系/连线/生态 |
| vt4_frame.html | 机制示意图 | 机制/关系/连线/生态 |
| vt4_frame.html | 机制示意图 | 机制/关系/连线/生态 |
| vt4_frame.html | 对比条形图 | 对比/对照 |
| vt4_frame.html | 机制示意图 | 机制/关系/连线/生态 |
| vt4_frame.html | 机制示意图 | 机制/关系/连线/生态 |
| vt4_frame.html | 生态关系图 | 机制/关系/连线/生态 |
| vt4_frame.html | 关系示意图 | 机制/关系/连线/生态 |

**归一化族计数**：

| 归一化族 | 图元数 |
|---|---|
| 机制/关系/连线/生态 | 18 |
| 对比/对照 | 16 |
| 里程碑/时间线 | 7 |
| 步骤/流程 | 3 |
| 交互/试算/切换 | 3 |
| 阶梯/递进 | 3 |
| 闭环/联锁/循环 | 3 |
| 架构/分层/分工 | 3 |
| 比例/柱/条形 | 1 |
| 账本/铭牌/条款/政策 | 1 |
| **合计** | **58** |

### 2.1 与我们 `FIG_TYPES` 的交集

我们现有 16 族：`时间线`、`对照`、`流程`、`账本铭牌`、`分层架构`、`关系机制`、`叙事块`、`交互`、`配速条`、`并置对比`、`多栏裁定`、`比例柱`、`步骤卡`、`话术拆解`、`情境卡`、`分支卡`

| 归一化族 | 我们有对应族？ | 说明 |
|---|---|---|
| 机制/关系/连线/生态（18） | ✅ 关系机制 | 我们**仅支持单排节点 + 单向直线边**，样本有闭环/汇流/中心辐射 |
| 对比/对照（16） | ✅ 对照/并置对比/多栏裁定 | 形态更多（双卡/双栏/双景/分组卡），我们 3 族偏少 |
| 里程碑/时间线（7） | ✅ 时间线 | 但样本含**竖排里程碑**（左年份刻度 + 右金额列），我们只有横向 SVG 时间线 |
| 步骤/流程（3） | ✅ 流程/步骤卡 | 样本含联锁/闭环流程 |
| 交互/试算/切换（3） | ⚠️ 交互（**无 builder，KeyError**） | 样本有试算/切换/对话重放三类交互形态 |
| 阶梯/递进（3） | ❌ 无 | 台阶递进图，我们完全没有 |
| 闭环/联锁/循环（3） | ❌ 无 | — |
| 架构/分层/分工（3） | ✅ 分层架构 | 样本另有「角色分工图」 |
| 比例/柱/条形（1） | ✅ 比例柱 | 我们的比例柱只有 low/mid/high **三档固定高度**，非真实比例 |
| 账本/铭牌/条款/政策（1） | ✅ 账本铭牌 | 样本含等宽字体行式账本、来源分行政策账本 |

## 3. 图元元数据契约对照

| 属性 | 样本 | 我们 | 结论 |
|---|---|---|---|
| `data-visual-id` | ✅ | ✅ | 一致 |
| `data-visual-type` | ✅ | ✅ | 一致 |
| `data-visual-title` | ✅ | ✅ | 一致 |
| `data-visual-relation` | ✅ | ✅ | 一致 |
| `data-visual-source` | ✅ | ✅ | 一致 |
| `data-visual-design` | ✅ | — | 样本独有 |

- 5 个核心属性**完全一致** ⇒ 我们的图元契约本就对标这套样本。
- 样本 `data-visual-type` 的值有两类写法：vt1/vt3/vt4 是**短族名**（如「时间线」）；
  vt2 是「**族名｜一句形态说明**」（如「机制示意插画｜底座与悬浮模块间以磁场弧线连接」）。
- 样本独有 `data-visual-design` 属性（vt2 有 8 处）⇒ **形态说明从 type 里搬到了独立属性**。
- 样本 `data-visual-source` 全部是**原话逐字片段**（与我们的 V2 溯源规则同义）。

## 4. 版式类（CSS class）全表

- 4 份样本合计 class 出现 316 次，**去重 278 种**。
- 单样本专用类（只出现 1 次）约 130 种 ⇒ 样本是**逐图定制 CSS**，不是固定模板库。

| 版式类前缀族 | 代表类 | 含义 |
|---|---|---|
| `fig / figbox` | 见样本 | figure 容器 |
| `viz / fig` | 见样本 | 图元外壳（vt3/vt4） |
| `tl / tl-item / tl-year / tl-dot` | 见样本 | 时间线 / 里程碑 / 时间点 |
| `ms / ms-col / ms-tag / ms-verdict` | 见样本 | 多栏裁定 |
| `para / para-card / para-vs` | 见样本 | 并置对比 |
| `pace-bar / seg / pace-why` | 见样本 | 配速条 |
| `rev-row / rev-lit / rev-true` | 见样本 | 话术拆解 |
| `ctx / ctx-chip` | 见样本 | 情境卡 |
| `steps / st / sd` | 见样本 | 步骤卡 |
| `cmp / cmp-col / kn` | 见样本 | 对照组件 |
| `ledger / plate / mono` | 见样本 | 账本铭牌 |
| `ln / n0 / nA / nB / adot / bdot` | 见样本 | 机制连线图（节点与边类型） |
| `fcard / fgrid / ficon / pick` | 见样本 | 卡片矩阵 |
| `scan / sb / sg / panel` | 见样本 | 面板 / 分组 |
| `gw / gw-panel / gw-flow / gw-three / lv1` | 见样本 | 统一网关拓扑（中心辐射 + 分层） |
| `kv / kv-row / kv-blocks / pill` | 见样本 | 上下文块（宽块=重复上下文，窄块=新增输入） |
| `cdn / cdn-path / cdn-case / node / res` | 见样本 | 链路路径图 |
| `bar / barchart / col / c1 / c2` | 见样本 | 条形/柱状对比 |
| `arch / layer / layer-tag / biz-box` | 见样本 | 架构分层 |
| `eco / eco-band / eco-core` | 见样本 | 生态关系 |
| `phone / chat / phone-ctrl / dots` | 见样本 | 对话重放 UI |
| `cost-col / low / high` | 见样本 | 成本对比 |

## 5. 语义色用法

| 样本 | 语义角色 | 变量 |
|---|---|---|
| vt1_frame.html | 弱化文字色 | `muted=#5D6880` |
| vt1_frame.html | 主强调色 | `accent=#C8481F` |
| vt1_frame.html | 主强调浅底 | `accent-soft=#FBE9E1` |
| vt1_frame.html | 次强调色 | `accent-2=#2F6D62` |
| vt1_frame.html | 次强调浅底 | `accent-2-soft=#E3EEEA` |
| vt2_frame.html | 弱化文字色 | `muted=#5a6b7d` |
| vt2_frame.html | 主强调色 | `accent=#e05d16` |
| vt2_frame.html | 主强调浅底 | `accent-soft=#fdeadd` |
| vt2_frame.html | 正面语义色 | `ok=#2e7d4f` |
| vt2_frame.html | 正面浅底 | `ok-soft=#e4f2e9` |
| vt2_frame.html | 负面语义色 | `danger=#c23a2b` |
| vt2_frame.html | 负面浅底 | `danger-soft=#fbe6e2` |
| vt3_frame.html | 弱化文字色 | `muted=#5a6a80` |
| vt3_frame.html | 主强调色 | `accent=#c96a08` |
| vt3_frame.html | 高亮色 | `hl=#a35606` |
| vt3_frame.html | 次强调色 | `steel=#31688a` |
| vt3_frame.html | 正面语义色 | `ok=#2e7d4f` |
| vt3_frame.html | 负面语义色 | `bad=#b23f39` |
| vt3_frame.html | 强调浅底 | `tint-a=rgba(201,106,8,.09)` |
| vt3_frame.html | 次强调浅底 | `tint-b=rgba(49,104,138,.10)` |
| vt3_frame.html | 正面浅底 | `tint-g=rgba(46,125,79,.10)` |
| vt3_frame.html | 负面浅底 | `tint-r=rgba(178,63,57,.09)` |
| vt4_frame.html | 弱化文字色 | `muted=#5a6078` |
| vt4_frame.html | 主强调色 | `accent=#4a55e2` |
| vt4_frame.html | 主强调深色 | `accent-strong=#3a43c9` |
| vt4_frame.html | 主强调浅底 | `accent-soft=#eceefe` |
| vt4_frame.html | 次强调色 | `teal=#0e9f8a` |
| vt4_frame.html | 次强调深色 | `teal-strong=#0b7d6d` |
| vt4_frame.html | 次强调浅底 | `teal-soft=#dff4f0` |

- 每份样本都定义 **主强调色 + 浅底 tint + 弱化文字色 + 边框色**，并且**都另有一个次强调色**
  （vt1 `--accent-2`、vt3 `--steel`、vt4 `--teal`）—— 次强调色用来区分「另一条线/另一类信息」。
- vt2/vt3 额外定义了 **正面/负面语义色对**（`--ok`/`--bad`、`--ok-soft`/`--danger-soft`、
  `--tint-g`/`--tint-r`），用于「好/坏」「通过/否决」类对比。
- 强调色各不相同（vt1 `#C8481F` 砖红、vt2 `#e05d16` 橙、vt3 `#c96a08` 琥珀、vt4 `#4a55e2` 靛蓝）
  ⇒ **强调色随内容主题走，不固定品牌色**。

**我们的语义色现状**（`scripts/markdown_to_html.py` 读回）：

- CSS 自定义属性 19 个：`--rc-bg`, `--rc-fg`, `--rc-h1`, `--rc-h2`, `--rc-soft`, `--rc-soft2`, `--rc-card`, `--rc-line`, `--rc-line2`, `--rc-muted`, `--rc-faint`, `--rc-code` …
- 颜色字面量出现 181 次 / 去重 49 个；高频：`#1a4480`×23, `#003070`×16, `#dbe4ef`×16, `#fff`×13, `#b8860b`×10, `#43556a`×9, `#7b8a9b`×9, `#fbfdff`×6
- 我们的图元 CSS 类共 38 个（`fig-br`、`fig-br-card`、`fig-br-d`、`fig-br-h`、`fig-br-tag`、`fig-cbar`、`fig-cbar-lbl`、`fig-cbar-val`、`fig-cbars`、`fig-ctx`、`fig-ctx-chip`、`fig-fold`、`fig-layer`、`fig-layers`、`fig-ledger`、`fig-ms` …）

**缺口**：我们**没有**次强调色、**没有**正/负面语义色对、**没有**语义 tint 浅底体系；
图元色板是单一蓝色系（`#1a4480` / `#003070` / `#f4f8fd`）⇒ 同一篇里多个图元之间没有强弱/褒贬区分。

## 6. 图注（figcaption）长度

| 样本 | 有图注的图元 | 平均长度 | P50 | 最大 |
|---|---|---|---|---|
| vt1_frame.html | 1/10 | 16.0 | 16 | 16 |
| vt2_frame.html | 15/19 | 62.9 | 56 | 125 |
| vt3_frame.html | 16/16 | 43.0 | 44 | 80 |
| vt4_frame.html | 13/13 | 27.1 | 21 | 51 |

- 样本图注普遍带**口径限定语**（如「数值为受访者口述的概数」「单位：亿元」「时间为讲述者口述的概数」），
  即**在图注里声明数据的置信度与单位口径**。
- 我们的图注来源是 `data-visual-relation` 或 `data-visual-title` 兜底（`render_figures.py:611`），
  属短句，**没有单位/口径/置信度声明** ⇒ 图元可能被当成精确数据读。

## 7. inline SVG 使用场景

| 样本 | SVG 数 | 典型 viewBox | 典型元素 | 使用场景 |
|---|---|---|---|---|
| vt1_frame.html | 1 | 512×512 | circle/path/rect | 仅分享封面模板（非内容图元） |
| vt2_frame.html | 10 | 208×150 / 360×250 / 360×200 / 380×160 / 380×248 / 380×214 | defs/line/marker/path/rect/circle/text | 机制连线图 / 闭环图 / 时间线 / 阶梯图 —— **内容图元本体** |
| vt3_frame.html | 14 | 480×200 / 480×262 / 480×270 / 480×316 / 480×320 / 480×440 | line/rect/circle/polygon/path/text | 关系示意图 / 闭环流程 / 时间线对比 / 架构图 |
| vt4_frame.html | 2 | 640×210 | line/path/text | 滚动横向流程（唯一内容 SVG）；另 1 个为分享封面 |

- **样本的 SVG 是「图元本体」**，不是图标：含 `<text>` 文本标签、`<defs><marker>` 箭头定义、
  `<polygon>` 折线（vt3 用 polygon 画趋势线）。
- 我们也用 SVG 画时间线/流程/关系机制（`svg_timeline` / `svg_flow` / `svg_mechanism`），
  但**画布固定 900 宽**、节点单排，缺 polygon 趋势线、缺多支汇流、缺双向闭环。

## 8. 小结（可执行结论）

1. **样本图元 ≈ 每模块 1 个**（58 fig / 57 h3 ≈ 1.02）⇒ 密度目标由 P2 承接。
2. **样本族比我们多**：阶梯递进、闭环/联锁、竖排里程碑、中心辐射（网关/生态）、卡片矩阵、
   表格型图元、真实比例柱、上下文块图 —— 这些是 P3 的补齐清单。
3. **样本有「形态说明」通道**（type 带 `｜说明` 或独立 `data-visual-design`）⇒ 我们的
   `data-visual-title` 可以承载形态说明，不必新造属性。
4. **样本图注带单位/口径/置信度声明** ⇒ 图注规范要升级（P3）。
5. **样本有次强调色与正负语义色** ⇒ 色板要从单蓝升级到语义体系（P3）。
6. **样本交互图元形态更丰富**（试算/切换/对话重放）⇒ P4 的纯 CSS builder 至少要覆盖这 3 类。

