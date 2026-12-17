# 下一轮 · 2026-12-17

承接：`handoff-2026-12-17.md`（基线、必交付、候选清单、避坑全在里面，本文件只做指针）。

## 选哪个候选

**默认走 P3 交互组件**（唯一未完成方向）。但它**未授权**，先向用户确认后再动手：

- 需决策：recap 门禁 R5 禁止 `<script>` ⇒ 走**纯 CSS 交互**还是**破例放宽 R5**。
- 用户确认前**不要**改 `scripts/check_recap.py` 的 R5 规则。

## 本轮基线

- 源仓库 `F:\soft\00selfmade\long-doc-processor`（main，最新 `1266f61` + 本轮 handoff/prompt 提交）
- 三个 cc-haha clone（D/E/C）内容已一致、**只推 D**；mcode 纯拷贝
- 同步脚本 `C:\Temp\sync_v430.py`（TARGETS 含 D/E/C/mcode）

## 变化点（本轮新增）

- C: 部署点已确认存在且已进同步脚本 —— 别再漏。
- 渲染类改动必须带 timeout，且先跑 `tests/test_render_guard.py`。

## 禁止事项

- 不 rebase / reset / push E:、C: 两个 clone（有 174 个在途改动）。
- 不删任何文件；不动别的 skill 的改动。
- 不用管道取退出码（用 `${PIPESTATUS[0]}`）。
