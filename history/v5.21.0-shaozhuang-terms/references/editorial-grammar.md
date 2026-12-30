# 编辑语法（Editorial Grammar）· v4.28

> 目标：让 long-doc-processor 的产出像微信输入法 AI 录音笔的「智能转写 recap」一样**图文并茂、可读、有层级**，
> 而不是一篇纯文字长文。
> 取证与路线图见 `optimization-plan-v4.28-2026-12-15.md`；本页只定义**语法与契约**。

---

## 0. 为什么需要它

recap 4 例（王振 / 磁悬浮 / 机场机器人 / 派欧云）共 58 个 figure，**0 张位图**，
其中 27 个是 inline SVG 真图表；页面骨架、导语层级、正文语义块（引述 / 旁注 / 洞察）高度一致。
可复用的不是"它的图"，而是**它的语法**：

1. **版面语法** —— kicker / lede / PART / module 四级骨架 + 三级导语；
2. **正文语义层** —— 引述块、旁注（降级）、洞察块（提级）、关键词高亮；
3. **图形元数据** —— 每个图必须声明「是什么图 / 表达什么关系 / 依据哪句原话」。

---

## 1. 四级骨架

| 层级 | 语义 | 写法（Markdown） | 渲染类 |
|---|---|---|---|
| 场景标签 | 这份材料是什么 | 首行 `> 线下分享 · 实录整理` | `.kicker` |
| 导语 | 3 句以内总述 | H1 之后的第一段 | `.lede` |
| PART | 章级导航 | `## PART A · 从破产到还清` | `.part-no` / `.part-sub` |
| module | 小节 | `### 五年，还清六个多亿` | `.module` |

> `## PART A · 标题` 的写法保持**标题层级可解析**（`##` 开头 ⇒ 仍进目录），
> `PART A` 只是标题前缀，渲染层可拆成 `.part-no` 徽标 + `.part-sub` 副标题。

---

## 2. 正文语义块（4 种）

| 语义 | 写法 | 渲染类 | 用途 | 注意 |
|---|---|---|---|---|
| 引述块 | `> [!quote] …` | `.q` | 金句、原话 | 与 v4.18 `NO-SINGLE-LINE-BLOCKQUOTE-CALLOUT` 的普通 `>` 区分开 |
| 旁注 | `> [!note] …` | `.dim` | 细节、闲笔（视觉降级） | 不得承载唯一信息量 |
| 洞察 | `> [!insight] …` | `.ins` | 编辑者提炼的一句话 | 全篇每模块 ≤1 条 |
| 关键词 | `**词**` | `.k` / `.hl` | 强调 | 每模块 ≤3 处（沿用 Path G §7） |

> v4.28 只**定义**这层语义；渲染映射在 P1（`render_figures.py` / `render_recap.py`）落地，
> 在此之前 Markdown 侧直接写 `> [!quote] …` 也不影响既有渲染（会被当作普通 blockquote）。

---

## 3. 图形元数据契约（`data-visual-*`）

每个图形块必须带齐 5 个属性（与 recap 完全对齐）：

```html
<figure class="figbox"
        data-visual-id="wang-zhen-timeline"        <!-- 唯一 slug -->
        data-visual-type="时间线"                   <!-- 图元类型（8 族枚举） -->
        data-visual-title="王振的负债时间线"        <!-- 图标题 -->
        data-visual-relation="29岁自由→2019破产→2024还清"  <!-- 这张图表达什么关系 -->
        data-visual-source="我29岁财富自由……我是2024年的6月3号还完的">  <!-- 依据的原话 -->
```

**硬约束**：
- `data-visual-source` 必须是源文（`cleaned.md`）的**逐字子串** —— 脚本自动填 + 机器校验，填不上就**不出图**；
- 每个 figure 必须有图注（`figcaption` 或 `.fig-note`），图注覆盖率 100%；
- 图元类型只能取 8 族枚举（见 `references/figure-grammar.md`，v4.28 P1 新建）。

---

## 4. 图元族（8 族 · P1 落地）

时间线 / 对照 / 流程 / 账本铭牌 / 分层架构 / 关系机制 / 叙事块 / 交互。

每族给出：数据契约（JSON）· 渲染实现（CSS 模板或 inline SVG）· 何时**不**用 · 反例。

---

## 5. 与现有规约的关系

| 现有规约 | 关系 |
|---|---|
| `NO-SINGLE-LINE-BLOCKQUOTE-CALLOUT`（v4.18） | 本语法的引述块用 `> [!quote]` 区分，**不冲突** |
| `NO-DOC-META-BLOCKQUOTE`（v4.17） | kicker 不是 blockquote，**不冲突** |
| `NO-FORCE-LOW-QUALITY-IMAGE`（v4.20） | 矢量图元同样是"宁缺毋滥"，图元只在**确有表达价值**时生成 |
| `PATH-G-TYPOGRAPHY-FALLBACK`（v4.20） | Path G 的 SVG 路线在 v4.28 才真正可渲染（此前被转义） |
| `NO-ESCAPED-INLINE-SVG`（v4.28 新增） | 本语法的图形块**必须**原样透传 |

---

## 6. 必读顺序

1. 本文件
2. `optimization-plan-v4.28-2026-12-15.md`（取证 + 路线图）
3. `references/path-g-typography-fallback.md`（Path G 六模式与"SVG 迷宫图"教训）
4. `references/qa-gates.md`（Phase 3 门禁）
