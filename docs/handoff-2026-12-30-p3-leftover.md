# Handoff：降错计划 P3 收尾遗留（v5.20）—— validate_skill --compare 假 FAIL 修复 + SyntaxWarning 清理

- 日期：2026-12-30
- 仓库：`F:\soft\00selfmade\long-doc-processor`（分支 `main`）
- 依据：`docs/plan-2026-12-29-error-reduction.md` §10（新增 P3）；前棒 `docs/handoff-2026-12-30-skillforge-optimization.md` §5「下一步」
- 前棒：`docs/handoff-2026-12-30-skillforge-optimization.md`、`handoff-2026-12-29-error-reduction-p0/p1/p2.md`
- 状态：**P3 三项已落地并验证，已 commit `356821b` 并推送 `origin main`**（`f79bf26..356821b`，131 文件）；5 部署点已同步；项目备份 `history/v5.20.0-p3-leftover/`（125 文件）

## 1. 背景与目标

前棒 handoff §5「下一步」列三项：
1. 若需继续降错，在 `docs/plan-2026-12-29-error-reduction.md` 另立 P3；
2. 将 P2-1 接线到仓库外驱动 `G:\study\2026-12_智篆\tmp\_driver_ai.py` step 20（**需用户授权，未动**）；
3. 修复 `scripts/extract_terms.py:41` 的 `SyntaxWarning: "\("`（一行 raw string）。

本轮完成第 3 项，并立 P3 把前几棒反复标注「历史 FAIL 未改」的 `validate_skill.py --compare` 修掉，同时让 `validate_skill.py` 第 7 项编译检查把 SyntaxWarning 判失败（防同类回归）。

## 2. 本轮改动（已入库 commit `356821b`）

- `scripts/extract_terms.py` — **P3-3**：`extract_from_text` docstring 改 raw string（`r"""..."""`）。原 `**GMV**\(通用\)` 的 `\(` 是非法转义；Python 3.12–3.13 发 SyntaxWarning，3.14 在 warnings→error 下直接 SyntaxError。
- `scripts/validate_skill.py`：
  - **P3-1 `--compare` 只比技能载荷**：新增 `SKILL_PAYLOAD_FILES=("SKILL.md","README.md","task.md")`、`SKILL_PAYLOAD_DIRS=("references","scripts","tests")`、`_skill_payload_files()`（排除 `__pycache__`/`.pytest_cache`）、`_norm_newlines()`（CRLF↔LF 归一）。`check_deployment_consistency()` 不再全量 `rglob` 仓库根——原实现把 `docs/` `history/` `handoff-*.md` `.gitignore` `.git/` 等仓库级文件当部署文件比对，报几百条 `FAIL: Claude missing`（历史假 FAIL）；同时部署点少数文件是 CRLF、仓库是 LF（同源），归一后不再误报 `content differs`。
  - **P3-2 编译检查判 SyntaxWarning**：check_skill 第 7 项 `compile()` 包进 `warnings.catch_warnings()` + `simplefilter("error", SyntaxWarning)`，`except (SyntaxError, SyntaxWarning)` 记 issue（旧写法只捕 SyntaxError，SyntaxWarning 只打印不判失败）。
- `tests/test_validate_skill.py` — 新增 3 条（总 5 条）：`test_check_skill_flags_syntax_warning`（非法转义判失败；3.14 为 SyntaxError / 3.12–3.13 为 SyntaxWarning，两者都接受）、`test_check_deployment_consistency_payload_only_and_crlf`（仓库级文件与 CRLF 不报 FAIL）、`test_check_deployment_consistency_flags_missing_and_diff`（缺载荷文件/内容差异要报）。
- `SKILL.md` — 版本 5.19.0 → **5.20.0**（frontmatter + H1）；变更节新增 v5.20 一行。
- `docs/plan-2026-12-29-error-reduction.md` — 新增 §10「P3 明细（2026-12-30 收尾遗留，v5.20）」：P3-1/2/3 表 + 验收。
- `docs/handoff-2026-12-30-p3-leftover.md`（本文件）。
- `history/v5.20.0-p3-leftover/` — 项目备份快照（125 文件：`SKILL.md`、`README.md`、`references/`、`scripts/`，排除 `__pycache__` / `*.pyc` / `.pytest_cache`）。
- `tmp/sync_v520.py` — 5 部署点同步 + 备份脚本（白名单 4 文件：`SKILL.md`、`scripts/validate_skill.py`、`scripts/extract_terms.py`、`tests/test_validate_skill.py`）。

## 3. 验收证据

- `python scripts/validate_skill.py .` → `OK: ... passed all checks`，rc=0；stderr 不再出现 `SyntaxWarning: "\("`
- `python scripts/validate_skill.py . --compare <5 部署点>` → 5/5 `OK`，rc=0（历史 FAIL 清零；修复前该命令输出数百条 `FAIL: Claude missing` + 3 条 `content differs`）
- `python -m pytest tests/test_validate_skill.py -q` → 5 passed
- 全量回归：`python -m pytest tests -q` → **1222 passed, 8 warnings, 10 subtests passed in 73.41s**，rc=0（较前棒 1219 多 3 条 = 本轮新增 validate_skill 测试）
- 部署同步（`tmp/sync_v520.py`）：copied D-claude 4 / E-claude 4 / C-claude 0（与 D 同源 junction）/ mcode 4 / workbuddy 4，`mismatch=[]`；逐文件 sha256 回读一致
- 备份快照 125 文件

## 4. 已验证 / 推断 / 未验证

- 已验证：上文 §3 各命令输出；`--compare` 修复前后行为对比（修复前 `FAIL: Claude missing: .gitignore / handoff-*.md...`，修复后 5 点全 OK）；`extract_terms.py` 在 `-W error::SyntaxWarning` 下 `py_compile` 通过；全仓库 `scripts/*.py` 编译扫描仅此一处告警。
- 推断：无。
- 未验证 / 未动：
  - 入库：已按用户点名执行 commit `356821b`（131 文件）并推送 `origin main`（`f79bf26..356821b`，推送命令 `git -c http.sslbackend=openssl push origin main`）；工作区仅剩未跟踪草稿 `.tmp_p3/`、`.tmp_probe/`、`_polish.py`、`tmp/` 未入库；
  - 下一步第 2 项（外部驱动 `G:\study\2026-12_智篆\tmp\_driver_ai.py` step 20 接线 `check_recap.py --main-md`）**未动**——仓库外文件，需用户授权；
  - `skill-forge` forward 阶段依赖的 `gbrain` 本机不存在（环境限制，未处理）。

## 5. 下一步

1. ~~按用户逐文件点名决定是否 commit / push~~ —— 已于 2026-12-30 完成：commit `356821b`，推送 `f79bf26..356821b`（推送命令 `git -c http.sslbackend=openssl push origin main`；直连 300s 超时、schannel 握手失败时走系统代理 7897 + openssl 后端可通过）；
2. 外部驱动接线：`G:\study\2026-12_智篆\tmp\_driver_ai.py` step 20 加 `check_recap.py --main-md`——需用户授权后在外部仓库进行；
3. 降错计划 P0–P3 已全部收尾、无待办；如需继续，建议以真实文档样本跑一轮 `quick_gate` / `hapax_audit` / `format_sanity_check` 收集误报率（方案 §9「推断（未量化）」）。

## 6. 相关路径

- 计划：`F:\soft\00selfmade\long-doc-processor\docs\plan-2026-12-29-error-reduction.md`（§10 P3）
- 前棒 handoff：`docs/handoff-2026-12-30-skillforge-optimization.md`
- 技能：`F:\soft\00selfmade\long-doc-processor\SKILL.md`（v5.20.0）
- 备份：`F:\soft\00selfmade\long-doc-processor\history\v5.20.0-p3-leftover\`
- 部署点：`D:\Users\Duanyi\.minimax\skills\long-doc-processor\` 等 5 处
- 同步脚本：`F:\soft\00selfmade\long-doc-processor\tmp\sync_v520.py`
