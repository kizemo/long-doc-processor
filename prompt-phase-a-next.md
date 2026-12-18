承接 `F:/soft/00selfmade/long-doc-processor/handoff-2026-10-13-phase-a.md`,接力执行**阶段 A 全部 6 子任务**(A1 safe_llm_call 必做 / A2 utils.log 必做 / A3 strip_* chunking 推荐 / A4 MAX_CHARS+fail-loud 推荐 / A5 fallback timeout 推荐 / A6 静默 except 必做)。

**必读顺序**(不要重读 handoff,本 prompt 已告诉你路径):
1. `handoff-2026-10-13-phase-a.md` §3-6(优先级矩阵 + 子任务设计 + 必改文件清单)
2. `optimization-plan-v2-2026-10-13.md` §0-2(同源材料,验证设计一致)
3. `history/v3.8-optimized/resource-study-report-2026-10-13.md` §2-3(M-01~M-13 跨项目踩坑模式,本任务规避)
4. 改之前必读目标脚本现有接口(`scripts/_llm_vision.py` / `scripts/utils.py` / `scripts/purify_v4_4_hierarchical.py` 等)

**当前基线**:
- commit `e1218f08a90b2f19f289c9f3ed3ab6d38253493d` 已 push 到 https://github.com/kizemo/long-doc-processor
- 282 tests PASSED,目标 ≥ 330
- ANTHROPIC_API_KEY 未设,LLM 测试全用 mock
- 0 删除红线:任何 `rm` / `Remove-Item` 走二次确认
- 临时文件写 `/c/Temp/`,不动 `.claude-mem` / `.claude-flow` / `.codex` / `.copilot` / `.config`

**执行策略**:每完成 1 子任务立即 `python -m pytest tests/ -v` + `python scripts/<modified>.py --help` 验证;2 个 session 内完成(S1 必做 / S2 推荐);会话 ≤ 2h,主动 /exit 或新开会话。

**完成判据**:6 子任务全过,tests ≥ 330 PASS,`grep -rn 'except.*pass\|except.*continue' scripts/` 期望 0 处,git push 完成,然后写 `handoff-2026-10-14-a-done.md` 接力阶段 B。

**绝对不做**:不重跑 ASR / 不改 `references/asr_corrections.yaml` / 不删 references/ 任何文件 / 不动 history/v3.8-optimized/ 旧版备份 / 不 commit `prompt-next-session.md`。
