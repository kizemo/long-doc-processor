# Phase 2.7 · LLM 精炼阶段（refine_stage）

> 适用：正文已经净化 / 通顺化 / 结构重排 / 长文体改写之后，用户仍然嫌**口语化重、罗嗦、
> 长段落不分层**的阶段。脚本：`scripts/refine_stage.py`。

> **顺序硬约束（v5.6）**：同一轮必须按 **S1 语境误听审查（`scripts/asr_context_audit.py`）→ S2 分组小标题（`scripts/group_headings.py`）→ `--mode chunk` → `--mode long`** 执行。
> - **S1 在最上游**：改词必须发生在配图 / recap 选引文 / 图元锚定**之前**，否则引文与 `source` 逐字锚定全部失效；
> - **S2 在 chunk 之前**：chunk 模式把 H4 当受保护片段且禁止新增标题（§2/§3 守恒校验），先精炼后分组会被打回；
> - **`--mode chunk` 是全量精炼，不可跳过**：只跑 `--mode long` 只压缩超长段，**不改写口语句式**（这是「口语化没被处理」的直接原因）；
> - 收尾必跑 `scripts/check_quality_gates.py`（G20 疑似误听 / G21 单节段落数 / G22 口语残留）。

---

## 1. 为什么需要这一阶段

脚本化的净化只能删噪声，**改不了表达质量**。用户对「一稿仍像口语实录」这类反馈，
唯一有效的解法是把正文交给大模型做**文字层面的重写**，而把「不能丢什么」交给脚本守住。

两个模式对应两种剩余工作量：

| 模式 | 触发时机 | 做什么 | 典型规模 |
|---|---|---|---|
| `--mode chunk` | 第一次精炼（全量） | 按 H2/H3 切块，去口语 / 拆长段 / 列表化 / 结论先行 | 20–30 块 |
| `--mode long` | 全量精炼之后仍有长段 | 只压缩仍超长的散文段落 | 0–5 段 |

> **口径提醒**：统计「长段落」时，**段落 / 列表项 / 表格行必须分开计数**。
> 用「空行切块」整体算长度时，一个 6 条的列表组会被算成一个 400 字的"超长段落"，
> 导致「还有 11 个长段落」这种**假警报**。正确口径：散文段单独数、列表按项数、
> 表格行不参与（表格天然长）。

---

## 2. 受保护片段（不可改）

- **H4 标题**：逐字保留，顺序不变，不得把正文挪到别的小节下；
- **表格**：整块抽出成 `[[TABLE_n]]` 占位符送出，返回后**原样贴回**（保证表格逐字不变）；
- **受保护片段的顺序**：校验时按「集合 + 顺序」逐项比对。

---

## 3. 守恒校验（六项）

任一不过 → **带问题重试一次** → 仍不过 → **回退原文**（绝不静默丢信息）。

| # | 校验 | 判定 |
|---|---|---|
| 1 | 数值 token | 输入里每个数字都必须出现在输出里（不得换算单位、不得改写成另一个数） |
| 2 | 关键术语 | 业务词表命中项必须仍在（词表可用 `--terms-file` 追加） |
| 3 | 受保护标题 | H4 集合与顺序逐字一致（chunk 模式） |
| 4 | 表格占位符 | `[[TABLE_n]]` 全部还在（chunk 模式） |
| 5 | 禁用词 | 课堂框架词（课程/讲师/讲课/课堂/授课/同学们/学员/分享者/答疑）与口语填充词零命中 |
| 6 | 长度 | long 模式：输出每段 ≤ `--limit` 字，且不得比原文长 |

---

## 4. 改写要求（写进 prompt 的要点）

1. **去口语**：删语气词、口头禅、铺垫、重复表述；「我觉得/你知道/大家」式叙述改直接陈述；
2. **提炼核心点**：一个长段承载多个要点 → 拆 1–3 短段，或用 `- ` 列表（每条 20–40 字、独立成立）；
3. **结构化**：结论先行（段首 `**加粗短语**`，每段最多一处）、因果显式写、并列步骤用 `1. 2. 3.`；
4. **精炼**：删冗余修饰，但不得因此丢信息点；
5. **保留人称**：原文的「我／我们」是作者自述，属于内容本身，不要删；
6. **长度**：普通段 1–3 句；超过 `--limit` 字的段落必须拆开或转列表；
7. **词法冻结（v5.8 硬约束）**：净化 / 重组阶段**不得引入原文未出现的品类、品牌、名词**；
   只能使用原文词、`tmp/lexicon_lock.json` 锁表词或通用词；**不得把「XX款 / XXX」改写成同音新词**
   （如把「毛利率」类的句子平滑成不存在的「毛利衫」）。改写前对照 `tmp/lexicon_lock.json`
   的 `protected_terms` / `wrong_terms` / `paraphrase_ok`；后段新增的低频词必须可解释，
   由 `scripts/lexical_fidelity_audit.py` 审计并进 G20b / G23（见 `references/qa-gates.md`）。

---

## 5. 命令

```powershell
$env:LDP_LLM_MODEL='qwen4-max'
Set-Location '<项目>/tmp'
# ① S1 语境误听审查（最上游：改词先于任何改写 / 配图 / recap 选引文）
& python '<SKILL>/scripts/asr_context_audit.py' --src '.\<stem>_transcript_raw.md' --dst '.\<stem>_asr_fixed.md' --report '.\asr_fix_report.md' --todo '.\asr_todo_listen.md' --candidates-out '.\asr_candidates.json' --terms-file '.\project_terms.txt' --project-corrections '.\asr_corrections.yaml' --note '.\ai_note\frame_text.txt' --workers 4
# ①.5 词元台账 + 词法保真审计（v5.8：交付前必跑；对照 raw/AI 笔记/术语表拦自造词）
& python '<SKILL>/scripts/lexicon_lock.py' --raw '.\<stem>_transcript_raw.md' --note '.\ai_note\frame_text.txt' --terms '.\project_terms.txt' --out '.\lexicon_lock.json'
& python '<SKILL>/scripts/lexical_fidelity_audit.py' --cleaned '.\<stem>_clean.md' --raw '.\<stem>_transcript_raw.md' --note '.\ai_note\frame_text.txt' --terms '.\project_terms.txt' --lock '.\lexicon_lock.json' --report '.\lexical_report.md' --candidates-out '.\lexical_candidates.json'
# ①.6 单位保真审计（v5.9：交付前必跑；对照 raw/AI 笔记拦「66.8万→66.8万元」单位误转换）
& python '<SKILL>/scripts/unit_fidelity_audit.py' --cleaned '.\<stem>_clean.md' --raw '.\<stem>_transcript_raw.md' --note '.\ai_note\frame_text.txt' --report '.\unit_report.md' --json '.\unit_candidates.json'
# ② S2 分组小标题（必须在 chunk 之前；输入为结构重排后的 md）
& python '<SKILL>/scripts/group_headings.py' '.\<stem>_restructured.md' '.\<stem>_grouped.md' --report '.\group_headings_report.md' --terms-file '.\project_terms.txt' --workers 4
# ③ 全量精炼 chunk → long
& python '<SKILL>/scripts/refine_stage.py' --mode chunk --src '.\<stem>_article.md' --dst '.\<stem>_refined.md' --report '.\refine_report.md' --workers 6
& python '<SKILL>/scripts/refine_stage.py' --mode long  --src '.\<stem>_refined.md' --dst '.\<stem>_refined2.md' --report '.\refine2_report.md' --limit 120
```

**单位冻结（v5.9）**：净化/语义/重组/精炼阶段**不得把原文裸「X 万」擅自补成「万元 / 万人」**；成品中的「数值 + 单位」必须与转写原文或 AI 笔记同量级一致（`万元↔万人`、`亿元↔亿人` 互斥，不能互窜）；「X 万元的人群资产 / X 万人的人群资产」类固定搭配以 raw 中该数值出现次数最多的单位为准。交付前必跑 `unit_fidelity_audit.py` 生成 `tmp/unit_report.md`，`high / unit_conflict` 未处置进 G24 判红；金额语境（支出/利润/金额…）降为待确认不误杀。

后端：脚本走技能自带的 `_llm_vision.call_vision(prompt, [], model=...)`。
要用别的后端（OpenAI 兼容端点等），**先把 `_llm_vision.call_vision` 换掉再调用本脚本**。

---

## 6. 踩过的坑

1. **占位符格式化**：写 `f"[[TABLE_%d]]" % t` 会把 f-string 结果再套一层 `%` 格式化，
   对含表格的块必抛 `TypeError: %d format: a real number is required, not str`。
   正确写法：`"[[TABLE_%d]]" % i`。
2. **异常分支必须贴回表格**：LLM 调用失败时，异常分支也要把表格占位符还原，否则正文丢表。
3. **失败状态别被覆盖**：`status=error` 必须在 fallback 逻辑之前判定，否则异常被静默吞掉。
4. **H4 不能从送模型的正文里剔掉**：剔掉后 H4 校验必然失败；H4 应留在正文里并参与受保护集合。
5. **加粗会被模型丢掉**：原文段首 `**加粗主旨**`，模型改写后常把 `**` 去掉。
   这是**格式守恒**问题，不是文字判断 → 脚本用 `restore_bold()` 机械补回；
   补的时候必须先收敛 `****X****` 这种重复加粗，且**不要给已经在加粗范围内的词再加一层**。
6. **别用「空行切块」当长段落口径**（见 §1 口径提醒）——会得到假的长段落清单。

---

## 7. 收口后必跑

```powershell
& python '<SKILL>/scripts/verify_all.py' '<OUT>/<stem>_cleaned.md' --html '<OUT>/<stem>_final.html'
& python '<SKILL>/scripts/verify_html.py' '<OUT>/<stem>_final.html'
& python '<SKILL>/scripts/check_no_markdown_corruption.py' '<OUT>/<stem>_cleaned.md' --html '<OUT>/<stem>_final.html'
```

外加**守恒体检**：精炼前后逐项比对数值 token 与关键术语，缺失必须为 0（口径见 `qa-gates.md` Phase 2.7）。

---

## 8. 人工通读工序（v4.27 新增 · 不可省略）

> **核心不变量：机器守恒 ≠ 人读得通。**
> §3 的六重守恒只保证「东西没丢」（数值/术语/标题/表格/禁用词/长度），
> **不保证**「每句话读起来比原来更好」。压缩过度会产生**「守恒但读着别扭」**的句子，
> 机器**无法判定**这类问题 ⇒ 必须补一道**人工通读**。

### 8.1 通读清单（4 类症状 + 半句）

| # | 症状 | 判定要点 | 典型表现 |
|---|---|---|---|
| 1 | **指代悬空** | 「这个 / 它 / 该指标 / 此类」**没有明确对象** | 上一句没有可指代之物，或指代跨越了被删掉的句子 |
| 2 | **成分残缺** | 「包括 / 比如 / 如下 / 以下」后面**没有内容** | 冒号后本该有列表却空了；「包括」后直接句号 |
| 3 | **并列项残缺** | 并列项**缺一**、或某项**只剩半句** | 三项里只剩两项；某项从中间被截断 |
| 4 | **因果链断裂** | 「因为…」的结论与前提**对不上**，或只剩「因为」没有「所以」 | 结论跳跃；理由被删但结论还在 |
| 5 | **半句**（附带） | 句子在**逗号 / 顿号**处被截断 | 行尾以 `，` `、` 结尾且语义未完 |

> 前 4 类在压缩率高的段落（被改成列表的段落）**最集中**。

### 8.2 判定分层（关键）

必须**分成两层**，不要把所有不顺都当成缺陷：

- **真缺陷** —— 一个**不了解原始录音背景**的普通读者读起来会**卡住 / 误解**。这类**要改**。
- **可选润色** —— 只是措辞偏好、行业口语，读得通。**不改**，单列一节、量级从轻。

> 混淆这两层会毁掉通读的可信度：把可接受的行业口语也报成缺陷，报告就没人信了。

### 8.3 抽样口径

- **全量**：本轮改动最集中的段落（被压缩过的、被列表化的、新增小结的）**逐句**读；
- **抽读**：未改动的段落按章节抽读（每章 ≥ 2 段）；
- **必读清单（v5.7 硬约束，漏读即视为 S5 未完成）**：报告必须逐条列读并给结论——
  ① 全篇第一段；② 每章 H2 导语（首个正文块）；③ 每个 S2 新增小标题下的首段；
  ④ S1 改词所在句。每条附行号 + 摘录 + 结论（可用 `scripts` 小工具批量抽取，人工逐条核对）。

### 8.4 报告落盘

`tmp/semantic_review_<YYYY-MM-DD>.md`，每条问题必须给：
**行号 ｜ 原句摘录（≤60 字）｜ 症状类别 ｜ 为什么是问题 ｜ 具体替换文本**（不要写「建议润色」这种空话）。

最后给**结论一行**：整体能否交付 / 必须修的条目数 / 可选润色条目数。

### 8.5 机器能做什么、不能做什么

- ✅ 机器**筛**：正则可筛出「指代悬空」「成分残缺」「行尾半句」的**候选**（见 `scripts/check_long_paragraphs.py` 之外的粗筛脚本）；
- ❌ 机器**不能判**：「这句话语义是否通顺」「并列项是否真的缺了」—— 必须人判。

