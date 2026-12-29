# Handoff：降错优化方案 P0 五项落地（v5.16）

- 日期：2026-12-29
- 仓库：`F:\soft\00selfmade\long-doc-processor`
- 依据：`docs/plan-2026-12-29-error-reduction.md`（§3 总览 / §4 P0 明细 / §7 验收与回归）
- 状态：**P0 五项已落地并验证，未 commit / 未 push**（按惯例等用户逐文件点名）；P1/P2 未动

## 1. 背景与目标

对照飞书课堂记录修正《AI工作台》ASR 转录笔记一役，暴露的「修复层」次生错误（超 G21 预算、超 120 字段、讲师/学员、课堂、V8 标签无依据、旧词残留）可机械拦住。本棒按方案 §4 落地 P0 五项：四连快速门禁、补丁原子化+dry-run、改句影响面三问、禁词单一数据源、H3 满额落位配额指南。

## 2. 本轮改动（全部在工作区，未入库）

新增：

- `references/forbidden-lexicon.yaml` — 禁词唯一数据源（`role_persona` / `course_lexicon` / `v19` 三组）
- `scripts/forbidden_lexicon.py` — 无 PyYAML 依赖的加载器 + `scan_forbidden()`（引号内整段豁免与 verify_all 一致）
- `scripts/quick_gate.py` — **P0-1 四连快速门禁**：`check_quality_gates` → `check_long_paragraphs` → `verify_all`（`--raw-md`/`--html`）→ spec V8 标签依据（+ 可选 `check_visual_diversity`）；`--patch` 预扫禁词；recap mtime 提示（不判红）
- `scripts/apply_patch.py` — **P0-2 补丁原子化 + 强制 dry-run**：JSON `[{"old","new","count"}]` → 全量 dry-run 命中数断言（不符整批拒写）→ 禁词预扫 → 备份 `.bak.<时间戳>` → UTF-8/LF 写回 → 立刻 quick_gate → 红了自动回滚
- `tests/test_forbidden_lexicon.py` / `tests/test_quick_gate.py` / `tests/test_apply_patch.py` / `tests/test_validate_skill.py`（共 20 条）
- `tests/regression_cases/error_reduction_2026-12-29/` — 金样本夹具（见 §3）
- `docs/handoff-2026-12-29-error-reduction-p0.md`（本文件）

修改：

- `scripts/verify_all.py` — NO_ROLE_PERSONA_EXTENDED / NO_COURSE_LEXICON 的 keywords/phrases/hard/soft 改从 `forbidden-lexicon.yaml` 读取（行为与词表逐项一致）
- `scripts/fig_note_policy.py` — V19 的 `BAD_NOTE_PATTERNS / BAD_PREFIXES / BAD_NOTE_REGEXES` 改从 `forbidden-lexicon.yaml` 读取
- `scripts/validate_skill.py` — 链接检查跳过围栏代码块与行内代码（原先把示例 `[text](url)` / `![..](img/..)` 当死链）；`MAX_SKILL_BODY_TOKENS=30000`（原 5000 为 v3.8 遗留）；`main()` 对根路径 `.resolve()`（`. ` 传参也能通过）
- `SKILL.md` — 版本 5.15.0 → 5.16.0；Gotchas 增 2 条；新增「改句三问」节（P0-3）；文末新增「v5.16 新增」
- `references/qa-gates.md` — Phase 2.7 新增「改句影响面三问」（P0-3）与「H3 预算已满（20）时新内容怎么落」（P0-5，含本轮第 18 章反例/正例）

## 3. 回归夹具（来自 G:\study\2026-12_智篆）

- 应红首版：`feishu_ref\AI工作台_refined2.patch1.md` → 仓内 `tests/regression_cases/error_reduction_2026-12-29/first_red.md`
- 应绿终版：`tmp\ai\AI工作台_refined2.md` → `final_green.md`
- spec：`AI_longfig_spec.patch1.json`（首版）与 `AI_longfig_spec.json`（终版）；首版 merged = `AI_overview_spec.json` 的 ov-01 + 首版 16 图 → `first_red_merged_spec.json`（总览按渲染位置排 figure#1，lf-03 即 figure#4）
- `raw.md` ← `tmp\AI工作台_transcript_raw.md`；`final_green.html` ← `tmp\ai\AI工作台_final.html`

> 注：`feishu_ref\AI工作台_refined2` 并非目录，实际文件为 `AI工作台_refined2.bak.md`（原稿，QA 绿）/ `.patch1.md`（首版，应红）/ 终版在 `tmp\ai\`。按方案 §4 验收语义取 `.patch1.md` 为「首版」。

## 4. 验收证据（已跑）

- quick_gate 红夹具：`RED_RC=1`，一次报出 4 个 FAIL：
  - `check_quality_gates`：G21 `H2 '18. 工具验证与工作台开发路径': 散文段 10>8、正文 1238>1200 字`
  - `check_long_paragraphs`：超阈值 散文段 3
  - `verify_all`：NO_COURSE_LEXICON 3 处课堂框架词（L804 含 '课堂'）+ NO_ROLE_PERSONA_EXTENDED（line 1437 '讲师'、line 1450 '学员'）
  - `spec_v8_labels`：`figure#4 (id=lf-03) 标签在原文无依据：私有岗位认证负责承担专业工作`
- quick_gate 绿夹具：`GREEN_RC=0`，`check_quality_gates / check_long_paragraphs / verify_all / check_visual_diversity / spec_v8_labels` 全 PASS，`OVERALL: PASS`
- 新测试：`20 passed`（`tmp/p0_new_tests_final.txt`）
- 全量回归：`1198 passed, 9 warnings, 10 subtests passed in 187.71s`，rc=0（`tmp/p0_full_pytest.txt`）
- `validate_skill.py .` 与绝对路径均为 `OK: ... passed all checks`，rc=0
- 部署同步：`tmp/p0_sync_v516.py` 白名单 21 文件 × 5 部署点，回读 sha256 `round_sha_mismatch=none`；复制量 D-claude 21 / E-claude 21 / C-claude 0 / mcode 21 / workbuddy 21（第二轮 validate_skill.py 1 文件再同步）
- 证据文件：`tmp/p0_red.txt`、`tmp/p0_green.txt`（均在仓库 `tmp/`，未跟踪）

## 5. 已验证 / 推断 / 未验证

- 已验证：上文 §4 全部命令输出；禁词表四处命中（课堂/讲师/学员/课堂推演）由同一份 YAML 经 `forbidden_lexicon.scan_forbidden` 报出。
- 推断：无。
- 未验证：未 commit / push（等用户逐文件点名）；P1（`hapax_audit.py`、`asr_context_audit --candidates`、`synonym_drift_check.py`、`format_sanity_check.py`、驱动接线、错词回填）与 P2（recap mtime 硬门禁、`apply_patch_and_gate.py`、`external-ref-capture.md`）未开始；`validate_skill.py --compare <部署点>` 因把 `.git/` 与仓库级 docs/handoff 也纳入比对而 FAIL（历史行为，非本轮引入，未改）。

## 6. 下一步

按 `docs/plan-2026-12-29-error-reduction.md` §5 / §6 推进 P1 / P2；下一棒先读本文件 + 计划 §5/§6。
