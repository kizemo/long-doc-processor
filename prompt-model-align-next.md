# 接力指针 · 模型对齐 + 低价引流重渲染

承接：`handoff-2026-12-18-model-align.md`（本项目根目录）

## 本轮候选（按序）

1. 跑 `PYTHONIOENCODING=utf-8 python C:\Temp\align_chain_models.py`
   → 把 5 个项目的 `docs/relay.json` 的 `model_policy.preferred`
   与 agentask-relay 工具包默认值，从 `minimax/MiniMax-M3` 改为
   `minimax/MiniMax-M3.1-Flash`（= 当前主会话模型）。
   逐仓 commit，不要一把梭。
2. 定时任务 `24a5f43e` / `81c6c551` 的 provider 归一
   （`ScheduledTask.update` 不收 model/providerId，只能删建或改后端存储 ⇒ **先问用户**）。
3. 低价引流主线：用 v4.33 的 16 族新图元重渲染 `G:\study\阿伟低价引流` 产物，
   四道门禁（visual_diversity / check_recap / verify_all / html_anchors）必须全绿。

## 变更提醒

- 本额度块（至 15:00）MiniMax M-Plan 已用满 ⇒ 重渲染建议等下一块再跑。
- 测试基线：`tests/` 413 passed + 46 failed + 16 errors（46/16 是既存债）。
- 禁删：定时任务 / relay.json / 工具包一律不删；旧产物只 `mv` 到 `tmp/_superseded/`。

## 禁止事项

- 不要改 `agentask-relay/references/` 下的历史归档文档（portability-audit、live-chain-b13-*）。
- 不要动 relay.json 的 `stages[]` / `sessions[]` 里的历史 model 记录（属史实）。
- 不要动 relay.json 的 `model_policy.fallback_day` / `fallback_night`（降级预案，另议）。
