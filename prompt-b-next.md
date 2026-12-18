# prompt · 阶段 B 接力(2026-10-14)

承接:`F:/soft/00selfmade/long-doc-processor/handoff-2026-10-14-a-done.md`

**基线 commit**:`6ed4d26`(已 push GitHub)

**会话预算**:≤ 2h(超则 /exit)

**必交付**:
1. B1 verify_html 扩 30 条规约(必做,~3h,5+1 verify 函数,30 tests)
2. B2 check_no_md_corruption 扩 30 污染词(推荐,~1.5h,5 tests)

**禁止事项**:
- 不重跑 ASR
- 不改 `references/asr_corrections.yaml`(只读)
- 不删 `references/` 下任何文件
- 不 commit prompt-* 接力文档
- 不动 `history/v3.8-optimized/`
- 不破坏 git 历史
- 临时文件 `/c/Temp/`

**完成判据**:
- 2 子任务全过
- tests ≥ 350 PASS(328 + B1 30 + B2 5 - 既有重叠)
- 所有 CLI --help 验证
- git push 完成
- 写 `handoff-2026-10-15-b-done.md`

**加速模式**:每完成 1 子任务立即 pytest + CLI --help 验证;2 session 内完成。
