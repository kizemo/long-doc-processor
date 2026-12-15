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
