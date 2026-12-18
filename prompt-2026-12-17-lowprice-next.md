# prompt · 低价引流.mp4 后续（2026-12-17）

承接 handoff：`F:\soft\00selfmade\long-doc-processor\handoff-2026-12-17-lowprice.md`
（**基线 / 避坑 / 环境事实 / 验收结果全在 handoff 里，本文件只做指针**）

## 本轮做什么
低价引流任务**已收官**（全门禁通过，交付物已出）。本轮做**收尾**而非重跑：

1. 选一项：
   - **A · 沉淀技能修复**：§8 的 2 个门禁盲区（标题双编号规则、`render_figures.esc()` 不转义换行）
     ⇒ 提为 v4.32 候选并按四部署点同步。
   - **B · 补人工通读**：`G:\study\阿伟低价引流\output\低价引流_final.html` 过一遍人工通读
     （v4.27「机器守恒 ≠ 人读得通」），有问题再定点改 `tmp\低价引流_restructured.md` 并重跑
     `python _driver.py 14 15 16 18 19 20`。
   - **C · 收工**：把仓库里未 commit 的 handoff / prompt 两件套提交（提交与否由用户决定）。
2. 若走 A/B，改完必须重跑对应门禁（`python _driver.py 20` 即可跑全 7 项）。

## 本轮变化（相对 handoff）
- 无新增决策。沿用 handoff §1 的 4 项（large-v3 GPU / output 子目录 / 仅视频不合并 PDF / 长文+recap 双产物）。

## 禁止事项
- 不要用 `MiniMax-M3.1-Flash`；统一 `MiniMax-M3`。
- 不要漏 `HF_HOME=C:/Users/Duanyi/.cache/huggingface`。
- 不要跑 crv 整轨路径（预算护栏 exit 4）。
- 不要 `rm` 任何文件（旧产物 `mv` 到 `tmp/_superseded/`）。
- 长文渲染命令不得带 `--recap`；recap 与长文门禁互不干涉。
- 交付目录 `output\` 只放交付物，中间件一律进 `tmp\`。
