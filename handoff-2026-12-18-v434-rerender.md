---
topic: 链任务模型对齐 + v4.33 图元族全覆盖重渲染
date: 2026-12-18
status: 两条线均收官（模型对齐已 commit+push；重渲染四道门禁全绿）
---

# handoff · 模型对齐 + 低价引流图元族全覆盖重渲染

## 1. 本轮完成摘要

| 线 | 结果 |
|---|---|
| 链任务模型对齐 | 5 项目 `relay.json` + 5 项目 `start-relay.ps1` + agentask-relay 工具包（源仓 + 安装副本）全部 `minimax/MiniMax-M3` → **`minimax/MiniMax-M3.1-Flash`**；逐仓 commit，5/6 已 push |
| 低价引流重渲染 | 长文 **12 → 15 图元 / 15 族**、recap **10 → 13 图元 / 13 族**；四道门禁全绿；术语零残留 |

## 2. 模型对齐（用户指令：「修改后台任务及链任务的大模型和当前主会话大模型保持一致」）

### 2.1 落点（比上份 handoff 多找到 3 处）

| 类别 | 文件 | 改前 → 改后 |
|---|---|---|
| 链状态 | `flowmind/docs/relay.json`、`FluxFile/docs/relay.json`、`fluxlog/docs/relay.json`、`rime_claude/docs/relay.json` | `model_policy.preferred` |
| 链状态 | `ecclaw/docs/relay/ledger-moved-2026-12-18-phase195c54chain.json` | 同上（**ecclaw 的 `docs/relay.json` 已在工作区被删**，活链状态搬到了 `docs/relay/ledger-moved-*.json`） |
| 启动脚本 | 5 项目各自的 `docs/relay/start-relay.ps1` | `preferred = 'minimax/MiniMax-M3'` → 新的 |
| 工具包 | `agentask-relay/tool/scripts/install-relay.ps1`、`tool/templates/start-relay.ps1`、`tool/templates/ADAPTATION-QUESTIONS.json`（2 处）、`scripts/selftest.ps1`（2 处）、`device/start-relay.ps1` | `model_primary` / `preferred` / hint |
| 安装副本 | `D:/Users/Duanyi/.claude/skills/agentask-relay/{scripts/install-relay.ps1, templates/start-relay.ps1, templates/ADAPTATION-QUESTIONS.json}` | 与源仓逐字一致（已核对 diff = SAME） |

**未改**（有意）：
- `model_policy.fallback_day / fallback_night`（降级预案，另议）
- `stages[] / sessions[]` 里的历史 `model` 记录（史实）
- `tool/references/*` 与 `examples/practilog/*`、`reports/*`（历史归档/示例/报告）

### 2.2 commit / push

| 仓 | commit | push |
|---|---|---|
| agentask-relay | `5cab1a7` | ✅ main |
| ecclaw | `1ff0e6f` | ✅ main |
| flowmind | `71ad432` | ❌ **未 push**（当前分支 `feat/stage3-r06-w1-w3`，无 upstream；建远端分支需用户确认） |
| FluxFile | `e38299ac` | ✅ main |
| fluxlog | `223b5cb` | ✅ main |
| rime_claude | `800925a` | ✅ `feat/100-cloud-sync` |

`rime_claude/docs/relay.json` 被 `.gitignore:206` 忽略 ⇒ 只能落盘、无法进版本库（已核对）。

### 2.3 定时任务 provider（未做，需用户拍板）

`ScheduledTask.update` 不接受 `model/providerId`（实测三次被 schema 拒）。
两条任务 `24a5f43e`（阿伟低价引流_定时）、`81c6c551`（重启C52任务_定时）都是 `completed/disabled`，
model 名已是 `MiniMax-M3.1-Flash`，只是 providerId 挂在 `MiniMax`(d62a63c5) 而非主会话的
`MiniMax M-Plan`(dbe517a4)。要改只能**删除重建**或改 cc-haha 后端存储 ⇒ **先问用户**。

## 3. 低价引流重渲染（v4.33 图元族全覆盖）

### 3.1 关键事实

- 上份 handoff 说「产物侧尚未用新族重渲染」**已过期**：v4.33 首次重渲染发生在 2026-12-18 09:01–09:04
  （12 族 / 10 族），本轮是在此基础上**补齐到族全覆盖**。
- `render_figures.FIG_TYPES` 共 16 族，但 **`交互` 没有 builder**（P3 前置留空）⇒
  **可渲染上限 = 15 族**。本轮长文用满 15 族。
- recap 全文只有 **13 个有正文的模块**（另 5 个是 PART 分隔段）⇒ **recap 上限 = 13 族**，本轮用满。

### 3.2 本轮改的脚本（都在 `G:\study\阿伟低价引流\tmp\`，项目级，非技能侧）

`_longfigs_gen_v433.py`
- `TYPES` 扩到 15 可渲染族（加 `叙事块`）
- 新增 `TYPES_RECAP`（13 族，8 个新族排前面 ⇒ recap 是「视觉门面」）
- `CONTRACT` / `MIN_SIZE` 加 `叙事块`（`quote` 必填）
- `minhint()` 加每族枚举约束（`tone`/`level` 合法值），减少 LLM 产出被下游 `validate_spec` 拒收

`_recapfigs_gen_v433.py`
- 族轮转改用 `G.TYPES_RECAP`，`n_pick` 默认 13
- `ground_quote(..., prose_only=True)`：跳过表格行（`|…`）—— 引述卡要一句话不是一行表格
- **`叙事块` 的 `data.quote` 非逐字 ⇒ 自动接地到源稿散文行**
  （门禁 R3 只查 `source`，查不到 `data.quote` ⇒ 复发过一次「引述卡显示改写句」的保真缺陷）

### 3.3 产物（已提升为活产物）

```
G:\study\阿伟低价引流\output\低价引流_cleaned.md    80,074 B
G:\study\阿伟低价引流\output\低价引流_final.html    96,097 B   （15 图元）
G:\study\阿伟低价引流\output\低价引流_recap.html   50,465 B   （13 图元）
```

### 3.4 门禁（四道 + 附加，全绿）

| 门禁 | 结果 |
|---|---|
| `verify_all` | ✅ 全部验证通过（含 HEADING_NUMBER_FORM 第 18 条） |
| `check_html_anchors` | ✅ PASS（14 目录锚点 / 无断链 / 82 个有 id 元素） |
| `check_visual_diversity` | ✅ PASS（15/15，15 族各 1） |
| `check_recap` | ✅ PASS（13/13，R1–R8 全过，13 模块） |
| 附加 | `verify_html` ✅ / `check_long_paragraphs` ✅（超阈 0）/ `regression_test` ✅ 1/1 |

术语零残留：老词（万象点睛/万象台/空RY/全店全店/牛打法）**0 处**；
新词万相点睛 19 / 万相台 3 / 全店全站 7 / 控ROI 6 / 引流打法 4（长文）。

备份：`tmp/_superseded/v434/`（旧产物一律 `mv`，不删）。

### 3.5 复跑方式

```bash
cd "G:/study/阿伟低价引流/tmp"
PYTHONIOENCODING=utf-8 python _driver.py 20      # 只复跑门禁，不触 LLM
```
**不要带 13 / 17**（会触发 LLM 重生成 spec / recap）。

## 4. 未提交项（新会话第一件事）

本会话结束前触发 **ctx-budget-guard 硬闸门（160,535 > 160,000）**，Bash 被拒 ⇒
以下两个文件**已落盘但未 commit**（需下一会话补）：

```
git add handoff-2026-12-18-v434-rerender.md prompt-v434-next.md
git commit -m "docs: 2026-12-18 交接（链任务模型对齐 + v4.33 图元族全覆盖重渲染）"
git push origin main
```

`G:\study\阿伟低价引流\task.md` 也已更新（该目录**不是 git 仓**，无需提交）。

## 5. 下一轮候选

1. **定时任务 provider 归一**（需用户先拍板，见 2.3）。
2. **flowmind 分支 push**（需用户确认是否建远端分支）。
3. **图元密度**（低价引流主线的新方向）：对照样本 = 2026-12-15 取证的微信输入法 AI 录音笔 recap
   （`C:\Temp\vt1..vt4_frame.html`、`vt_census.txt`：4 页 recap / **58 figure** / 27 inline SVG /
   100% 带 data-visual-*）。现状长文 15 张 / recap 13 张 ⇒ 差距主要在**数量与版面密度**，
   不再是族覆盖。深挖方向：单模块多图元、图元与正文行内混排、recap 分页。

## 6. 环境与避坑

- **上下文**：本轮结束约 154K/200K。ctx-budget-guard ≥160K 会硬闸门（Bash/Read 全拒）⇒ 被拦就写 handoff 后开新会话。
- **额度**：MiniMax M-Plan 分 5 小时块（00/05/10/15/20 点）。本轮 20:00 块内跑了 28 次图元 LLM 生成（15 长 + 13 recap），
  全部走 `--model MiniMax-M3`。
- ⚠️ **技能 LLM 步骤只能用 `MiniMax-M3`**：`MiniMax-M3.1-Flash` 是强制 thinking 模型，
  `_llm_vision.call_vision` 取 `content[0].text` 会抛 AttributeError。
  （本轮「模型对齐」只针对**链任务/定时任务**，与技能 LLM 步骤无关，别混。）
- **禁删**：定时任务 / relay.json / 工具包一律不删；旧产物只 `mv` 到 `tmp/_superseded/<批次>/`。
- **pytest 必须带** `--continue-on-collection-errors`；测试基线 413 passed + 46 failed + 16 errors（既存债）。
- **关机定时器**必须走 PowerShell（Git Bash 里 `shutdown /s` 被 MSYS 转成 `S:/`）。
