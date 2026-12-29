# Handoff：降错优化方案 P1 六项落地（v5.17）

- 日期：2026-12-29
- 仓库：`F:\soft\00selfmade\long-doc-processor`
- 依据：`docs/plan-2026-12-29-error-reduction.md`（§3 总览 / §5 P1 明细 / §7 验收与回归）
- 前棒：`docs/handoff-2026-12-29-error-reduction-p0.md`（P0 五项已落地）
- 状态：**P1 六项已落地并验证，未 commit / 未 push**（按惯例等用户逐文件点名）；P2 未动

## 1. 背景与目标

P0 把「修复层」次生错误机械拦住。P1 针对「发现层 / 源头」：ASR 罕见错词审不全（P1-1 hapax 审计）、误听纠错要跑 LLM 才能出候选（P1-2 `--candidates` 单源候选）、旧词残留与同义漂移无人查（P1-3）、格式类硬伤（IP / 模型名 / 量级 / 缩写 / 枚举数）无检查（P1-4）、可选 ASR 脚本没写进驱动流程（P1-5）、《AI工作台》纠错清单的 25 项误听没回填词表（P1-6）。全部只报不改。

## 2. 本轮改动（全部在工作区，未入库）

新增脚本（均只报不改、无新依赖、不调 LLM）：

- `scripts/hapax_audit.py` — **P1-1 hapax 审计**：CLI `--md --terms --corrections --lexicon-lock --out --json --top --max-len`；信号打分（+3 拼音近邻高频词 / +2 罕见字(字频≤2, 最多+2) / +2 紧贴数字单位 / +2 紧贴英文缩写 / +1 词长 3–5）；围栏代码块屏蔽；vocab（COMMON_WORDS + DEFAULT_TERMS + asr_corrections + terms + lock）过滤；首/尾 bigram 频次 ≥5 的碎片过滤。rc 恒 0。
- `scripts/synonym_drift_check.py` — **P1-3 同义词漂移**：CLI `--md --lock --corrections --report --top`；Rule A：`wrong_terms` 旧词残留（旧词≥1 且正确词≥2）；Rule B：`protected_terms` 出现 0 次且 `paraphrase_ok` 近似改写≥2（限 curated 来源、≥3 字纯中文、排除子串关系）。另合并 `asr_corrections.yaml` 的 `wrong_terms`。有告警 rc=1。
- `scripts/format_sanity_check.py` — **P1-4 格式自洽**：CLI `--md --report`；5 规则 IPV4_SHAPE / MODEL_FAMILY（GPT 版本白名单、GBT 误写、多宝 DPC）/ MAGNITUDE（≥100 亿元、≥1,000,000 万元）/ ABBR_EXPAND（AI/FDE/DPC 等缩写首现需中文括号展开）/ ENUM_COUNT（声明数量词与紧随列表项数不符）；围栏屏蔽。有发现 rc=1。
- `tests/test_hapax_audit.py` / `tests/test_synonym_drift_check.py` / `tests/test_format_sanity_check.py` / `tests/test_asr_context_audit_candidates.py`（共 15 条）
- `docs/handoff-2026-12-29-error-reduction-p1.md`（本文件）

修改：

- `scripts/asr_context_audit.py` — **P1-2 单源候选**：新增 `single_source_suspects()` / `render_single_source_report()`；`--dst` 变为可选（非 `--candidates` 模式缺失时返回 2）；新增 `--candidates`、`--lexicon-lock`；`--candidates` 模式不调 LLM、不写 dst，输出单源 suspected 表（词 / 所在行 / 次数 / 近邻候选 / 触发 / 置信度 / 是否被 lexicon 覆盖），可写 `--report` 与 `--candidates-out`。
- `references/asr_corrections.yaml` — **P1-6 错词回填**：追加「v5.16 降错优化 P1-6（AI工作台）」30 条，覆盖《纠错清单-2026-12-29-AI工作台对照飞书课堂记录》§一 25 项（如 `私有岗位认证→私有岗位 Agent`、`岗位认证→岗位 Agent`、`女佣护马甲主图生产→羽绒服马甲主图生产`、`内容程度→内容权限`、`流程SQL→流程 Skill`、`GPT-6.3→GPT-5.5`、`多宝 DPC→豆包`、`198.168→192.168`、`容光分析方法→人群场景分析方法` 等，含 context 限定项）。PyYAML 解析：rules 98, dup 0。
- `SKILL.md` — **P1-5 驱动接线留痕**：新增「v5.17 新增」节 + 「可选 ASR 脚本与触发时机」表（`asr_quality_check.py` / `glossary_expand.py` / `extract_terms.py` / `build_per_lecture_asr_corrections.py`；`_driver_ai.py` 实测 0 引用 ⇒ 标为可选步骤 + 何时必须用）；版本 5.16.0 → **5.17.0**。
- `tests/regression_cases/error_reduction_2026-12-29/final_green.md` 与 `final_green.html` — 补正 `配置流程SQL与调用代码后` → `配置流程 Skill 与调用代码后`。**原因**：P1-6 把 `流程SQL→流程 Skill` 写入词表后，`check_quality_gates` 新增报出 L1624「疑似误听 '流程SQL'→'流程 Skill'」（真实残留，synonym_drift_check 在终版也命中同一处），故把应绿夹具补正为真绿。

## 3. 验收证据

- P1 新测试：`15 passed, 2 warnings in 4.92s`（`tmp/p1_new_tests.txt`）
- 夹具相关回测：`tests/test_apply_patch.py` + `tests/test_quick_gate.py` → `12 passed in 17.04s`
- 全量回归：`1213 passed, 9 warnings, 10 subtests passed in 195.11s`，rc=0（`tmp/p1_full_pytest2.txt`）
- `validate_skill.py "F:\soft\00selfmade\long-doc-processor"` → `OK: ... passed all checks`，rc=0
- 漂移实测：`first_red.md` 报 3 处旧词残留（`岗位认证` 2/12、`私有岗位认证` 1/3、`流程SQL` 1/2）；`final_green.md` 报 1 处（`流程SQL`，已在夹具补正）
- 部署同步：`tmp/p1_sync_v517.py` 白名单 30 文件 × 5 部署点，回读 sha256 `round_sha_mismatch=none`；复制量 D-claude 12 / E-claude 12 / C-claude 0 / mcode 12 / workbuddy 12

## 4. 已验证 / 推断 / 未验证

- 已验证：上文 §3 各命令输出；P1 脚本对红/绿夹具的行为已在测试与实测中确认。
- 推断：无。
- 未验证：未 commit / push；P2（`check_recap` mtime 硬门禁、`apply_patch_and_gate.py`、`references/external-ref-capture.md`）未开始；`validate_skill.py --compare <部署点>` 历史 FAIL 未改（P0 已知，非本轮引入）；`scripts/extract_terms.py:41` 的 `SyntaxWarning: "\("` 历史遗留未修。

## 5. 下一步

按 `docs/plan-2026-12-29-error-reduction.md` §6 推进 P2；下一棒先读本文件 + 计划 §6。
