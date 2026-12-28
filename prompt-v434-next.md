# 接力指针 · 低价引流图元密度（族覆盖已收官）

承接：`handoff-2026-12-18-v434-rerender.md`（本项目根目录）

## 本轮候选（按序）

1. 定时任务 `24a5f43e` / `81c6c551` 的 provider 归一
   （`ScheduledTask.update` 不收 model/providerId，只能删建或改后端存储 ⇒ **先问用户**）。
2. flowmind 分支 `feat/stage3-r06-w1-w3` 是否建远端分支并 push（**先问用户**）。
3. 低价引流下一阶段 = **图元密度**（族覆盖已用满：长文 15/15、recap 13/13）。
   对照样本：微信输入法 AI 录音笔 recap（`C:\Temp\vt1..vt4_frame.html`、`vt_census.txt`，
   58 figure / 4 页）；现状 15 + 13 张。方向：单模块多图元、行内混排、recap 分页。

## 变更提醒

- 复跑门禁只跑 `python _driver.py 20`（`cd G:\study\阿伟低价引流\tmp`）；**不要带 13/17**。
- 技能 LLM 步骤只能用 `--model MiniMax-M3`（M3.1-Flash 是 thinking 模型，call_vision 会炸）。
- 旧产物只 `mv` 到 `tmp/_superseded/<批次>/`，一律不删。
- 测试基线：`tests/` 413 passed + 46 failed + 16 errors（46/16 是既存债）。

## 禁止事项

- 不要改 `agentask-relay/references/`、`examples/practilog/`、`reports/` 下的历史归档。
- 不要动 relay.json 的 `stages[]` / `sessions[]` 历史 model 记录、`fallback_day` / `fallback_night`。
- 不要给 `交互` 族写 builder（P3 留空，本轮明确排除）。
