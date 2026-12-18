# prompt · 阶段 C 接力(2026-10-15)

承接:`F:/soft/00selfmade/long-doc-processor/handoff-2026-10-15-b-done.md`

**基线 commit**:`a95fce2`(已 push GitHub)

**会话预算**:≤ 2h(超则 /exit)

**必交付**:
1. C1 `_purify_smooth` prompt 收紧(只删不改/只重排不重写)(2h)
2. C2 切分统一 `chunking.py`(5 个 LLM 脚本全 import)(2h)
3. C3 fail-loud `--strict` 验证脚本(1h)
4. C4 safe_llm_call verbose status(1h)

**禁止事项**:
- 不重跑 ASR
- 不改 `references/asr_corrections.yaml`(只读)
- 不删 `references/` 下任何文件
- 不 commit prompt-* 接力文档
- 不动 `history/v3.8-optimized/`
- 不破坏 git 历史
- 临时文件 `/c/Temp/`

**完成判据**:
- 4 子任务全过
- tests ≥ 400 PASS(372 + C 新增)
- 所有 CLI --help 验证
- git push 完成
- 写 `handoff-2026-10-16-c-done.md`

**加速模式**:每完成 1 子任务立即 pytest + CLI --help 验证;2 session 内完成。
