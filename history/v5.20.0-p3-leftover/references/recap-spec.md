# recap 产物规格（Recap Spec）· v5.4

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
| 交互 | 无 | 纯 CSS（v4.31 P3：折叠 / 切换 / 主题，零脚本） |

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
| ⑦ | 引述 | `> [!quote] …` | `blockquote.q` | 与普通 `>` 区分；**每个 module ≥1 个**且逐字来自原文（门禁 R12）；引文质量过 R13（v5.4） |
| ⑧ | 旁注 | `> [!note] …` | `blockquote.dim` | 不得承载唯一信息量 |
| ⑨ | 洞察 | `> [!insight] …` | `blockquote.ins` | 每 module ≤1（门禁 R7） |
| ⑩ | 关键词 | `**词**` | `strong.k` | 每 module ≤3（门禁 R7） |
| ⑪ | 折叠指令 | 标题**下一行**写 `<!-- fold -->` | `details.fig-fold` | 默认展开；`<!-- fold closed -->` 默认收起 |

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
- **标签逐字铁律（v4.34 · D3）**：图元里**看得见的字**（步骤名 / 层名 / 铭牌名 / 节点名 /
  路径节点 / 卡片标题）同样是对原文的**断言**，必须能在原文逐字命中 ——
  **禁止同义改写**（把「先完成单一动作」写成「明确动作」= 图元说错话）。
  原文没有对应措辞 ⇒ **不要造这个词**：换成原文里的字，或**整张图不出**（宁缺毋滥优先于密度）。
  机器校验：`check_visual_diversity.py` V8；recap 侧由 `check_recap.py` R10 转判红。
- **溯源串要完整**：长溯源串（≥40 字符）不得被切到半个词（典型：写源串时硬截 60 字）。
  机器校验：`check_recap.py` R11。
- **流水线可复现契约（v4.35 · F2）** —— 「可复现」必须能被机器判定，不能靠人记得：
  - 每个 module 至少 1 个 `> [!quote]` **逐字引述块** —— 引述块是 recap 骨架里的「原文锚点」；
    没有它，这个 module 在骨架里就没有可回溯的原文；
  - 每个图元的 `data-visual-source` 必须是**流水线输入骨架 md（recap.md）**的逐字子串 ——
    即图的溯源串**必须写在骨架里**（通常取**本 module 引述块里的原句**），
    这样「换机器重跑一遍」能复现出同一张图，而不是只能复现出同一堆字；
  - 图元的溯源串同时 ∈ 原始长文（`cleaned.md`，R3）⇒ 一条串同时钉住「骨架」与「原文」；
  - HTML 的 module 数必须与骨架 md 一致，且每个 module 都渲染出 `<blockquote class="q">`。
  机器校验：`check_recap.py` 的 **R12**（须显式传 `--input-md`；未传 ⇒ SKIPPED）。
- **引文质量契约（v5.4 · P1-4）** —— 引述块同时须是**好引文**：
  - 不得含已知 ASR/领域错词（默认库 `references/asr_corrections.yaml` 与 `scripts/safe_replacements_2.json`，
    项目词表可用 `--quote-terms` 追加）；
  - 长度 8–90 字符；不得以悬空标点（`，；：` 等）或悬空连接词（「然后/因为/但是/的」等）结尾的破碎句；
  - 不得是口癖碎片（「嗯/啊/呃…」开头或「对对对/这个这个」重复），引号括号必须配对；
  - 工具：生成侧用 `scripts/recap_quote_guard.py --pick-from cleaned.md` 选句，
    校验侧用 `--recap recap.md`；机器校验：`check_recap.py` 的 **R13**（与 R12 同开关 `--input-md`；未传 ⇒ SKIPPED）。

---

## 4. 流水线（两段式）

**为什么是两段式**：结构判断（怎么分 PART、哪句当导语、哪些内容进 recap）交给 LLM，
工具只做**确定性渲染**（不猜、不改写、不补数据）。

```bash
cd <repo>
SRC=cleaned.md

# ⓪ 引文质量守卫（v5.4）：先从原长文挑「好引文」候选（错词/破碎句/口癖碎片自动滤掉）
python scripts/recap_quote_guard.py --pick-from cleaned.md --limit 8
# ① LLM 重排：cleaned.md → recap.md（骨架语法见 §2；原话必须逐字保留）
# ② 图元化：源块 → 图元（--replace）
python scripts/render_figures.py recap.md recap_fig.md --replace --report recap_fig_report.md
# ②' 显式契约路线（--spec）：契约的 anchor 定位到骨架里的 `### 标题`，图元插在该标题之后。
#     ⚠️ 必须显式给 --max-figures 20：默认上限 max(12, 密度下限) 会**静默丢弃**第 13 个图元
#     （渲染日志只写 rejected=1，不报错）⇒ 交付物少一张图 ⇒ check_recap.py 的 R9 判红。
python scripts/render_figures.py recap.md recap_fig.md --spec tmp/recap_spec.json --max-figures 20 --report recap_fig_report.md
# ③ 渲染：recap 骨架 + 图元 → 单文件 HTML
python scripts/markdown_to_html.py recap_fig.md recap.html --recap
# ④ 独立门禁（不用 refine 的守恒门禁！）
#    --input-md 传入「流水线输入骨架」⇒ 额外启用 R12（流水线可复现）+ R13（引文质量）
python scripts/check_recap.py recap.html --source $SRC --input-md recap.md --report recap_report.md
# ④' 可选：引文质量单检（R13 已随 --input-md 并入；单独跑便于定位）
python scripts/recap_quote_guard.py --recap recap.md --terms tmp/项目错词.json --report quote_quality_report.md
# ⑤ 可选：总结九段结构门禁（默认 SKIPPED、零回归；模板与 S1–S6 见 §9）
python scripts/check_summary_schema.py recap.html --source $SRC --input-md recap.md \
  --summary-schema --report schema_report.md
```

产物：`recap.html` —— 单文件自包含（内嵌 CSS、零外链、零位图、零 `<script>`）。

> ⚠️ **图元从哪来**：`render_figures.py --replace` 是从 **recap.md 的表格 / 列表**里提图元的 ——
> 所以图元里的标签是什么词，取决于 **① 写 recap.md 时用了什么词**。
> ④ 的 **R10** 会把「标签在原文无依据」的图元逐个点名（figure#N + 命中规则 + 原因），
> 修法是回 recap.md 把标签换成原文里的字，或删掉那张图（宁缺毋滥）。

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
| R8 | 零脚本纪律 | 含内联事件属性（`onclick=` 等）或 `javascript:` URL |
| R9 | 图元密度 | 某个 module 内没有图元 |
| R10 | 图元保真 | 图元错误清单（V7–V11）有命中：数字 / 标签 / 归属 / 单位与原文不符 |
| R11 | 溯源边界 | 长溯源串（≥40 字符）在原文里被词内字符切断（截到半个词） |
| R12 | 流水线可复现 | 骨架 md 有 module 缺 `> [!quote]` 引述块 / 图元 `data-visual-source` 不是骨架 md 的逐字子串 / 引述块不是原文逐字 / HTML 的 module 数与骨架 md 不一致（须传 `--input-md`；未传 ⇒ SKIPPED） |
| R13 | 引文质量 | 引述块含已知错词 / 过短或过长（8–90 字符外）/ 破碎句（悬空标点或连接词结尾）/ 口癖碎片 / 引号括号不配对（须传 `--input-md`，可加 `--quote-terms`；未传 ⇒ SKIPPED） |
| R14 | 强调密度 | 强调块字数（`blockquote.q` + `blockquote.ins` + `div.fig-insight`）/（强调 + 叙述）字数 > 55%；强调+叙述总字数 < 400 ⇒ SKIPPED（不判红） |
| R15 | 重复度 | 同 module 强调块两两 / 强调块 vs 叙述段 / 跨 module 强调块两两出现字符级近重复（SequenceMatcher ≥ 0.75 或 bigram Jaccard ≥ 0.60） |

任一项不过 ⇒ 退出码 1。完整定义见 `references/qa-gates.md`「Phase 4 · recap 产物」。

---

## 6 · 交互层（v4.31 P3 · 纯 CSS，零脚本）

**为什么坚持纯 CSS**：recap 是**可分享的单文件**（微信/邮件转发、PDF 导出、移动端阅读）。
一旦引入 `<script>`，R5「单文件自包含」的核心语义（零外链 + 零脚本）就被破坏，
且部分渠道会剥离脚本 ⇒ 交互静默失效、读者以为坏了。
⇒ 交互能力全部用 **`<details>` / `:checked` / `:has()`** 实现，**R5 一行不改**，
另加 **R8 零脚本纪律**兜底（禁内联事件属性与 `javascript:` URL）。

| 交互 | 载体 | 触发方式 | 备注 |
|---|---|---|---|
| 折叠 PART / module | `details.fig-fold` | 点标题 | 标题进 `<summary>`；`<!-- fold -->` 指令 |
| 目录展开收起 | `details.toc-fold` | 点「目录」 | 内层仍是 `<div class="toc">` ⇒ R4 不受影响 |
| 明暗主题 | `input.rc-theme-input` + `:has()` | 点右上角按钮 | 暗色只改 RECAP_CSS 变量层 ⇒ 长文输出逐字节不变 |
| 双态切换 | `figure.fig-toggle` | 勾选 label | `.tg-on` / `.tg-off` 两态，纯 CSS 显隐 |

**折叠指令**（写在标题下一行）：

```markdown
### 累计融资 26.7 亿
<!-- fold -->

正文……
```

渲染为 `<details class="fig-fold" open><summary><h3 class="module" …>…</h3></summary>…</details>`；
`<!-- fold closed -->` 则默认收起。PART（`##`）与 module（`###`）都支持，可嵌套。

**切换图元契约**（原始 HTML 块，走既有透传）：

```html
<figure class="fig-toggle" data-visual-id="tg-1" data-visual-type="切换"
        data-visual-title="…" data-visual-relation="传统|新" data-visual-source="原文逐字">
  <input type="checkbox" id="tg-1-input">
  <label for="tg-1-input">切换到「新做法」</label>
  <div class="tg-off"><p>…旧状态…</p></div>
  <div class="tg-on"><p>…新状态…</p></div>
  <figcaption>图注</figcaption>
</figure>
```

**明确不做**（需要脚本状态机，本轮划线）：

- 真·试算滑杆（读者自己算）—— 纯 CSS 只能做多档预设切换；
- 对话逐句重放 —— 纯 CSS 只能做整块折叠。

若日后确有场景，须走「放宽 R5 + 脚本白名单审计」的**独立提案**，
不得在本路线下悄悄塞 `<script>`（R5/R8 会判红）。

**已知限制**：暗色模式下 inline SVG 图元仍是浅色（SVG 内部填色不跟随 CSS 变量）；
`:has()` 需 2023 年后的浏览器（Chrome/Edge 105+、Safari 15.4+、Firefox 121+）。

---

## 7. 与长文的对应关系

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
| 图元溯源串 | **recap 骨架（recap.md）里的原文片段**（通常取本 module 引述块原句） | 必须是骨架 md 的逐字子串（R12）⇒ 同一张图可被复现 |

---

## 8. 反模式

| 反模式 | 为什么错 |
|---|---|
| 拿 `verify_all.py` 的守恒门禁卡 recap | 守恒 = 零丢失；recap = 提炼。二者语义冲突，会把 recap 逼回长文 |
| recap 里放位图 / 外链图片 | 破坏「单文件自包含 + 零位图」，分享时挂图 |
| 图元的 `data-visual-source` 写成「概括句」 | 溯源字段一旦变成装饰，图元就退化成凭空发挥 |
| 图元标签写成「概括词」而不是原文词 | 标签是读者看到的**断言**；同义改写 = 图元说错话（R10 判红） |
| 溯源串硬截断到半个词 | 截断的溯源串不完整，也可能把半个词带进图元（R11 判红） |
| recap 用 `<script>` 或内联事件做交互 | R5 判红（禁 `<script>`）、R8 判红（禁 `onclick=` / `javascript:`）；P3 走纯 CSS |
| 直接改 `markdown_to_html.py` 的默认渲染行为去适配 recap | 会污染长文 `_final.html`；recap 必须是**开关隔离**的独立路径 |
| 一个 recap 里全是同类型图 | 触发 R2；8 族的意义是按表达价值选族 |
| 图元溯源串只保证「在 cleaned.md 里逐字」 | 那只钉住了**原文**，没钉住**骨架** —— 换机器重跑流水线时，骨架里没有这句就复现不出同一张图（R12） |
| module 只有正文、没有 `> [!quote]` 引述块 | 该 module 在骨架里没有原文锚点 ⇒ 无法端到端复现（R12） |
| 引述块直接粘 ASR 原始句（错词/口癖/半句） | 引文是 recap 的原文锚点，坏引文会把错词带进成品（R13 判红）；生成前用 `recap_quote_guard.py` 过滤 |

---

## 9. 总结 schema 模板与结构门禁（v4.36 · S1–S6）

> 把「分类→标题→总述→流程图→分节要点→指标卡→判定分支→洞察→收束」九段落进 recap **既有骨架**：
> 零新版式（不加 class、不加图族），只给一张映射表 + 一个默认关闭的门禁脚本 `scripts/check_summary_schema.py`。
> 来源草案：`docs/evidence/summary-schema-template-and-gate-draft-2026-12-26.md`（§3 模板 / §4 规则）。

### 9.1 九段 → recap 骨架映射

| # | 段名 | recap 载体 | 判定（S2） |
|---|---|---|---|
| 1 | 分类 | 首个 `div.kicker`（首行 `> 文字`） | 1–12 字 |
| 2 | 标题 | 唯一 `h1.hero-title`（`# 标题`） | 恰好 1 个 |
| 3 | 总述 | H1 后首个 `p.lede` | 非空（>120 字只记 NOTE） |
| 4 | 流程图 | 流程族图元（`流程` / `步骤卡` / `闭环流程`） | 至少 1 张 |
| 5 | 分节要点 | `h3.module` ≥3；每段正文非空 + `> [!quote]` 非空 + 去图/引述后仍有正文 | 全部满足 |
| 6 | 指标卡 | 账本铭牌族图元 | 至少 1 张 |
| 7 | 判定分支 | 分支卡族图元 | 至少 1 张 |
| 8 | 洞察 | `> [!insight]`（`blockquote.ins`）或 `div.fig-insight` | 至少 1 条 |
| 9 | 收束 | 最后两个顶层块之一：`blockquote.ins` / `blockquote.dim`（`> [!note]`）非空或非空 `<p>` | 命中且记 `closing_pos` |

### 9.2 模板骨架（骨架 md，逐字取原文）

```markdown
> 分类标签

# 结论性标题（全文唯一 H1）

一句总述（≤120 字）。

<!-- chips: 关键词A | 关键词B -->

## PART A · 分组标题

### 分节要点一
正文段……
> [!quote] 原文逐字句（同时作为图元的溯源串）

### 分节要点二
……

### 分节要点三
……
> [!quote] 原文逐字句
> [!insight] 一句话洞察
> [!note] 收束句
```

### 9.3 `--spec` 图元契约（最小三图：流程 / 指标卡 / 分支）

```jsonc
{
  "figures": [
    {
      "id": "flow-xxx",
      "type": "流程",
      "shape": "流程｜编号步骤",
      "anchor": "### 分节要点一",
      "title": "结论性短标题",
      "relation": "一句关系/结论",
      "caption": "（可选）单位/时间/约数说明；无可写留空",
      "insight": "1–2 句提炼",
      "source": "原文逐字句（同时写在骨架的 quote 里）",
      "data": { "steps": [ { "label": "原文步骤1" }, { "label": "原文步骤2" }, { "label": "原文步骤3" } ] }
    },
    {
      "id": "ledger-xxx",
      "type": "账本铭牌",
      "shape": "账本铭牌｜数值铭牌",
      "anchor": "### 分节要点二",
      "title": "…", "relation": "…", "caption": "…", "insight": "…",
      "source": "原文逐字句",
      "data": { "plaques": [
        { "value": "10 条计划", "label": "原文标签" },
        { "value": "8", "label": "原文标签" },
        { "value": "9.8", "label": "原文标签" }
      ] }
    },
    {
      "id": "branch-xxx",
      "type": "分支卡",
      "shape": "分支卡｜对照分支",
      "anchor": "### 分节要点三",
      "title": "…", "relation": "…", "caption": "…", "insight": "…",
      "source": "原文逐字句（含分支标题/描述）",
      "data": { "cards": [
        { "title": "原文分支A", "desc": "原文短句", "tag": "…", "tone": "no" },
        { "title": "原文分支B", "desc": "原文短句", "tag": "…", "tone": "ok" }
      ] }
    }
  ]
}
```

- 字段口径与各族 `data` 必填键 / 最小规模：`references/figure-contract.md` §1 / §2.1。
- **`source` 用单串**（多段 `sources` 用 `" / "` 拼接后通常不在骨架 md 里，R12 判红）。
- 分支卡的 `fig-br-h`（无则 `fig-br-d`）去空白后须逐字出现在该图 `data-visual-source` 中（≥2 条，S5）。
- 同模块多图必须锚**不同**行（同一 anchor 行放多图会重复输出该行）。
- 缺项若原文无逐字依据：写 `<!-- schema-waiver: <段名> | <理由> -->`（HTML 或骨架 md 均可，按「段名+理由」去重）。
- `caption` 与 `insight` 只写读者看得懂的内容：`caption` 仅在需要时写单位/时间/约数（无则留空）；两者都**不得写笔记处理过程 / 溯源口吻**（「口径：…」「本图无数值换算」「文字均取自原文」「均为文中数值」「把原文原句拆成可视化结构…」等，V19 判红）。

### 9.4 门禁脚本（默认关闭、零回归）

```bash
python scripts/check_summary_schema.py recap.html --source cleaned.md --input-md recap.md \
  --summary-schema --report schema_report.md
```

- **未传 `--summary-schema`** ⇒ 报告首行 `summary schema: SKIPPED`，退出码 0（旧 recap 零回归）。
- 传开关 ⇒ 报告首行 `summary schema: ENABLED`，执行 S1–S6：

| 编号 | 管什么 | 判定 |
|---|---|---|
| S1 | 最低硬门槛 | 四类（流程族 / 指标卡 / 判定分支 / 洞察）至少命中 1 类；门槛：流程族 ≥3 步、账本铭牌 ≥3 铭牌、分支卡 ≥2 卡、洞察非空 |
| S2 | 九段判定 | 见 §9.1；缺项有有效 waiver ⇒ `WAIVED` 不计 FAIL；waiver 理由为空或总数 >2 ⇒ FAIL |
| S3 | 顺序与归属 | 流程 fig 在全部 ledger/branch fig 之前；分支 fig 在收束块与最后一个 `blockquote.ins` 之前；结构 fig 归属前一个 `h3.module`（不得无归属；≥2 张不得全挂同一 module）；收束块 ∈ 最后两个顶层块 |
| S4 | 多样性 | present 族 ≥2 时 distinct family <2 ⇒ FAIL；同族多图 `design` 重复 ⇒ FAIL；单一族占比 >0.6 ⇒ FAIL |
| S5 | 联动 | 子进程调 `check_recap.py` 与 `check_visual_diversity.py`，任一非 0 ⇒ FAIL；分支卡标题逐字溯源 ≥2 条不满足 ⇒ FAIL |
| S6 | 报告与退出码 | 固定三段（S1 / S2 / S3–S5）+ notes + 结论；全 PASS/WAIVED ⇒ 0，任一 FAIL ⇒ 1；输入文件不存在 ⇒ 2 |

---

## 10. 必读顺序

1. 本文件
2. `references/editorial-grammar.md`（正文语义层 + 图形元数据契约）
3. `references/figure-grammar.md`（8 族图元契约）
4. `references/figure-contract.md`（契约族 24 族 / `data` 字段 / `--spec`）
5. `scripts/markdown_to_html.py`（`--recap` 分支）/ `scripts/check_recap.py` / `scripts/check_summary_schema.py`
6. `references/qa-gates.md`「Phase 4 · recap 产物」
