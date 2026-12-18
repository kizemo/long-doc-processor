# prompt · 阶段 D 接力(2026-10-16)

承接:`F:/soft/00selfmade/long-doc-processor/handoff-2026-10-16-c-done.md`

**基线 commit**:`31a4a10`(已 push GitHub)

**会话预算**:≤ 2h(超则 /exit,3 session 内完成)

**必交付**:
1. D1 `run_pipeline.py` 一键入口(3h,核心)
2. D2 `preflight_check.py` 首问强制钩子(1h)
3. D3 `semantic_block_fix.py` D0 净化脚本(1.5h)
4. D4 `enforce_post_merge_4steps.py` v4.9.1 4 步固化(1h)
5. D5 Phase 1.7/1.8 orchestrator(1h)
6. D6 幂等性 + 断点续跑 pipeline_state.json(1.5h)
7. D7 时间预算埋点(0.5h)

**禁止事项**:
- 不重跑 ASR(只 mock pipeline)
- 不改 `references/asr_corrections.yaml`(只读)
- 不删 `references/` 下任何文件
- 不 commit prompt-* 接力文档
- 不动 `history/v3.8-optimized/`
- 不破坏 git 历史
- 临时文件 `/c/Temp/`

**完成判据**:
- 7 子任务全过
- tests ≥ 450 PASS(401 + D 新增)
- D1 run_pipeline.py 端到端 dry-run 通过
- 所有 CLI --help 验证
- git push 完成
- 写 `handoff-2026-10-17-d-done.md`

**加速模式**:每完成 1 子任务立即 pytest + CLI --help 验证;3 session 内完成。
