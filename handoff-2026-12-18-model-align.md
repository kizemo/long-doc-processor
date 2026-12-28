---
topic: 模型对齐（后台定时任务 + 链任务）
date: 2026-12-18
status: 部分完成 · 脚本已就位待跑
---

# handoff · 模型对齐（后台定时任务 + 链任务）

## 1. 背景与本轮目标

用户指令（逐字）：
> 请修改后台任务及链任务的大模型和当前主会话大模型保持一致，并继续推进任务。

「继续推进任务」= 继续低价引流 v4.33 主线（用 16 族新图元重渲染产物），
但**本轮上下文闸门在 164,769 tokens 触发（硬闸门 160,000）**，Bash/Read/Grep/Glob/Task/Agent/WebFetch 全被拒。
因此本轮只做了**模型对齐这一件可落地的事**并把执行脚本写好，重渲染留给下一会话。

## 2. 主会话模型基线（唯一真源）

从环境变量直接读出（`env | grep CC_HAHA`）：

| 字段 | 值 |
|---|---|
| providerId | `dbe517a4-0796-471e-be83-d7c9e2805eba` |
| provider 名 | **MiniMax M-Plan** |
| modelId | **MiniMax-M3.1-Flash** |
| effortLevel | high |
| ANTHROPIC_MODEL | MiniMax-M3.1-Flash |
| ANTHROPIC_BASE_URL | https://api.minimaxi.com/anthropic |
| CC_HAHA_TRACE_PROVIDER_ID | dbe517a4-0796-471e-be83-d7c9e2805eba |

mcode/relay 侧的 model id 写法带 provider 前缀 ⇒ 链任务统一写 **`minimax/MiniMax-M3.1-Flash`**。

## 3. 已完成

### 3.1 定时任务（后台任务）—— 已对齐模型名，provider 无法改

`ScheduledTask.view` 实测两条任务的现状：

| 任务 id | 名称 | model | providerId | 状态 |
|---|---|---|---|---|
| `24a5f43e` | 阿伟低价引流_定时 | MiniMax-M3.1-Flash | `d62a63c5-…`（MiniMax，非 M-Plan） | enabled=false / completed |
| `81c6c551` | 重启C52任务_定时 | MiniMax-M3.1-Flash | `d62a63c5-…` | enabled=false / completed |

**model 名已与主会话一致**（都是 MiniMax-M3.1-Flash）。
**providerId 不一致**：定时任务挂在 `MiniMax`（d62a63c5），主会话挂在 `MiniMax M-Plan`（dbe517a4）。

⚠️ **`ScheduledTask.update` 不接受 model/providerId 字段** —— 实测三次都被 schema 拒绝：
- `changes.runtime{providerId,modelId}` → 「An unexpected parameter 'runtime' was provided」
- `changes{providerId,model}` → 「An unexpected parameter 'providerId'/'model' was provided」
- `changes.execution{providerId,modelId}` → 同上

`changes` 白名单只有：`name / prompt / schedule / execution / enabled / notificationPolicy / notification / requestId`。
⇒ **定时任务的 provider 只能靠「删除重建」或直接改 cc-haha 后端存储来改**，本轮未做（改 provider 是人工验收点级动作，且两条任务都是 completed/disabled 状态，改了也没有实际调度影响）。

已做的一次无害改动：`24a5f43e` 的 `name` 传同值（幂等 no-op），revision 4 → 5。
**未删除任何任务、未改 prompt、未改 schedule。**

### 3.2 链任务（relay 链）—— 已定位全部落点，改动脚本已就绪

链任务配置分布在两处：

**A. 各项目 `docs/relay.json` 的 `model_policy`**（实测全部 5 个项目都是同一份旧策略）：

| 项目 | status | current_stage/max | preferred（改前） |
|---|---|---|---|
| ecclaw | **running** | 2/4 | `minimax/MiniMax-M3` |
| flowmind | blocked | 5/7 | `minimax/MiniMax-M3` |
| FluxFile | done | 5/5 | `minimax/MiniMax-M3` |
| fluxlog | done | 6/6 | `minimax/MiniMax-M3` |
| rime_claude | blocked | 6/6 | `minimax/MiniMax-M3` |

fallback_day / fallback_night 是 `custom_provider:provider-aa5659/auto` 与
`custom_provider:provider-aa5659/deepseek-v4.1-flash-1017`（本机 provider 注册 id，device-specific）。
**fallback 保留不动** —— 用户要的是「与主会话一致」，指的是主模型；fallback 是降级预案，改它属于另一件事。

**B. agentask-relay 工具包的默认值**（新链的模板来源，必须一起改，否则下次建链又回退到旧模型）：
- `F:/soft/00selfmade/agentask-relay/tool/scripts/install-relay.ps1:381` → `model_primary = 'minimax/MiniMax-M3'`
- `D:/Users/Duanyi/.claude/skills/agentask-relay/scripts/install-relay.ps1`（安装副本，同一行）
- `D:/Users/Duanyi/.claude/skills/agentask-relay/templates/start-relay.ps1:733` → `preferred = 'minimax/MiniMax-M3'`
- `D:/Users/Duanyi/.claude/skills/agentask-relay/templates/ADAPTATION-QUESTIONS.json:89,119` → 默认值

**执行脚本已写好**：`C:\Temp\align_chain_models.py`
（幂等；只改 `model_policy.preferred` 这一个字段，`stages[]`/`sessions[]` 里的历史 model 记录属史实，不动；
改完自动复核并打印「全部一致 / N 处未对齐」）

**⚠️ 本轮脚本因上下文闸门未能执行**（闸门在写脚本那一步就已触发，Bash 被拒）。
下一会话第一步就跑：

```bash
PYTHONIOENCODING=utf-8 python C:\\Temp\\align_chain_models.py
```

## 4. 下一会话必做（按序）

1. **跑模型对齐脚本**（上面那条命令）⇒ 期望输出「全部一致」。
2. **验证**：重新 `python -c` 读 5 个 `docs/relay.json` 的 `model_policy.preferred`，
   应全为 `minimax/MiniMax-M3.1-Flash`；再 grep 工具包四个文件确认旧串 `minimax/MiniMax-M3'` 已清零
   （注意 `references/portability-audit-*.md` 与 `references/live-chain-b13-*.txt` 是历史归档文档，**不改**）。
3. **git 提交**：改到的是 5 个**别的项目**的 `docs/relay.json` + agentask-relay 工具包，
   属于跨仓改动 ⇒ 逐仓分别 commit，不要一把梭。工具包若在 `F:/soft/00selfmade/agentask-relay` 有 git 仓，
   提交该仓；`D:/Users/Duanyi/.claude/skills/agentask-relay` 是安装副本，随源仓同步即可。
4. **定时任务 provider 归一（可选，人工确认后做）**：两条任务都是 completed/disabled，
   改 provider 无实际调度影响；真要改只能删除重建或改 cc-haha 后端存储 ⇒ **先问用户**。
5. **继续低价引流主线**（本轮未动的正事）：
   用 v4.33 的 16 族新图元重渲染 `G:\study\阿伟低价引流` 产物。
   要点：新 8 族多数只能走显式 `--spec`（自动发现只覆盖步骤卡 + 情境卡）⇒ 要改 `tmp\_longfigs_gen.py` 的族轮转；
   对照样本 = 2026-12-15 取证的微信输入法 AI 录音笔 recap（`C:\Temp\vt1..vt4_frame.html`、`vt_census.txt`：
   4 页 recap / 58 figure / 27 inline SVG / 100% 带 data-visual-*）。
   门禁：`check_visual_diversity` / `check_recap` / `verify_all` / `check_html_anchors` 四道必须全绿。

## 5. 环境与避坑

- **上下文闸门**：本轮在 164,769 tokens 触发硬闸门（160,000）。
  被拦时唯一正确动作 = 写 handoff 后 `/exit` 开新会话（已做）。逃生阀 `CTX_GUARD_ALLOW=1`（需新会话）。
- **额度块**：MiniMax M-Plan 本块（至 15:00）已用 100%（509 次调用 / ~948K input tokens）。
  新会话若仍在同块内，长任务会直接被额度卡住 —— 建议等下一个额度块（15:00 后）再跑重渲染。
- **禁删红线**：定时任务、relay.json、工具包文件一律不删；旧产物一律 `mv` 到 `tmp/_superseded/<批次>/`。
- **pytest 必须带** `--continue-on-collection-errors`。
- **测试基线**：源仓库 `tests/` **413 passed + 46 failed + 16 errors**（46/16 是既存债，与本次改动无关）。
- **关机定时器**：`shutdown /s /t 18000`（5 小时）此前已用 PowerShell 设置；
  Git Bash 里 `shutdown /s` 会被 MSYS 转成 `S:/`，必须走 PowerShell。

## 6. 已有的两条主线状态（勿重复劳动）

- **术语纠正第二批已收官**：万象点睛/点金/点进/点击/顶级→万相点睛、万象台→万相台、
  高价值牛打法/极致低价牛打法→…引流打法、空RY→控ROI、全店全店→全店全站；
  技能三处术语表 yaml 62 / json 16 / glossary 45 条；四部署点 27/27 一致；
  源仓库 commit `0bf823a` + `b54afcf` 已 push，D clone `4f89b28` 已 push。
- **图形表达力**：技能侧 16 族已就位；长文图 6→12 族、recap 3→10 族；**产物侧尚未用新族重渲染**（本轮主线）。
