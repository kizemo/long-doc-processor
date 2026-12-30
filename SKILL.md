---
name: long-doc-processor
description: Use when 整多份长文档或音视频为图文页面；非单段视频/小改稿。
version: 5.21.0
triggers:
  - 整合文档
  - 长文档净化
  - 音视频转写
  - 讲义HTML
mutating: true
brain_first: exempt
when_to_use: 长文档转图文 HTML+recap 全流程。
---

# long-doc-processor v5.21.0

把多份素材（音视频、`.doc/.docx`、XMind、Markdown）加工成一份**净化、结构化、图文 HTML + 简短 recap** 的交付物。

**Use for**：多份素材合并 + 结构化输出；单份长文档净化与降错；音频/视频转写加关键帧配图；长文档质量门禁验收。
**Do NOT use for**：单段视频观看/总结（用 `claude-real-video`）；一次性摘要；< 5 页的小改稿（用 `docx`）。

## 读取条件（按需读，不要一次性读完 `references/`）

| 场景 | 必读 |
|---|---|
| 音视频端到端（mp3/mp4 → HTML） | `references/av-end-to-end-checklist.md` + `references/memory-safety.md`（内存硬上限） |
| `.doc/.docx/.xmind` 输入 | `references/phase-0-input.md`；含图片加 `references/image-pipeline.md` |
| 单份文档净化 | `references/phase-1-purification.md` → `references/content-rules.md` → `references/purification-prompt.md` |
| 语义整理 / 阶段 1.7 | `references/phase-1.7-semantic-pass.md` |
| 关键帧抽取与配图（Phase 1.8） | `references/phase-1.8-decision.md` + `references/phase-1.8-frame-crop.md` + `references/image-style.md` |
| 多份 Markdown 合并 | `references/phase-2-merge.md` |
| 结构重排（两级骨架） | `references/phase-2.5-restructure.md` |
| LLM 精炼（Phase 2.7） | `references/refine-stage.md` |
| 渲染 HTML / 图元 | `references/phase-3-render-html.md` + `references/figure-grammar.md` + `references/figure-contract.md` |
| recap 生成 | `references/recap-spec.md` |
| 外部对照抓取（飞书等） | `references/external-ref-capture.md` |
| 验收失败 / 异常 | `references/qa-gates.md` + `references/gotchas.md` |
| 规约定义（单一真相源） | `references/规约清单.md` |
| 运行时兼容 / 排版兜底 | `references/runtime-compatibility.md` / `references/path-g-typography-fallback.md` |
| 完整细节（可选） | `references/core-runbook-full.md`（完整运行手册）、`references/change-log.md`（变更史）、`references/impl-status-and-versioned-gotchas.md`（实现状态与版本化 gotchas） |

## 三段式总流程

```
Phase 0 输入准备
  ├── 文本(.docx/.xmind/.md) → Step 0 选 ASR 模型（仅音视频）+ Step 0.5 定 OUT（三选一）
  └── 音视频 → claude-real-video（主路径，whisper 兜底）→ L1 Top-K 术语注入
              → L2 validate_terms.py → 视频抽帧
Phase 1 单文档净化（hierarchical）→ 骨架 → 分词节净化 → 末段修复 → L3 post_pass_terms.py
Phase 2 合并 → Phase 2.5 结构重排 → Phase 1.8 关键帧（如适用）
Phase 2.7 精炼：先 S1 asr_context_audit → S2 group_headings → refine_stage --mode chunk → --mode long
          → lexicon_lock → lexical_fidelity_audit → unit_fidelity_audit
Phase 3 渲染 HTML：figspec_long + figspec_overview（合并，概览附 figures 末尾）
          → render_figures → add_fig_index → markdown_to_html
          → 如需 recap：recap 生成
          → 验收：verify_all.py → regression_test.py → 产物回写源目录
```

**硬顺序**：`asr_context_audit` → `group_headings` → `refine_stage`；`lexicon_lock` → `lexical_fidelity_audit` → `unit_fidelity_audit` → 门禁；`render_figures --number-figures` → `add_fig_index` → `markdown_to_html`。

## 必做清单（合并后、渲染 HTML 前；缺一视为未达标）

1. **讲师铺垫清理**：`scripts/strip_lecturer_preamble.py`；H2–H4 禁用 `讲师资历/讲师简介/自我介绍` 等词，命中整段删除。
2. **冗余次级标题合并**：H3/H4 下只挂 1 个次级标题且自身无引言 ⇒ 合并。
3. **总结与行动建议章节**：末尾新增 `## N 总结与行动建议`（N.1 要点回顾 bullet / N.2 行动清单表 / N.3 决策逻辑链）；合成必须用 `scripts/summary_guard.py --compose`。
4. **培训广告章节删除**：命中陪跑/服务体系/年费/扫码加入 等 ⇒ 整章删除。
5. **全量校验**：`scripts/verify_all.py <md> --raw-md <raw> --html <html>` 全 PASS。
6. **全文版头部总览图元（必跑）**：`scripts/figspec_overview.py` → overview `figures[0]` 附到长图 spec 末尾 → `render_figures.py --spec <merged> --replace --number-figures` → `add_fig_index.py` → `markdown_to_html.py`。概览 `placement:"head"`、不占图号；门禁 V21 判逐项有据、V22 判暗色层；spec 落 `tmp/`。

## 核心不变量（硬约束）

- **信息守恒 / 禁止编造**：净化只改表达层，数值 / 术语 / 案例 / 段落信息不丢；不新增原文没有的章节、案例、数据。
- **零课堂框架词（NO-COURSE-LEXICON）**：成品（含标题）不得出现 `课程/讲师/讲课/课堂/授课/同学们/学员/分享者`；讲师/学员角色人称清零（`references/forbidden-lexicon.yaml` 是唯一词表）。
- **零讲师铺垫 / 资历（H3-LECTURER-BIO）**；标题骨架两级（H3/H4 局部密度）；禁 H5。
- **交付布局**：`AV_DIR`（素材目录）/ `OUT`（Step 0.5 三选一：AV_DIR、AV_DIR/<首音视频名>、AV_DIR/output）/ `TMP = AV_DIR/tmp`。`OUT` 只放 `<stem>_cleaned.md`、`<stem>_final.html`、`img/`；其余中间物全进 `TMP`。
- **术语错词三层防线**：L1 ASR 术语注入 → L2 `validate_terms.py` → L3 `post_pass_terms.py`；LLM 净化会放错词，不可靠它纠错。
- **ASR 语境级纠正**：`asr_context_audit.py` 候选挖掘 + LLM 判定 + 证据门槛（high + ≥2 源硬证据才自动改）；其余写 `tmp/asr_todo_listen.md`。
- **长正文分组小标题**：叶子节散文段 > 6 或 > 900 字 ⇒ `group_headings.py`，必须在 `refine_stage` 之前。
- **词法 / 单位保真**：`lexicon_lock.py` → `lexical_fidelity_audit.py` → `unit_fidelity_audit.py`；禁止新增原文没有的品类、品牌、名词；不得把裸「X 万」擅自补成「万元/万人」。
- **改句三问（任何 old→new 必过）**：① 该句是否被 recap 引用？② 是否被 figure spec 标签引用（V8）？③ 新句子是否带入禁词/过程话术？用 `scripts/apply_patch_and_gate.py`（原子补丁 + dry-run 断言 + 备份 + quick_gate + 失败回滚）。
- **门禁**：G20a/G20b/G21/G22/G23/G24（`check_quality_gates.py` + `verify_all.py`）；图元 V1–V22（`check_visual_diversity.py`）；recap R1–R16（`check_recap.py`）；补丁后必须跑 `scripts/quick_gate.py`，recap 比正文旧即硬失败。
- **长文体例**：中文标点全角；markdown 表格无污染；列表编号连续；语义保真优先于通顺化。

## 验收与停止条件

```
执行 → 验收 → 通过继续；失败最多修正 2 次；连续 3 次同类失败 ⇒ 暂停并请求人工介入
```

结束前必跑：`scripts/quick_gate.py --md <md> --spec <spec> --html <html> --raw-md <raw>`（含 recap_sync）、`scripts/verify_all.py`、`scripts/regression_test.py`；任一失败 = 未达标。交付报告列出 `AV_DIR` / `OUT` / `TMP` 绝对路径、`img/` 清单与门禁输出。

## Gotchas（高频；完整清单见 `references/gotchas.md` 与 `references/core-runbook-full.md`）

- **不要手写只做 replace 的补丁脚本**：dry-run 命中数不符整批拒写；用 `apply_patch.py` / `apply_patch_and_gate.py`。
- **不要改完正文只跑 verify_all 就交付**：必须跑 `quick_gate.py`；改过正文必须重生成 recap（R16）。
- **不要用 `python <script> --help` 探 CLI**：部分脚本 main() 守卫失效会写垃圾；用 Read 读源码 argparse 段。
- **不要在 `_transcript_raw.md` 上跑净化**；不要跨语言合并文档；不要复用 `crv-out-*`。
- **不要绕过 `memory_guard` 跑音视频子进程**：先预算检查再跑，`text=True` 必须带 `encoding="utf-8"`。
- **不要相信「exit 0 = 质量达标」**：判定看 verify_all + regression_test 全 PASS。
- **不要在 H1 下保留文档元描述**；不要用反引号写图片路径（用 `![alt](img/x.jpg)`）；不要用「有学员问/Q：」开头（改 `FAQ：`）。
- **标题降级用占位符两步法**；`Set-Content -Encoding UTF8` 带 BOM（改用字节级写入）；emoji 输出先设 `PYTHONIOENCODING=utf-8`。
- **不要默认选 ASR 模型 / 跳过 Step 0、Step 0.5**；不要混淆 `INPUT_STEM` 与 `OUTPUT_STEM`。
- **不要把单个音视频总结当长文档处理**（路由到 `claude-real-video`）；不要处理 < 5 页短文档。

## 变更

- v5.21.0 少壮飞书对照纠错入表：`references/asr_corrections.yaml` 新增 20 条（降价换搜索 / 推广换搜索 / 万相贯通 / 设定必报SKU / 商品速爆 / 新访资产 / 生意参谋 / 自拍杆 / 轮播图 / 报款复盘 / 一品多链 / Seedream / Gemini 等）；版本 5.20.0→5.21.0，5 个部署点与项目备份快照同步。
- v5.20.0 降错 P3（收尾遗留）：`validate_skill.py --compare` 只比技能载荷并归一换行（修历史假 FAIL）；编译检查把 SyntaxWarning 判失败；`extract_terms.py` 非法转义清掉。
- v5.19.0 skill-forge 优化：frontmatter 改为路由触发器（Use when + triggers），正文瘦身至加载预算内，完整手册/变更史/实现状态移入 `references/`。
- v5.16–v5.18：降错优化 P0/P1/P2 三批（四连快速门禁 / 补丁原子化 / 禁词单一数据源 / 稀缺词·同义词·格式审计 / recap 同步硬门禁 / 外部对照抓取手册）。
