# Handoff：降错计划收口 + skill-forge 技能优化（v5.19.0）与入库

- 日期：2026-12-30
- 仓库：`F:\soft\00selfmade\long-doc-processor`（分支 `main`）
- 依据：`docs/plan-2026-12-29-error-reduction.md`（P0/P1/P2 已全部完成）
- 前棒：`docs/handoff-2026-12-29-error-reduction-p0.md` / `-p1.md` / `-p2.md`
- 状态：**降错计划 P0/P1/P2 + skill-forge 优化 v5.19.0 + 5 部署点同步 + 项目备份 + commit/push 全部完成**

## 1. 背景与目标

降错计划 `docs/plan-2026-12-29-error-reduction.md` 的 P0/P1/P2 三批已完成（v5.16–v5.18，见前三份 handoff）。
本轮按用户指令：
1. 调用 `/skill-forge` 优化技能，使其符合最优化实践标准；
2. 更新 MiniMax Code 部署的技能（`D:\Users\Duanyi\.minimax\skills\long-doc-processor`）与项目目录备份；
3. commit / push 提交到 GitHub（`https://github.com/kizemo/long-doc-processor.git`，分支 `main`）。

## 2. 本轮改动（skill-forge 优化）

### 2.1 审计前后对比（skill-forge v0.2.0，`scripts/run.py --scope audit-only`）

| 指标 | 优化前 | 优化后 |
|---|---|---|
| root_cause | `routing`（description 未以 `Use when` 开头） | `other`（无阻塞根因） |
| index（frontmatter token，预算 ~100） | 1022 tok（OVER） | **96 tok**（达标） |
| load（正文 token，预算 ~5000） | 45405 tok（OVER） | **2704 tok**（达标） |
| verify | — | `det=True accept=True` |

### 2.2 SKILL.md 重构

- `SKILL.md`：1245 行 / 90421 字符 → **108 行 / 6028 字符**，重写为精简运行手册
  （读取条件表、三段式总流程、必做清单 6 步、核心不变量、验收与停止条件、Gotchas 高频项、变更节）。
- 原内容逐字迁出到 `references/`（按读取条件按需读取）：
  - `references/change-log.md`（650 行 / 39715 字符）— 原「v5.15 重大变更」至 Gotchas 节之前
  - `references/core-runbook-full.md`（288 行 / 21747 字符）— 原 Gotchas 节至「实现状态说明」之前
  - `references/impl-status-and-versioned-gotchas.md`（307 行 / 28450 字符）— 原「实现状态说明」至文件末
- 新 frontmatter（路由触发器标准）：

```yaml
---
name: long-doc-processor
description: Use when 整多份长文档或音视频为图文页面；非单段视频/小改稿。
version: 5.19.0
triggers:
  - 整合文档
  - 长文档净化
  - 音视频转写
  - 讲义HTML
mutating: true
brain_first: exempt
when_to_use: 长文档转图文 HTML+recap 全流程。
---
```

### 2.3 配套改动

- `scripts/validate_skill.py`：新增 `estimate_body_tokens()`（CJK ≈1 token/字、其余 3.5 字符/token，与 skill-forge 同口径）；`MAX_SKILL_BODY_TOKENS` 30000 → **5000**；description 校验改为接受 `Use when` 或 `Load when`。
- 项目备份：`history/v5.19.0-skillforge-optimized/`（125 个文件：`SKILL.md`、`README.md`、`references/`、`scripts/` 全量快照，排除 `__pycache__` / `*.pyc` / `.pytest_cache`）。
- 5 部署点同步（`tmp/sync_v519.py`，白名单 5 文件：`SKILL.md`、`scripts/validate_skill.py`、`references/change-log.md`、`references/core-runbook-full.md`、`references/impl-status-and-versioned-gotchas.md`）：
  - `D:\Users\Duanyi\.claude\skills\long-doc-processor` copied=5 mismatch=[]
  - `E:\Users\Duanyi\.claude\skills\long-doc-processor` copied=5 mismatch=[]
  - `C:\Users\Duanyi\.claude\skills\long-doc-processor` copied=0 mismatch=[]（与 D 同源/junction）
  - `D:\Users\Duanyi\.minimax\skills\long-doc-processor`（MiniMax Code 部署点）copied=5 mismatch=[]
  - `C:\Users\Duanyi\.workbuddy-ai\skills\long-doc-processor` copied=5 mismatch=[]
- skill-forge 运行产物（`audit-report.md`、`best.md`、`skillopt-benchmark.jsonl`、`.skill-forge-baseline.json`）移入 `tmp/skillforge-2026-12-30/`，不入库。
- 本次 commit 一并提交 P0/P1/P2 全部降错改动（脚本、测试、夹具、文档、计划）与本次 v5.19.0 优化，以及项目备份目录。

## 3. 验收证据

- `scripts/validate_skill.py "F:\soft\00selfmade\long-doc-processor"` → `OK: ... passed all checks`，rc=0
- skill-forge 最终审计：`root_cause=other index=96tok load=2704tok`，`det=True accept=True`，`materialize: wrote best.md`
- 全量回归：`1219 passed, 9 warnings, 10 subtests passed in 101.45s`，rc=0（`tmp/p3_full_pytest.txt`）
- 部署同步回读：5 部署点逐文件 sha256 `mismatch=[]`；备份 125 文件
- git：白名单逐文件 add → commit `7763e14`（168 files changed, 63274 insertions）→ 推送 `355a1d7..7763e14 main -> main`，成功
- 推送踩坑：本次 `-c http.proxy= -c https.proxy=` 直连在 300s 后 `Connection timed out`；系统代理（`127.0.0.1:7897`，Clash Verge）下默认 schannel 报 `SSL/TLS handshake failed`；改用 **`git -c http.sslbackend=openssl push origin main`**（走系统代理 7897）推送成功。下次推送遇到同类报错直接换这条命令。

## 4. 已验证 / 推断 / 未验证

- 已验证：§3 各命令输出；skill-forge 产物文件已移出仓库根且未跟踪；SKILL.md 索引/加载层均落入预算。
- 推断：无。
- 未验证：`validate_skill.py --compare <部署点>` 历史 FAIL 未改（P0 已知，非本轮引入）；`scripts/extract_terms.py:41` 的 `SyntaxWarning: "\("` 历史遗留未修；skill-forge forward 阶段依赖的 `gbrain` 本机不存在，`--scope audit-only` 下 accept=True 不影响结论。

## 5. 下一步

降错计划与技能优化均已收口。后续可选：
1. 若需继续降错，在 `docs/plan-2026-12-29-error-reduction.md` 另立 P3；
2. 将 P2-1 接线到仓库外的外部驱动（`G:\study\2026-12_智篆\tmp\_driver_ai.py` step 20 `check_recap.py --main-md`），需用户授权；
3. 修复 `scripts/extract_terms.py:41` 的 `SyntaxWarning`（小改，一行 raw string）。

## 6. 相关路径

- 计划：`F:\soft\00selfmade\long-doc-processor\docs\plan-2026-12-29-error-reduction.md`
- 前棒 handoff：`F:\soft\00selfmade\long-doc-processor\docs\handoff-2026-12-29-error-reduction-p0.md`、`-p1.md`、`-p2.md`
- 技能：`F:\soft\00selfmade\long-doc-processor\SKILL.md`
- 项目备份：`F:\soft\00selfmade\long-doc-processor\history\v5.19.0-skillforge-optimized\`
- 部署点：`D:\Users\Duanyi\.minimax\skills\long-doc-processor\`
- 测试输出：`F:\soft\00selfmade\long-doc-processor\tmp\p3_full_pytest.txt`
