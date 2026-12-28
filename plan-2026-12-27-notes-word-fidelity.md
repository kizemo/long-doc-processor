# 计划：笔记词法保真（自造词 / 同音误听闭环）— v5.8

- 制定日期：2026-12-27
- 状态：**T0–T7 完成（2026-12-27；commit `0e33cd1` 已 push 到 origin/main、5 部署点同步 mismatch=none）**；追加：旧管线测试修复完成（2026-12-27，未入库，见 handoff §AI）；原定稿说明「待新会话执行（仅取证与计划）」已过时。
- 触发：用户反馈「品位收割」应为「品类收割」；「毛利衫」是不存在的词（推测 T恤衫/羊毛衫类）。要求分析根因、优化方案、制定计划，并**沉淀进 skill**。
- 前置状态：v5.7 已收口（`plan-2026-12-27-v57-notes-quality.md` §八）；仓库 HEAD `2ff8605`，Phase A/B 改动**未 commit / 未 push**，5 个部署点**未同步**。
- 阅读顺序（新会话）：本文件 → `plan-2026-12-27-v57-notes-quality.md` §八 → `handoff-2026-12-25-ai-recorder-v5.md` §AF/§AE/§AB → `references/refine-stage.md`、`references/qa-gates.md`、`references/asr_corrections.yaml`。

---

## 一、取证结论（盘上回读，2026-12-27）

### 1.1 两个词在各产物的分布

| 文件（绝对路径省略公共前缀） | 品位收割 | 品类收割 | 毛利衫 | 帕品类 |
|---|---:|---:|---:|---:|
| `G:\study\2026-12-26_三胖_全店布局\output\三胖_全店布局_cleaned.md` | 10 | 3 | 2 | 1 |
| `…\output\三胖_全店布局_final.html` | 11 | 6 | 2 | 1 |
| `…\output\三胖_全店布局_recap.html` | 1 | — | 10 | — |
| `…\tmp\三胖_全店布局_clean_v57.md` | 4 | 3 | 2 | 1 |
| `…\tmp\recap_v57.md` | 0 | — | 2 | — |
| `…\tmp\recap_spec_v57.json` | 1 | — | 8 | — |
| `…\tmp\longfig_spec_v57.json` | 5 | — | — | — |
| `…\tmp\part2_transcript_raw.md`（ASR 转写原文） | 3 | 0 | **0** | 1 |
| `…\tmp\ai_note\frame_text.txt`（AI 录音笔对照） | 0 | **2** | 0 | 0 |

要点：
- 「品位收割」源头在 **ASR 转写**（`part2_transcript_raw.md` 01:03:32 附近：「帕品类收购 … 年轻人 … 叫他品位收割」），但同批正确词「品类收割」也在（`品类收割` 3 处），说明同一课程里正确读音出现过、ASR 认错了另一处；且用户自己的 AI 录音笔对照文本用的是正确词「品类收割」（2 次）——**证据充分却未被采用**。
- 「毛利衫」在转写原文里 **0 次**，最早出现在 `三胖_全店布局_prep.md`（2 次），之后一路传播到 `refined` / `restructured` / `clean_v57` / `recap_v57.md` / `recap_spec_v57.json`（8 处）→ 它是**后段润色/重组阶段的产物**（ASR 原句被平滑成不存在的词），不是原始听写词。

### 1.2 为什么漏过现有机制

1. **候选已挖出、LLM 已判 high，却仍没修**（`…\tmp\asr_candidates.json`）
   - `{"from": "品位收割", "count": 4, "triggers": ["near_term"], "suggestions": ["品类收割"]}`
   - `asr_todo_listen.md` 里判定：`待回听 | 品位收割 | 品类收割 | 4 | … | high | 上下文将其解释为“帕品类收购”…应为“品类收割”的听写错误`。
   - 同批 `第四波收割` 也 high / 待回听。
   - 原因：`scripts/asr_context_audit.py` 的「应用门槛」要求硬证据=已知规则 / 术语表命中 / AI 笔记逐字出现 / 同音近邻且证据句逐字来自语境窗口；「靠上下文推理得出」的 high 不算硬证据 → 落入「待回听」。
2. **替换跳过标题行**
   - 现有规则：替换只发生在正文，标题行、代码块不动。`#### 12.1.1 品位收割` 因此必留，且目录/图元/recap 都引用它。
3. **待回听不进 G20，G20 只认静态错词表**
   - `scripts/check_quality_gates.py` G20 = 已知错词表命中 + todo 中「必须修」的词命中。
   - 「待回听」不进 G20 → 整批 high 置信未修词对门禁**完全透明**。
   - 「毛利衫」不在 `references/asr_corrections.yaml`、不在 `scripts/safe_replacements_2.json`、不在项目 `tmp\asr_corrections.yaml` → G20 天然 0 命中。
4. **缺少「词表外新词」的通用探测器**
   - 现有触发器（known_rule / near_term / low_freq_numeric / cooccur_anomaly）都以「已有词表 / 已有术语」为锚；新造词「毛利衫」没有锚点，永不入候选。
   - 环境依赖：`pypinyin` 可用，`jieba`、`opencc` 缺失（方案按此实现，不新增重依赖）。
5. **下游放大**：`recap_quote_guard.py` / `check_recap.py R13` 只查已知错词库；`figspec_long/recap` 文案与引文直接取自 cleaned → 错词进入图元（longfig_spec_v57 品位收割 5 处、recap_spec_v57 毛利衫 8 处）与摘要引文（recap.html 毛利衫 10 处）。

### 1.3 根因归纳（三条，缺一不可）

- **R1 门槛 + 豁免漏洞**：高置信误听因「证据形态不满足硬证据」被降级到待回听；标题行豁免为残留兜底。
- **R2 未知未知（unknown unknowns）无探测器**：G20 是白名单反查；不在词表里的自造词全链路无感。
- **R3 无词元台账、无回流**：确认修正不回写词表；后段 LLM 净化/重组可以再造新词；下游 recap/图元无词法校验。

---

## 二、优化方案（五层，全部沉淀进 skill）

原则：**可读性已在 v5.6/v5.7 基本解决，v5.8 只打「词法保真」一条线**；确定性脚本判坏信号 + LLM 只做判定，不把判断权让给「人工回听」（保留回听出口但不再静默放行）。

### 层 1：词元台账 `lexicon_lock`（新脚本 `scripts/lexicon_lock.py`）

- 输入：`transcript_raw.md`、`ai_note/frame_text.txt`（有则）、项目术语表 `tmp/project_terms.txt`、内置 `references/asr_corrections.yaml`、通用词白名单（沿用 `refine_stage` 词表 + 常用词兜底）。
- 输出：`tmp/lexicon_lock.json`
  - `protected_terms`: 允许出现在成品里的低频/专有词（来源标注：raw / ai_note / terms / builtin）
  - `wrong_terms`: 已确认错词 → 正词
  - `paraphrase_ok`: LLM 合法改写产生的通用词（白名单）
- 下游每阶段（clean → refined → restructured → figspec → recap）产出一份「**新词增量**」清单；任何未在 lock 或通用词白名单里的低频词必须可解释。

### 层 2：修 `scripts/asr_context_audit.py`（证据门槛 + 标题 + 分级）

1. **同音判定换用 pypinyin**：无声调 + 模糊音归一（zh↔z、ch↔c、sh↔s、n↔l、in↔ing、en↔eng、ang↔an），替代纯编辑距离；命中近音且与语境解释一致即可作为硬证据之一。
2. **硬证据口径放宽为「满足 2 源一致」**：
   - 源 A：AI 笔记逐字出现（目标词出现在 AI 笔记里，不要求整句）；
   - 源 B：已知词表/术语表命中；
   - 源 C：同音近邻且语境自洽（上下文出现正词或其拆解，如「怕品类收购」「品类收割」）；
   - 源 D：转写原文同音词对齐（同读音不同字）；
   - ≥2 源 → 自动替换；1 源 high → 「必须修（待确认）」而非「待回听」。
3. **标题行允许替换**：`^#{1,6}\s` 行参与 from→to 替换（不碰 # 数量/编号；替换后由 `add_fig_index`/`verify_html` 复验锚点）。
4. **分级术语统一**：`待回听` 细分为 `必须修`（high+≥2 源）与 `待确认`（high+1 源）；均写进 `asr_todo_listen.md`，并**全部进 G20b**。
5. 保留出口：人工/项目可在 `tmp/asr_corrections.yaml` 标 `keep: true` + `reason`，门禁豁免该词（带审计可见性）。

### 层 3：新增自造词审计 `scripts/lexical_fidelity_audit.py`

解决「毛利衫」这类 unknown unknowns：

- **候选触发（确定性）**：
  1. `novel_lowfreq`：成品中低频（出现 ≤3）的 2–5 字中文组合，不在 lock/白名单；
  2. `not_in_source`：在 `transcript_raw` + AI 笔记 + 术语表中 0 命中（整词或核心双字）；
  3. `pinyin_near_source`：与 raw 中某词**同音/近音**（pypinyin 比对）或与正词编辑距离 ≤1；
  4. `llm_introduced`：句级 diff 显示该词是后段（polish/restructure）相对上一阶段**新增**的。
- **LLM 判定**（复用 `_llm_vision.call_vision` 或现有 `_llm_step_v56.py` 入口，给出 from/to/confidence/evidence/reason）。
- **输出**：`tmp/lexical_report.md`（表格：候选 | 类型 | 出现数 | 建议正词 | 证据等级 | 处置）与 `tmp/lexical_candidates.json`。
- **处置**：≥2 源 → 自动替换（正文+标题）；1 源 → 必须修；0 源 high → 改写为不含自造词的等义句（**禁止保留无源自造词**）；不确定 → 待确认。
- **依赖**：只用 `pypinyin`（已可用），不引入 jieba/opencc。

### 层 4：门禁升级 `scripts/check_quality_gates.py` + `verify_all.py`

- **G20a**（原 G20）：已知错词表命中 = 0（**含标题行**）。
- **G20b**（新）：`asr_todo_listen.md` / `lexical_report.md` 中「必须修」「待确认」未裁决词在正文或标题命中 = 0（出现即 FAIL，迫使交付前处理）。
- **G23**（新）：`lexical_report.md` 中「高置信未处置」候选 = 0；允许 `keep` 豁免并显示计数。
- 同步 `scripts/recap_quote_guard.py`：错词库除内置表外，额外吃 `lexicon_lock.json` 的 wrong_terms，使 recap / figspec 引文在生成侧就被拦。
- `verify_all.py` 挂新规则；新增 pytest。

### 层 5：生成侧约束 + 文档沉淀（必须落进 skill）

- `references/refine-stage.md`：新增「词法冻结」硬约束——净化/重组阶段**不得引入原文未出现的品类/品牌/名词**；只能使用原文词、锁表词或通用词；不得把「XX款/XXX」改写成同比新词；改写前对照 `lexicon_lock.json`。
- `references/qa-gates.md`：补 G20a/G20b/G23 判据与豁免机制说明。
- `references/asr_corrections.yaml`：追加本次确认的规则（至少 `品位收割→品类收割`、`帕品类收购→品类收割`；毛利衫待裁决后追加），并在注释里注明来源项目与日期；同步更新「合计 N 条」。
- `SKILL.md`：触发词/流程表加入「词法保真审计（lexical_fidelity_audit）」，Phase 1.7 之后/交付前必跑；说明「错词回流」。
- `scripts/safe_replacements_2.json`：仅当属于上下文安全短词时追加；长词优先放 `asr_corrections.yaml`。
- 新增测试：`tests/test_asr_context_audit.py`（标题替换、证据 2 源、分级）、`tests/test_lexical_fidelity_audit.py`（novel_lowfreq / not_in_source / pinyin 近邻）、`tests/test_quality_gates_wordfidelity.py`（实际落地名；原计划写作 `test_quality_gates_g20b_g23.py`，以 §六/盘上为准）。目标：现 346 单测零回归 + 新增 ≥10。

---

## 三、三胖 v57 立即修复项（P0，执行会话第一件事）

1. 证据裁决两个词：
   - **品位收割 → 品类收割**：证据 = ASR 原文同时含「品类收割」、AI 笔记 `frame_text.txt` 用「品类收割」、上下文解释「帕品类收购」→ 直接统一，含 `#### 12.1.1` 标题、目录/图元/recap 引文。
   - **帕品类收购 → 品类收购**（同一句的旧称解释；需回听确认「帕品类」是否「怕品类/拍品类」或其实也是「品类收割」的误听；确认前不要凭空造新词）。
   - **毛利率/毛利款/毛利衫**：转写原文没有「保平」整句（ASR 断行），需在 P0 做**回听**或查 `ai_note\frame_text.txt`（目前 0 命中）；确认前**不许保留「毛利衫」**，改写成不含该词的等义句（示例：「毛利较低的款可以保平。虽然这一品类本身不赚钱，但所有付费都可以赚钱，因为专业销售可以赚钱。」——改写须核对原句语义后再采用）。
2. 修补后重跑：`tmp\_v57_build.py`（或新会话按 `tmp\v57_build_report.md` 同路径流程）→ 全套门禁（G20–G23、verify_all rc=0、verify_html、check_recap R13、visual final/recap）→ 全库 grep 复核：`output\*` 与 `tmp\三胖_全店布局_clean_v57.md` 中 `品位收割/帕品类/毛利衫` 命中 = 0（备份目录与计划文档除外）。
3. 回写词表：`references/asr_corrections.yaml` + 项目 `tmp\asr_corrections.yaml`（并给 `asr_todo_listen.md` 对应项标已修/已回听）。

---

## 四、执行阶段与验收

| 阶段 | 内容 | 验收 |
|---|---|---|
| T0 | 本计划取证复核（已完成）；新会话先读本文件 + v57 计划 §八 + handoff §AF | 读完，确认仓库未 commit 状态 |
| T1 | P0 三胖 v57 两词修补 + 重出 + 回填词表 | grep 命中 0；build report 门禁失败 0 |
| T2 | 层 2：`asr_context_audit.py` 改造 | 新增/相关 pytest 通过；用 v57 `asr_candidates.json` 回放，品位收割可自动修、进入「必须修」 |
| T3 | 层 3：`lexical_fidelity_audit.py` | 用 v57 cleaned 回放能报出「毛利衫」；单测过 |
| T4 | 层 4：G20a/G20b/G23 + recap_quote_guard 接入 | `verify_all` rc=0；用「品位收割」「毛利衫」构造夹具必 FAIL |
| T5 | 层 5：文档/词表/SKILL.md 沉淀 | 文件已更新；词条数一致 |
| T6 | 三胖 v57 全量回归重出 + 门禁 + Edge 抽检 | 全部 PASS，产物体积/行数记录 |
| T7 | handoff（追加 §AG）+ 更新本计划状态 + 部署点同步（需授权）+ 逐文件点名 commit（需授权） | 台账落盘；未获点名不 commit/push |

**总验收口径**：现有 346 项单测全过（以实际盘上计数为准）+ 新增 ≥10；G20a/G20b/G23 全 PASS；`verify_all` rc=0；三胖 v57 产物中 `品位收割 / 毛利衫` 0 命中；skill 内置词表与文档已沉淀；handoff 与 plan 已回写。

**执行记录（2026-12-27 盘上回读；细节、接口与工具坑见 handoff §AG）**
- T0–T5 完成（前序轮）：T1 三胖两词修补+重出+词表回填；T2 `asr_context_audit.py` 改造，43 passed；T3 `lexicon_lock.py` + `lexical_fidelity_audit.py`，11 passed，旧 clean 回放报出「毛利衫」；T4 G20a/G20b/G23 + `verify_all` RULES 21 + `recap_quote_guard` 接入，`test_quality_gates_wordfidelity.py` 20 passed；T5 文档沉淀（`refine-stage.md` / `qa-gates.md` / `SKILL.md` v5.8）。
- T6 完成（本轮）：`tmp\_v57_build.py` rc=0、门禁失败 0；`check_quality_gates.py` 对 clean/fig 五项全 PASS（`G20_ASR_SUSPECT` / `G20B_PENDING_TERMS` / `G21_SECTION_PARAGRAPHS` / `G22_ORAL_RESIDUE` / `G23_LEXICAL_HIGH_CONF`）；`verify_all.py clean_v57` rc=0（21 规则）；`recap_quote_guard --recap recap_v57.md --terms lexicon_lock.json` 6 quote/0 issue rc=0；正式 `tmp\lexical_report.md`：候选 507 / 已改 0 / 必须修 0 / 待确认 0 / 豁免 0；6 产物 `品位收割|帕品类|毛利衫` 全部 0 命中；Edge 抽检 final/recap 首屏正常（页面仅出现正确词「品类收割」）。
- 产物（盘上回读）：clean_v57 122657 B/1926 行；fig_v57 147640 B/1961 行；output cleaned 147640 B/1961 行；final.html 198107 B/1595 行；recap.html 61560 B/569 行；lexicon_lock.json 73227 B/5099 行（protected=1504/wrong=58/paraphrase=199）；lexical_report.md 35232 B/514 行；lexical_candidates.json 103245 B/6708 行。
- 测试：词法相关 5 文件 **105 passed**；全量 pytest **806 passed / 46 failed / 16 errors**（失败与 collection errors 均为仓库旧管线历史遗留，未修，详见 handoff §AG3）。
- T7 完成（本轮，用户授权「部署点+按清单commit」后）：handoff §AG/§AH 已追加、plan 状态已订正；5 部署点同步 copied=37/37/0/37/37、dst_files=188、5 点 **mismatch=none**，部署点内 5 文件词法测试各 105 passed、三处 `SKILL.md` 回读 `# long-doc-processor v5.8`；逐文件点名 13 个文件 `git add` → commit `0e33cd1`（13 files changed, 3805 insertions(+), 25 deletions(-)）；**已 push**（2026-12-27 用户指令「push 0e33cd1」，`git push origin 0e33cd1:main` exit=0，`2ff8605..0e33cd1 -> main`，`git status -sb` 无 ahead；首次 schannel TLS 握手失败，复测代理 7897 连通后重试成功）。
- 旧管线测试修复追加（2026-12-27，未入库）：从 `9f94ecd^` 整文件恢复 `scripts\utils.py`、`scripts\_purify_smooth.py`、`scripts\strip_lecturer_preamble.py`、`scripts\check_no_markdown_corruption.py`、`scripts\transcribe_via_crv.py`、`scripts\last_section_reprocess.py`、`scripts\strip_role_persona.py`；`scripts\_llm_vision.py` 在保留 HEAD 新后端上补 `_call_vision_or_raise` 与 `safe_llm_call`（新增可选 `call_fn` 注入）；`scripts\verify_all.py` 增量补回旧校验函数并注册 8 条 B1 规则 + `PURIFY_FAIL_LOUD`（保留 v4.32/v5.8 规则）；`scripts\purify_v4_4_hierarchical.py` 基于工作区 ASR 版本补回 `max_chars`/`strict`/`verbose`/`safe_main` 与 `on_status` 接线（保留 ASR 标题生成逻辑）；订正 3 处过时测试（`tests\test_verify_all_extended.py` ×2、`tests\test_post_terms_fix.py` ×1）。验证：基线口径 `python -m pytest tests/ -q --tb=short --continue-on-collection-errors` 盘上回读 **1055 passed, 8 warnings, 10 subtests passed in 41.91s**（0 failed/0 errors，日志 `.tmp_probe\pytest_tests_only.txt`）；定向 4 文件 **60 passed**。根目录全量仍因被 `.gitignore` 忽略的历史副本 `test_renumber.py` 同名模块冲突 1 failed/3 errors，不计入 `tests/` 基线。12 个文件改动均为未暂存 `M`，未 commit/push、5 部署点未同步；详见 `handoff-2026-12-25-ai-recorder-v5.md` §AI。随后用户点名提交并同步 5 部署点：逐文件 `git add` 12 个文件 → commit `f5e39bc`（12 files changed, 1478 insertions(+), 479 deletions(-)，**未 push**，ahead 1）；`C:\Temp\sync_v58.py` 结果 D-claude/E-claude/C-claude/mcode/workbuddy copied=12/12/0/12/12、total_src=188、dst_files=188、5 点 mismatch=none；D-claude/mcode/workbuddy 定向 4 文件各 60 passed（详见 handoff §AI7）。随后（本轮，用户「待定事项全部按推荐方案执行」）：工作区剩余 Phase A/B、新脚本/测试与 docs/evidence 分三组逐文件提交 `90cffc6`（notes 23 文件）、`a70d89a`（figures/recap 20 文件）、`9ab0c74`（docs 2 文件），分支 `main...origin/main [ahead 4]`；全量 `pytest tests/` **1055 passed**；5 部署点 `sync_v58.py` 均 `copied=0 / total_src=188 / dst_files=188 / mismatch=none`，mcode 部署点定向 4 文件 60 passed；`git push` 3 次因本机代理 TLS 握手失败未成功，待恢复后推送。详见 handoff §AJ。

---

## 五、风险 / 回退

- 拼音模糊音可能误伤：所有自动替换要求 ≥2 源一致，写 before/after 审计；涉及数字的仍走数值守恒回退。
- 标题替换影响锚点：build 后必须 `verify_html`/`html_anchors` 复验。
- 数据删除类操作（改产物）先备份到 `tmp\_bak_v57_before_wordfix\`；不触碰 `_bak_v57_*` 旧备份。
- 不确定的候选绝不自动改，进「待确认」清单并进 G20b，不允许悄悄放行。

## 六、关键文件路径

- 仓库：`F:\soft\00selfmade\long-doc-processor\`
  - 改：`scripts\asr_context_audit.py`、`scripts\check_quality_gates.py`、`scripts\verify_all.py`、`scripts\recap_quote_guard.py`、`references\asr_corrections.yaml`、`references\refine-stage.md`、`references\qa-gates.md`、`SKILL.md`
  - 新：`scripts\lexicon_lock.py`、`scripts\lexical_fidelity_audit.py`、`tests\test_asr_context_audit.py`、`tests\test_lexical_fidelity_audit.py`、`tests\test_quality_gates_wordfidelity.py`
- 三胖项目：`G:\study\2026-12-26_三胖_全店布局\`
  - `tmp\part2_transcript_raw.md`（源头）、`tmp\ai_note\frame_text.txt`（AI 笔记对照）、`tmp\asr_candidates.json`、`tmp\asr_todo_listen.md`、`tmp\三胖_全店布局_clean_v57.md`、`tmp\longfig_spec_v57.json`、`tmp\recap_spec_v57.json`、`tmp\recap_v57.md`
  - `tmp\_v57_build.py`、`tmp\_v57_prep.py`、`output\三胖_全店布局_cleaned.md` / `_final.html` / `_recap.html`
- 证据日志：`tmp\asr_fix_report.md`、`tmp\semantic_review_2026-12-27.md`、`output_revision_report_2026-12-27.md`
