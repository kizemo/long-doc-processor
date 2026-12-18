承接 F:/soft/00selfmade/long-doc-processor/ 项目的 long-doc-processor v4.20 skill 优化任务,执行**优化方案 v1 的阶段 A(稳定性) + 阶段 B(规约闭环)**。

**完整背景与具体任务已写入 handoff**,请按以下顺序阅读以建立完整上下文:

1. `F:/soft/00selfmade/long-doc-processor/handoff-2026-10-13-optimization.md` — 本次任务的完整 handoff(项目状态、4 维度 review 发现、A+B 6+2 项任务详细设计、必改脚本路径、验证清单、风险与回滚、里程碑)
2. `F:/soft/00selfmade/long-doc-processor/optimization-plan-2026-10-13.md` — 5 阶段优化方案完整版(本任务只做 A+B,C/D/E 留给后续)
3. `F:/soft/00selfmade/long-doc-processor/handoff-2026-10-12-p2-progress.md` — 项目历史第二回合(7 脚本 + 2 references + verify 扩展)
4. `F:/soft/00selfmade/long-doc-processor/SKILL.md` — v4.20 主文档(已含"实现状态说明"节)
5. 必要时回溯:`handoff-2026-10-12-p1-progress.md` + `handoff-2026-10-12.md`

**目标摘要**:
- 消除最大生产风险(LLM 调用无 timeout / 30K 文档卡死)
- 让 30 条规约真正"可机检"(verify_html 从 7/30 → 30/30)
- 全部完成后单元测试 ≥ 320 PASSED,runtime 同步 OK
- 预计 5-7h

**操作纪律(CLAUDE.md 红线)**:
- 0 删除(全为新增 + Edit);任何删除走 `no-delete-gate.py` 二次确认
- 临时文件写 `/c/Temp/`(MSYS2 风格)
- 不动 `.claude-mem` / `.claude-flow` / `.codex` / `.copilot` / `.config`
- 每次改动后跑 `python -m pytest tests/` + 对应 CLI `--help` 验证

**完成判据**:
- 8 个子任务(A1-A6 + B1-B2)全部勾选
- 全套 pytest PASS,新加 30+ tests
- 同步到 `~/.claude/skills/long-doc-processor/scripts/`
- 追加 `history/v3.8-optimized/lessons.md` 沉淀经验
- 改 `optimization-plan-2026-10-13.md` 阶段 A + B 标 ✅

**完成后写新 handoff**:`handoff-2026-10-13-ab-done.md`,列出本会话实际改动、未完成项、下一步建议(C 阶段)。
