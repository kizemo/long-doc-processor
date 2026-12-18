# prompt · 阶段 E 接力(2026-10-17)

承接:`F:/soft/00selfmade/long-doc-processor/handoff-2026-10-17-d-done.md`

**基线 commit**:`48b3297`(已 push GitHub)

**会话预算**:≤ 2h(超则 /exit,2 session 内完成)

**必交付**:
1. E1 utils 扩充(8 个工具函数)(1h)
2. E2 argparse boilerplate 统一(0.5h)
3. E3 heading 正则统一(0.5h)
4. E4 跨平台 CI(GitHub Actions)(1h)
5. E5 simplify 技能 review(0.5h)

**禁止事项**:
- 不重跑 ASR
- 不改 `references/asr_corrections.yaml`(只读)
- 不删 `references/` 下任何文件
- 不 commit prompt-* 接力文档
- 不动 `history/v3.8-optimized/`
- 不破坏 git 历史
- 临时文件 `/c/Temp/`

**完成判据**:
- 5 子任务全过
- tests ≥ 500 PASS(476 + E 新增)
- 所有 CLI --help 验证
- git push 完成
- 写 `handoff-2026-10-18-e-done.md`(v4.21 全部完成总览)

**加速模式**:每完成 1 子任务立即 pytest + CLI --help 验证;2 session 内完成。
