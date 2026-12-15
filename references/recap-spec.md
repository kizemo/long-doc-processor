# recap 产物规格（Recap Spec）· v4.30

> 同一份 `cleaned.md` 出**两份**产物：
> `_final.html`（长文，**行为不变**）与 `_recap.html`（recap，本文件定义）。
> 取证与路线图见 `optimization-plan-v4.28-2026-12-15.md` §3；
> 骨架语义的定义见 `references/editorial-grammar.md`。

---

## 0. 一句话

recap = **同一份素材的第二次表达**：长文求「全」，recap 求「一眼看懂」。
它不是长文的缩写版，而是**重排 + 图元化 + 语义化**后的独立产物。

---

## 1. 为什么必须独立成产物（不是长文的变体）

| 维度 | 长文 `_final.html` | recap `_recap.html` |
|---|---|---|
| 目标 | 完整、可检索、可引用 | 一屏 grasp、可分享、可汇报 |
| 篇幅 | 与 `cleaned.md` 同量级 | 通常 1/5 – 1/3 |
| 内容允许改动 | ❌ 数值/术语零丢失（v4.26 六重守恒） | ✅ 允许删减与改写叙述 |
| 图元策略 | **保留源块**（图插在源块之后） | **`--replace`**（图替换源块） |
| 门禁 | `verify_all.py` + `verify_html.py` + `check_visual_diversity.py` | **`check_recap.py`（独立）** |
| 位图 | 允许（图片帧） | **禁止**（零位图） |
| 交互 | 无 | 无（P3 未授权） |

> ⚠️ **recap 与「六重守恒」在语义上直接冲突** —— 守恒要求零丢失，recap 要求提炼。
> 因此 **绝不能**把 refine 的守恒门禁套到 recap 上（否则 recap 被逼回长文），
> 也**绝不能**把 recap 的零位图规则套到长文上。
> 两套门禁**互不干涉**：长文过它的门禁，recap 过它的门禁。

---

## 2. 骨架语法（recap 的 Markdown 输入约定）

```markdown
> 线下分享 · 实录整理            ← ① kicker（场景标签）：文档首行的纯引用行

# 磁悬浮装备企业：三年融资 26.7 亿 ← ② hero 标题（全文唯一 H1）

这是一份……的融资与转型实录。       ← ③ lede（导语）：H1 之后的第一个段落，3 句以内

<!-- chips: 融资账本 | 转型路径 | 规模化交付 -->   ← ④ chips（关键词胶囊，| 分隔）

## PART A · 钱从哪来：三年融资账本   ← ⑤ PART（章级导航）
### 累计融资 26.7 亿                ← ⑥ module（小节）

正文段落……

> [!quote] 金句                    ← ⑦ 引述块（.q）
> [!note] 细节                      ← ⑧ 旁注（.dim，视觉降级）
> [!insight] 一句话洞察              ← ⑨ 洞察块（.ins）

**关键词**                          ← ⑩ 关键词高亮（.k），每 module ≤3 处
```

| # | 元素 | Markdown 写法 | 渲染类 | 约束 |
|---|---|---|---|---|
| ① | kicker | 首行 `> 文字` | `.kicker` | 全文 ≥1（门禁 R6） |
| ② | hero 标题 | `# 标题` | `.hero-title` | 全文**恰好 1 个** H1 |
| ③ | lede | H1 后首个段落 | `.lede` | ≥1（门禁 R6） |
| ④ | chips | `<!-- chips: A \| B -->` | `.chips` / `.chip` | 可选 |
| ⑤ | PART | `## PART X · 标题` | `.part` + `.part-no` + `.part-sub` | ≥1（门禁 R6） |
| ⑥ | module | `### 标题` | `.module` | ≥1（门禁 R6） |
| ⑦ | 引述 | `> [!quote] …` | `blockquote.q` | 与普通 `>` 区分 |
| ⑧ | 旁注 | `> [!note] …` | `blockquote.dim` | 不得承载唯一信息量 |
| ⑨ | 洞察 | `> [!insight] …` | `blockquote.ins` | 每 module ≤1（门禁 R7） |
| ⑩ | 关键词 | `**词**` | `strong.k` | 每 module ≤3（门禁 R7） |

> `## PART A · 标题` 仍是**可解析的二级标题** ⇒ 照常进目录（锚点可跳转）。
> 目录里显示的是 `part-sub`（标题正文），不是 `PART A` 前缀。

---

## 3. 图元规则

- recap 的图元由 `render_figures.py --replace` 生成：**图替换源块**（表格 / 有序列表 / 年份段落），
  所以 recap 正文里不会同时出现「表格 + 同一张图」。
- 图元契约（5 个 `data-visual-*` 属性 + 图注）见 `references/figure-grammar.md`。
- **溯源硬约束**：`data-visual-source` 必须是**原始长文**（`cleaned.md`）的逐字子串 ——
  即 recap 里的图只能是「原话的可视化」，不能是「改写后的可视化」。
  机器校验在 `check_recap.py` 的 R3。

---

## 4. 流水线（两段式）

**为什么是两段式**：结构判断（怎么分 PART、哪句当导语、哪些内容进 recap）交给 LLM，
工具只做**确定性渲染**（不猜、不改写、不补数据）。

```bash
cd <repo>
SRC=cleaned.md

# ① LLM 重排：cleaned.md → recap.md（骨架语法见 §2；原话必须逐字保留）
# ② 图元化：源块 → 图元（--replace）
python scripts/render_figures.py recap.md recap_fig.md --replace --report recap_fig_report.md
# ③ 渲染：recap 骨架 + 图元 → 单文件 HTML
python scripts/markdown_to_html.py recap_fig.md recap.html --recap
# ④ 独立门禁（不用 refine 的守恒门禁！）
python scripts/check_recap.py recap.html --source $SRC --report recap_report.md
```

产物：`recap.html` —— 单文件自包含（内嵌 CSS、零外链、零位图、零 `<script>`）。

> `markdown_to_html.py` 的 `--recap` 是**可选开关**，默认关闭；
> 不带 `--recap` 时长文 `_final.html` 的输出**逐字节不变**（v4.30 已回归验证）。

---

## 5. 独立门禁（`scripts/check_recap.py`）

| 编号 | 检查 | 判红条件 |
|---|---|---|
| R1 | 零位图 | 全文出现 `<img>` |
| R2 | 图元多样性 | 无图元；或单一 `data-visual-type` 占比 > 60% |
| R3 | 溯源有效性 | 5 属性缺失 / 无 `<figcaption>` / `data-visual-source` 不是原文逐字子串 |
| R4 | 目录锚点 | 目录 href 无对应 id；或全文 id 重复 |
| R5 | 单文件自包含 | 存在外链资源（`src`/`href`/`url()` 指向 `//` 或 `http:`）；或含 `<script>` |
| R6 | 骨架完整 | kicker 缺失 / H1 ≠ 1 / lede 缺失 / PART 缺失 / module 缺失 |
| R7 | 语义块密度 | 单个 module 内洞察 > 1 条，或关键词 > 3 处 |

任一项不过 ⇒ 退出码 1。完整定义见 `references/qa-gates.md`「Phase 4 · recap 产物」。

---

## 6. 与长文的对应关系

| recap 元素 | 长文里的来源 | 约束 |
|---|---|---|
| kicker | 演讲/分享的场景标签 | 人工给定 |
| hero 标题 | `cleaned.md` 的 H1 + 一句定调 | 允许改写，但不得引入新数字 |
| lede | H1 后的首段（常是全文总述） | ≤3 句 |
| chips | 全文主题词 | 由 LLM 提炼 |
| PART | 长文的 `##` 一级章节（可多合一） | 允许合并/重排 |
| module | 长文的 `###` 小节 | 允许合并/重排 |
| 引述 / 旁注 / 洞察 | 长文正文句 | **原话必须逐字**，不得改写 |
| 图元 | 长文的表格 / 列表 / 年份段 | 溯源字段必须是原文逐字子串 |

---

## 7. 反模式

| 反模式 | 为什么错 |
|---|---|
| 拿 `verify_all.py` 的守恒门禁卡 recap | 守恒 = 零丢失；recap = 提炼。二者语义冲突，会把 recap 逼回长文 |
| recap 里放位图 / 外链图片 | 破坏「单文件自包含 + 零位图」，分享时挂图 |
| 图元的 `data-visual-source` 写成「概括句」 | 溯源字段一旦变成装饰，图元就退化成凭空发挥 |
| recap 用 `<script>` 做交互 | P3 未授权；且单文件自包含要求零脚本 |
| 直接改 `markdown_to_html.py` 的默认渲染行为去适配 recap | 会污染长文 `_final.html`；recap 必须是**开关隔离**的独立路径 |
| 一个 recap 里全是同类型图 | 触发 R2；8 族的意义是按表达价值选族 |

---

## 8. 必读顺序

1. 本文件
2. `references/editorial-grammar.md`（正文语义层 + 图形元数据契约）
3. `references/figure-grammar.md`（8 族图元契约）
4. `scripts/markdown_to_html.py`（`--recap` 分支）/ `scripts/check_recap.py`
5. `references/qa-gates.md`「Phase 4 · recap 产物」
