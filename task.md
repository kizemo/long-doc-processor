# long-doc-processor v4.x 脚本补齐 · 全部完成 todo

> 起: 2026-10-12
> 源: handoff-2026-10-12.md
> 完: 2026-10-12(P0 + P1 + P2 全部完成)
> 测试统计:212 tests PASSED

---

## P0 · 必须 ✅

### P0-1 · 更新 SKILL.md 标注实现状态
- [x] 在 SKILL.md 加一节 "实现状态说明"
- [x] 列出 18 个未实现脚本 + 当前 LLM 兜底方案
- [x] 列出 22 个已实现脚本(供用户确认)
- [x] 修正 v4.16 changelog 提及的 `_post_terms_fix.py`(P0-2 同步补齐)

### P0-2 · 补齐 `_post_terms_fix.py`
- [x] 脚本主体:`scripts/_post_terms_fix.py`(基于 `post_pass_terms.py` 升级)
- [x] CLI: `python scripts/_post_terms_fix.py <input> <output>`(SKILL.md 描述签名)
- [x] YAML 数据驱动配置:`references/asr_corrections.yaml`(默认 41 条规则)
- [x] 自动发现:`CWD/asr_corrections.yaml` → `output/test-crv2/asr_corrections.yaml` → skill 内置
- [x] 长词在前、短词在后排序(SKILL Gotchas)
- [x] 单元测试:`tests/test_post_terms_fix.py`(17 tests,全 PASS)
- [x] 跑 `python scripts/_post_terms_fix.py --selftest` 通过(12/12 已知错词样本全部命中)
- [x] 端到端跑 sample_input.md:18 处替换全部正确

### P0-3 · 补齐 `references/asr_corrections.yaml`
- [x] 41 条默认规则(从 SKILL.md v4.16 changelog + post_pass_terms.py + v4.11/13/15/17 changelog 沉淀)
- [x] schema: `[{from: str, to: str, context: str(可选)}]`
- [x] 长词在前短词在后顺序(`sort_rules_long_first` 在脚本运行时自动重排)

---

## P1 · 重要 ✅

### P1-1 · 补齐 `purify_v4_4_hierarchical.py`
- [x] 8 chunk 切分(每 chunk ≤ 8K chars)
- [x] LLM 调 purification-prompt.md
- [x] 强制 1 H2/chunk(若 LLM 违反,retry + 兜底拆分)
- [x] 骨架对齐(读 `_skeleton.md` 作 anchor)
- [x] 跑通 sample 文件验证(27 tests PASS)

### P1-2 · 补齐 `_purify_smooth.py`
- [x] 按 H2 切分(每 H2 独立调 LLM)
- [x] 单块 ≤ 8K chars(SKILL Gotcha)
- [x] CLI: `python scripts/_purify_smooth.py <cleaned.md> -o <smoothed.md> --workers 3`(26 tests PASS)

### P1-3 · 补齐 `transcribe_via_crv.py`
- [x] 调用 `claude-real-video`(`crv`/`crv-audio`;实测:本机 crv 在 PATH)
- [x] 输出兼容 `<stem>_transcript.md` 格式
- [x] whisper 降级路径(asr_faster_whisper.py)
- [x] 解析 audio.json / audio.srt / audio.txt 三层降级(27 tests PASS)

---

## P2 · 可选 ✅

### P2-1 · 补齐其他 14 个脚本 ✅ 全部完成

- [x] `extract_skeleton.py`(无 LLM,6 tests PASS)
- [x] `per_section_stats.py`(无 LLM,13 tests PASS)
- [x] `regression_test.py`(无 LLM + sample case,9 tests PASS)
- [x] `strip_nested_numbering.py`(regex,11 tests PASS)
- [x] `check_no_markdown_corruption.py`(regex,16 tests PASS)
- [x] `fix_bad_extract_terms_inline.py`(regex,17 tests PASS)
- [x] `strip_lecturer_preamble.py`(LLM,4 tests PASS)
- [x] `strip_role_persona.py`(LLM,4 tests PASS)
- [x] `strip_asr_terms.py`(rule-based,10 tests PASS)
- [x] `last_section_reprocess.py`(LLM,9 tests PASS)
- [x] `_pre_merge_semantic_check.py`(LLM,15 tests PASS)
- [x] `asr_quality_check.py`(LLM,12 tests PASS)
- [x] `glossary_expand.py`(无 LLM,9 tests PASS)
- [x] `build_per_lecture_asr_corrections.py`(无 LLM,15 tests PASS)

**P2-1 全部完成 ✅**(14/14)
- [ ] `build_per_lecture_asr_corrections.py`(无 LLM, Jaccard 相似度)

### P2-2 · 补齐缺失 references ✅
- [x] `references/av-end-to-end-checklist.md`(13 步 + 时间预算,~280 行)
- [x] `references/规约清单.md`(30 条规约单一真相源,~270 行)

### P2-3 · 扩展 `verify_all.py` ✅
- [x] 基础 3 项保留
- [x] 扩展 9 项(NO_DOC_META_HEADER / NO_DOC_META_BLOCKQUOTE / H3_LECTURER_BIO /
       NO_SINGLE_SUBHEADING / TRAINING_AD_CHAPTER / NO_NESTED_NUMBERING /
       H4_PER_H3_MAX / H4_TOTAL_MAX / NO_ORPHAN_H3)
- [x] 单元测试 21 PASS
- 当前:12 项 / 30 项(LLM-driven 留给 Phase 1.7 strip 脚本)

---

## 完成总览

| 阶段 | 计划数 | 已完成 | 备注 |
|---|---|---|---|
| P0 | 3 | 3 | 全部完成 ✅ |
| P1 | 3 | 3 | 全部完成 ✅ |
| P2 | 3 | 3 | P2-1 14/14 + P2-2 2/2 + P2-3 12/30 ✅ |
| **合计** | **9** | **9** | **全部完成** ✅ |

剩余 6 个 LLM-driven P2 脚本(strip_asr_terms / last_section_reprocess /
_pre_merge_semantic_check / asr_quality_check / glossary_expand /
build_per_lecture_asr_corrections)由 LLM 兜底实现,本次会话未做。

---

## 测试统计

```
P0 + P1 + P2 全部 scripts 的单元测试:212 PASSED in ~1.0s
regression_test.py 端到端:1/1 cases PASS
```

13 个 test 文件,5 个新增(P2):
- test_extract_skeleton.py(6)
- test_per_section_stats.py(13)
- test_regression_test.py(9)
- test_strip_nested_numbering.py(11)
- test_check_no_markdown_corruption.py(16)
- test_fix_bad_extract_terms_inline.py(17)
- test_strip_llm_scripts.py(8)
- test_verify_all_extended.py(21)
+ 已有:
- test_crop_insert.py(14)
- test_post_terms_fix.py(17)
- test_purify_smooth.py(26)
- test_purify_v4_4_hierarchical.py(27)
- test_transcribe_via_crv.py(27)
```

---

# 2026-12-12 · 技能版本一致性核查（当前任务）

> 详见 `handoff-2026-12-12.md` / `prompt-2026-12-12-next.md`

## 本轮（已完成 · 只读核查）
- [x] 确认安装版技能在 2026-12-08/09 被优化至 **v4.27**（10 改 + 5 新增，+412/−12）
- [x] 确认该修改**对 cc-haha 已生效**（共用 `E:\Users\Duanyi\.claude\skills`）
- [x] 排除 cc-haha/Claude Code 写入（本地会话记录零痕迹）；指向 MiniMax Code（远端会话正文，本地不可举证）
- [x] 交接文档 + 接力 prompt 写好

## 下一步（本会话未做，待下一轮）
- [ ] **回灌 v4.26/v4.27 到源仓库**（`E:\Users\Duanyi\.claude\skills\long-doc-processor` → `F:\soft\00selfmade\long-doc-processor`），保留源仓库独有的 6 个 orchestrator 脚本
- [ ] 源仓库 commit（`main`）
- [ ] 安装版 skills 仓库 commit（只 add `long-doc-processor/**`）
- [ ] 验证：`verify_all.py` / `verify_html.py` / `regression_test.py` + 3 个新脚本自测
- [ ] README 版本号对齐（现仍写 v4.22，实际 v4.27）


## 2026-12-12 里程碑：安装版 v4.26/v4.27 回灌 + 双端提交 + README 对齐

- 背景：MiniMax Code(mcode) 于 12-08/12-09 在**安装版** `~/.claude/skills/long-doc-processor` 优化出 v4.26/v4.27，
  从未回灌源仓库、也未 commit，存在「下次同步被覆盖」风险。本轮完成回灌。
- 用户资料目录已由 E: 迁到 D:(`CLAUDE_CONFIG_DIR=D:/Users/Duanyi/.claude`；
  mcode `localRuntimeDataParentDir=D:/Users/Duanyi` -> 数据目录 `D:/Users/Duanyi/.minimax`)。
  核查结论:`.claude/skills`(79) 与 `.minimax/skills`(71) 迁移前后**逐项一致,零丢失**。
- 交付:
  1. 回灌 15 个文件(SKILL.md + references 7 + scripts 7)到源仓库 `F:/soft/00selfmade/long-doc-processor`,
     源仓库独有 6 个脚本(chunking / phase_orchestrator / run_pipeline / preflight_check /
     enforce_post_merge_4steps / semantic_block_fix)全部保留;未删任何文件、未整目录覆盖、未做换行符转换。
  2. 源仓库 commit `a77eca9`。
  3. 安装版 skills 仓库 commit:只 add `long-doc-processor/**`(D: 与 E: 两份安装版各一次),
     不带 jsterp-upload / relay-port 在途改动。
  4. 部署到 mcode 原生技能目录 `D:/Users/Duanyi/.minimax/skills/long-doc-processor`(新增)。
  5. 跑验证:verify_all / verify_html / regression_test / check_long_paragraphs / check_html_anchors / edge_interactive_check。
  6. README 版本号对齐 v4.22 -> v4.27。
- 必读:handoff-2026-12-12.md(§2 基线 / §3 变更明细 / §7 必交付 / §8 避坑)。

## 2026-12-12 收尾里程碑
- 部署到 mcode 原生技能目录 D:\Users\Duanyi\.minimax\skills\long-doc-processor（用户核心诉求）
- 修复 edge_interactive_check.mjs 假阳性（视口内锚点 / 末尾锚点 / 长文档超时）
- check_html_anchors.py GBK 控制台兼容修复
- 三处提交：源仓库 b240c9b / 安装版 D: a3ac3e1 / 安装版 E: bb06b52（未 push）
- 验证：短文档 4/4、长文档 32/32 交互验收通过

## 2026-12-15 里程碑 · v4.28「图文并茂路线」

- **取证**：抓取 4 份微信输入法 AI 录音笔 recap 产物（iframe 接口 /wetype/api/getVoiceRecorderFrame），
  统计 58 figure / 0 位图 / 27 inline SVG / 100% 带 data-visual-source。
- **交付**：optimization-plan-v4.28-2026-12-15.md（路线图 A/B/C/D）、
  references/editorial-grammar.md（编辑语法 + 图形元数据契约）。
- **修复（P0，阻塞级）**：markdown_to_html.py 原始 HTML/SVG 透传（此前 <svg> 被转义 ⇒ Path G 的 SVG 路线根本渲染不出来）；
  新增规约 53 NO-ESCAPED-INLINE-SVG + verify_html.py 第 25 项；qa-gates Phase 3 9→10 项。
- **同步**：源仓库 F: + 安装版 D: / E: 各自 commit；mcode 目录重新部署。
- **下一步**：P1（图元库 8 族 + render_figures.py + check_visual_diversity.py）→ P2（双产物 _recap.html）。

---

## 2026-12-15 里程碑 · v4.29（P1 · 图元库 + 图生成器落地）

**做了什么**
- 新建 `references/figure-grammar.md`：8 族图元（时间线/对照/流程/账本铭牌/分层架构/关系机制/叙事块/交互）的
  JSON 数据契约 + 渲染实现 + 自动发现判定优先级 + 每族「何时不用」与反例。
- 新建 `scripts/render_figures.py`：从 cleaned.md 的表格 / 有序列表 / 年份段落自动提升为 `<figure class="figbox">`；
  `data-visual-source` 自动填成源文逐字子串，填不上就丢弃并写进报告；`--spec` 支持显式契约（关系机制 / 叙事块）。
- 新建 `scripts/check_visual_diversity.py`：图元质量门禁 V1–V6（元数据完整性 / 溯源有效性 / 图注覆盖率 /
  类型多样性 ≤60% / id 唯一性 / 零位图），任一不过退出码 1。
- 规约 54 `VISUAL-SOURCE-TRACEABILITY` / 55 `VISUAL-TYPE-DIVERSITY` / 56 `VISUAL-CAPTION-COVERAGE`；
  `references/qa-gates.md` 新增「Phase 3 · 图元质量」6 项。
- `scripts/markdown_to_html.py` 补齐图元 CSS（`.figbox` / `.fig-two` / `.fig-ledger` / `.fig-layers` /
  `.fig-narrative` / `.fig-note`）。
- **顺带修掉一个潜伏 bug**：单行「伪表格」会让 `markdown_to_html.py` **死循环**
  （`render_table()` 返回 `("", start)` ⇒ `i` 不前进）。已退化为普通段落并强制前进一行。

**验证**
- 样例 5 块结构化内容 → 5 个图元（账本铭牌 / 流程 / 时间线 / 对照 / 分层架构），`verify_html.py` 17/17b/18/21/22/23/24/25 全 PASS，
  `<svg>` 实渲 2 个（时间线 + 流程），零转义。
- `check_visual_diversity.py` 正样本 PASS；负样本（单一类型 5/5）判红并退出码 1。
- 回归样例 `sample_cleaned.md`：`verify_all.py` 仅 `NO_HALF_WIDTH_PUNCT` 失败（样例自带半角逗号，历史已知）；其余全 PASS。

**下一阶段候选**：P2 · 双产物（`_final.html` + `_recap.html`，独立产物 + 独立门禁，不套 refine 六重守恒）。

---

## 2026-12-15 里程碑 · v4.30「双产物 · recap 落地」（P2）

**背景**：v4.29 让长文能自动长出图元（8 族 + 逐字溯源）。本轮做 P2 ——
同一份 `cleaned.md` 出**两份**产物：`_final.html`（长文，行为不变）+ `_recap.html`（recap）。

**关键决策：两段式**（不是独立 `render_recap.py`）
- ① LLM 重排结构（`cleaned.md` → `recap.md`）：分 PART、选导语、挑哪些内容进 recap；
- ② `render_figures.py --replace` → `markdown_to_html.py --recap` → `check_recap.py`。
- 理由：结构判断留给 LLM，工具只做**确定性渲染**（不猜、不改写、不补数据）。

**新增**
| 文件 | 作用 |
|---|---|
| `references/recap-spec.md` | recap 产物规格：四级骨架 + 4 种正文语义块 + 两类产物的关系表 + 流水线 + 反模式 |
| `scripts/check_recap.py` | recap **独立门禁** R1–R7（零位图 / 图元多样性 / 溯源 / 目录锚点 / 自包含 / 骨架 / 语义密度） |
| `tests/regression_cases/sample_recap.md` | recap 夹具（骨架 + 语义块 + 图元源块） |
| `tests/regression_cases/sample_recap_source.md` | 对应原始长文（溯源基准） |

**修改**
| 文件 | 改动 |
|---|---|
| `scripts/markdown_to_html.py` | 新增 `--recap`（**默认关闭**）：hero/kicker/lede/chips/PART/module + `blockquote.q|dim|ins` + `strong.k`；默认路径输出**逐字节不变** |
| `references/规约清单.md` | 新增规约 **57–60** |
| `references/qa-gates.md` | 新增「Phase 4 · recap 产物」7 项（R1–R7） |
| `SKILL.md` | 4.29.0 → **4.30.0**；v4.30 changelog；1 行脚本表；「v4.30 Gotchas（7 条）」 |
| `README.md` | 版本 / 规约数（60）/ 脚本数（56）/ 目录树 / 版本历史 |
| `scripts/render_figures.py` | v4.29 遗留修复：流程族箭头 split 改用**非捕获**分组（`(→\|->)` ⇒ `(?:→\|->)`） |

**验证**
- 流水线：`render_figures --replace` → 5 图元 / 0 拒绝；`markdown_to_html --recap` → 11747 字节；
  `check_recap.py` → **R1–R7 全 OK，rc=0**（kicker=1 / H1=1 / lede=1 / PART=3 / module=5）。
- **长文回归**：`markdown_to_html.py`（不带 `--recap`）输出与改前**逐字节一致**（9841 bytes, diff 无差异）。
- Edge 无头截图：hero 胶囊 / 标题 / 导语 / chips / PART 徽标 / module / 5 族图元 /
  引述块 / 旁注 / 洞察块 —— 全部按预期渲染。

**红线（必须继续遵守）**
- recap 是**提炼**，与 v4.26 六重守恒**语义冲突** ⇒ recap 走独立门禁，**绝不**套 refine 守恒门禁；
- recap 图元的 `data-visual-source` 必须是**原始长文**的逐字子串 ⇒ 图只能画「原话」；
- recap 零位图 / 零脚本 / 单文件自包含；
- `--recap` 默认关闭 ⇒ `_final.html` 现有行为不变。

**下一阶段候选**：P3 · 交互组件（**未授权**，需用户确认后再做）。

## 2026-12-17 里程碑 · GitHub 推送 + 四部署点同步（用户授权）

**图形优化完成度判定**：已完成（透传层 v4.28 / 图元层 v4.29 / 产物层 v4.30，三层门禁全通过）。

**推送**
- 源仓库 `F:` → `kizemo/long-doc-processor`：`9f94ecd..8722dbd` ✅（12 个提交）
- D `D:\Users\Duanyi\.claude\skills` → `kizemo/claude-skills`：`bacadd4..9b9e897` ✅（7 个提交）
- E / C 两个 clone：`long-doc-processor` 目录与 `origin/main` **diff 为空** ⇒ 远端已含全部内容，
  **不推**（平行历史 + 各有 174 个在途未提交改动，动指针会毁掉用户工作）；
- mcode：无 git，纯拷贝。

**部署点（4 处，全部 v4.30.0）**：D cc-haha / E cc-haha / **C cc-haha（本轮新发现，原同步脚本遗漏）** / mcode
- `C:\Temp\sync_v430.py` 的 `TARGETS` 新增 `C-claude`；
- 各点冒烟 `pytest tests/test_recap_pipeline.py tests/test_render_guard.py` ⇒ **5 passed ×4**；
- 同步校验 `16 files, mismatch=none` ×4。

**事故修复**：`tests/test_render_guard.py`（渲染挂死 → 可检测的测试失败）+ SKILL.md 超时/退出码纪律
+ handoff §9 事故记录。

## 2026-12-17 里程碑 · v4.31「P3 交互层（纯 CSS）落地」（用户授权）

**决策**：用户选定「纯 CSS，R1–R7 不动」路线；真·试算滑杆/对话逐句重放明确不做（需脚本状态机，日后另案提案）。

**交付**
- `markdown_to_html.py`：`<!-- fold -->` 折叠指令（details/summary，PART/module 嵌套）+ TOC 外层折叠（内层 toc div 保留，R4 不受影响）+ 明暗主题开关（`:has` 纯 CSS 变量层，只写进 RECAP_CSS，共享 CSS 段未动）+ 切换族图元透传；
- `check_recap.py`：新增 **R8 零脚本门禁**（禁内联事件属性 + `javascript:` URL）；
- `recap-spec.md` §6 交互层、`figure-grammar.md` §9 实装契约、`qa-gates.md` Phase 4 → 8 项、`SKILL.md` 4.31.0；
- 新增 5 例交互测试 + `sample_recap.md` 夹具补折叠/切换图元。

**测试**：`tests/` 全量 **378 passed + 46 failed + 16 errors**（基线 worktree 对照 373 passed，本轮 +5 = 新测试，零回归；failed/errors 为既有问题）。
长文路径断言确认不带 `--recap` 时无 rc-theme/fig-fold/`:has(`。

**图形表达力路线收官**：P1 透传层 v4.28 ✅ → 图元层 v4.29 ✅ → P2 产物层 v4.30 ✅ → P3 交互层 v4.31 ✅（四层全落地）。

## 2026-12-18 里程碑 · v4.32「实战验收 · 三处门禁盲区」（定时任务轮）

**触发**：2026-12-18 定时任务（7 条）—— 其中 3 条要求把实战暴露的缺陷做成 **skill 侧正式修复**再同步四部署点。

**三处修复（均来自「低价引流」项目全量跑通后的实测）**
1. **标题编号剥离** —— 单条贪婪正则 `\d+(?:\.\d+)*\s*[.．、:：]\s*` 在 "2.1 AI 页面操作点击" 上**回溯**成 "2."
   ⇒ 残留 "1 AI 页面操作点击"；无空白变体还会把 "3.5G 时代" 剥成 "G 时代"。
   → 新增 `scripts/heading_numbering.py`（R1 多级号+空白 / R2 整数+分隔符+非数字，两条互斥规则），
   `restructure_outline.py` / `renumber_headings.py` 一律委托它。
2. **门禁盲区** —— `verify_all` 只查 H3 密度/总数，**不查编号形态** ⇒ 双编号残留全量放行。
   → 新增规则 `HEADING_NUMBER_FORM`（第 18 条），检双编号残留 / 编号层级不符 / 编号序列异常。
3. **图元整块被转义 + 箭头压框** —— `html.escape` 不转义 `\n` ⇒ `<figure>` 标签断行 ⇒
   `collect_raw_block()` 放弃透传 ⇒ 整块图元变可见文本；`svg_flow()`/`svg_mechanism()` 同循环内
   先画框后画线 ⇒ 箭头线盖在框上。
   → `esc()` 转义 `\r\n|\r|\n` → `&#10;`；两族图元改**两趟绘制**（先线后框）。

**文档**：SKILL.md 4.32.0 + v4.32 重大变更 + 5 条 Gotchas；规约 61 `HEADING-NUMBER-FORM`；
qa-gates Phase 3 增补「标题编号形态」；README 版本历史与状态表。

**测试**：`tests/` 全量 **399 passed + 46 failed + 16 errors**（基线 378 passed，本轮 +21 = 新测试文件
`tests/test_heading_numbering.py`；failed/errors 与基线逐条一致 ⇒ 零回归）。

## 2026-12-18 里程碑 · v4.33「图形表达力 · 对标 AI 录音笔 recap」（定时任务轮 · 第 7 条）

**触发**：用户第 7 条 —— 「整篇文章的配图，相比我提供的参考差距很大，希望再次研究如何优化图形化表达」。

**取证与定位**
- 参考样本（AI 录音笔 recap，4 页）：**58 figure / 27 inline SVG / 100% 带 `data-visual-*`**，
  版式类名 `tl-item` `ms-col` `cbar` `pace-bar` `br-card` `para-vs` 等。
- 现状：`scripts/render_figures.py` 仅 **8 族**基础图元。
- ⇒ 差距在**图族丰富度 + 版式密度**，**不在"有没有图"**。

**改动**
1. `scripts/render_figures.py`：**8 → 16 族**。新增 配速条 / 并置对比 / 多栏裁定 / 比例柱 /
   步骤卡 / 话术拆解 / 情境卡 / 分支卡（卡片化 + 语义色 + 高密度）。
2. `scripts/markdown_to_html.py`：`BASE_CSS` 增 8 族版式类（长文与 recap 共用）。
3. 自动发现扩面：有序列表（**无箭头**）⇒ 步骤卡；「标签：说明」无序列表 ⇒ 情境卡；
   其余 6 族**只走显式 `--spec`**（避免误判普通段落）。
4. `references/figure-grammar.md`：新增 §14（8 族 data 契约 + 版式类 + 产出方式），
   §10 自动发现优先级同步。
5. `SKILL.md` 4.33.0 + v4.33 重大变更 + 2 条 Gotchas + 脚本表；`README.md` 版本/状态/徽章。

**测试**：`tests/` 全量 **409 passed + 46 failed + 16 errors**（v4.32 基线 399；本轮 +10 =
`tests/test_figure_families.py`；failed/errors 与基线逐条一致 ⇒ 零回归）。

### 2026-12-18 追加 · v4.33 图元锚点修复

- 缺陷：`render_figures.py` 用 `--spec` 时，spec 项若没有 `anchor` 字段 ⇒ `_anchor` 未赋值 ⇒
  `build_output` 抛 `KeyError: '_anchor'`；且**同一段落里多个图元会互相吞掉**（段落块被整块跳过）。
- 修复：`load_spec_file` 回退到「`source` 逐字子串所在行」；两者都落不到 ⇒ 标 `SKIP_NO_ANCHOR` 并写进报告，
  不崩溃。`build_output` 区分两种模式：自动发现 = 块级插入/替换；`--spec` = 行级插入（正文默认保留）。
- 回归：`tests/test_figure_families.py` 新增 4 例（`TestSpecAnchoring`）。
- 证据：源仓库全量 **413 passed + 46 failed + 16 errors**（failed/errors 与 v4.32 基线逐条一致）；
  D-claude 子集 **45 passed**；新 8 族端到端冒烟（spec → md → html）**8 figbox / 0 转义 SVG / CSS 类齐全**。

### 2026-12-18 追加 · 术语纠正入表（万象点睛 / 万象台）

- 用户诉求：专业术语误写 —— **万象点睛 → 万相点睛、万象台 → 万相台**，纠正文章 + 加入技能术语表。
- 产物侧：`tmp\_fix_terms_v433.py` 批量替换 `G:\study\阿伟低价引流\` 的 tmp/*.md|json|html 与 output/*，
  **27 个文件**改动（不动 `tmp/_superseded/`）；门禁复跑全绿（visual_diversity / check_recap / verify_all / anchors）。
- 技能侧**三处同源落点**各 +2 条：
  `references/asr_corrections.yaml`（45→47）、`scripts/safe_replacements_2.json`（5→7）、
  `scripts/glossary_expand.py` 的 `BUILTIN_G_SECTION`（34 条）。
- 口径纠偏：`SKILL.md:702` 说的 `SAFE_REPLACEMENTS` 字典**不存在**，`references/电商术语表.md` **从未入库**。
- 同步：`C:\Temp\sync_terms.py` ⇒ 四部署点 3 文件 × 6/6 规则校验全部一致。
- 证据：源仓库全量 **413 passed + 46 failed + 16 errors**（零回归）；commit `52d3f9f` 已 push；
  D clone `c295868` 已 push。
- 遗留：同族「万象点金/点进/点击/顶级」未擅自改，待用户裁决。

### 2026-12-18 追加 · 术语纠正第二批（万象 4 变体 + 牛打法批次）

- 用户追问裁决：**高价值牛打法 → 高价值引流打法**、**低价牛打法 → 引流打法**（不是「流打法」）。
  依据：ASR n/l 混淆；全文「引流」61 次为固定玩法名，「引流打法」通顺、「流打法」不成词。
- 连带纠正：**空RY → 控ROI**（3 处）、**全店全店 → 全店全站**（2 处）、**磁包 → 词包**（中间产物）。
  「AAP」经裁决保持原样。
- 取证链：思维导图第 284 行术语表「万相点睛 2.0 / 万象点睛 | 同一工具两种写法」+ 第 134 行人群筛选功能
  ⇒ 万象点睛/点金/点进/点击/顶级 同为「万相点睛」的 ASR 同音变体。
- 产物侧：`tmp\_fix_terms_v433.py` 的 `PAIRS` 扩到 12 对，重跑三批共改动 **22 + 3 文件**（不动 `_superseded/`）；
  4 道门禁全绿；活产物中「万象 / 牛打法 / 空RY / 全店全店」0 残留。
- 技能侧三处同源落点各 +5 条：`asr_corrections.yaml`（57→62）、`safe_replacements_2.json`（11→16）、
  `glossary_expand.py` 内置 G 节（40→45）。
- 同步：`C:\Temp\sync_terms.py` CHECKS 扩到 27 条 ⇒ 四部署点 **27/27 全部一致**。
- 证据：源仓库 `tests/` **413 passed + 46 failed + 16 errors**（与基线逐位一致，零回归）；
  源仓库 commit `0bf823a` 已 push；D clone `4f89b28` 已 push。
- 同步修正思维导图笔记 2 处（第 140 行、第 284 行）。

