---
name: long-doc-processor
description: Load when the user wants to consolidate, transcribe, or batch-process long documents — including .doc/.docx, XMind mind maps, Markdown, or video keyframe screenshots — into a single cleaned-up HTML deliverable with regenerated auxiliary images. Triggers when the user mentions 整合文档, 合并文档, 整理长文档, 课程讲义, 录音转录, 多份 markdown 合并, .doc 转录, XMind 大纲, 批量文档处理, 生成讲义 HTML, OCR 配图, 图文并茂, 视频配图, 关键帧. Do not load for small one-off edits, plain summarization, audio/video transcription-only tasks, or anything handled by `law`, `docx`, `pdf`, `officecli`.
metadata:
  short-description: 多文档合并净化并产出 HTML（图片 OCR + 视频关键帧再生）
  version: 4.1.0
license: see-license-file
allowed-tools: Read Bash Edit Write Glob Grep python
---

# long-doc-processor v4.0

按需读取引用文件；不要一次性读取整个 `references/`。

## 任务识别与路由

| 输入/请求 | 首先读取 | 条件读取 |
|---|---|---|
| `.doc/.docx/XMind` 原始输入 | `references/phase-0-input.md` | 含图片时 `references/image-pipeline.md` |
| 视频关键帧（`frames/` 子目录或 `law` 流水线产物）| `references/image-pipeline.md`（视频关键帧节）| 配合转录文本时 `references/phase-1-purification.md` |
| 单份长文档净化 | `references/phase-1-purification.md` | Step 2 先读 `references/content-rules.md`（直播/培训转录）再读 `references/purification-prompt.md`；含图片再读 `image-pipeline.md` |
| 多份已净化 Markdown 合并 | `references/phase-2-merge.md` | `references/qa-gates.md`、相关 `references/gotchas.md` |
| 最终输出 HTML 渲染 | `references/phase-3-render-html.md` | `references/image-pipeline.md`、`scripts/verify_html.py` |
| 多份独立文档逐份处理 | `references/batch-processing.md` | 当前文档对应 Phase reference |
| 验收失败或异常 | `references/qa-gates.md` | 按错误类型读 `references/gotchas.md` |
| 维护 skill 或复盘 | `references/maintenance.md` | 必要时读 `lessons.md` |

## 三段式总流程

```
Phase 0 输入准备 → Phase 1 单文档净化 → Phase 2 多文档合并 → Phase 3 渲染 HTML
```

每个阶段入口都在对应的 reference；阶段之间不要跳过 `qa-gates.md`。

## 核心不变量

- **信息量守恒**：净化可重写语句，但禁止减少独立信息单元；
- **禁止编造**：不添加原文没有的章节、案例、数据；
- **产物回写源目录**：`.final.html` 与 `img/` 子目录放在源文件所在目录，不写入 skill 安装目录；
- **不输出 .docx**：最终交付物为可独立打开的 HTML；
- **净化统计仅在会话总结**：4 类噪声清理估算、保留率、保留率说明等**不写入 HTML**；
- **图片若存在则处理**：抽取 → OCR → 冲突时以 OCR 为准 → 必要时生成新配图；视频关键帧按 `image-pipeline.md` 视频节再生。

## 通用质量门与停止条件

```
执行 → 验收 → 通过则继续
             ↓
          失败则最多修正 2 次
             ↓
      连续 3 次同类失败 → 暂停并请求人工介入
```

保留率仅作诊断指标；若低于 55% 必须解释原因并复核 5 类实质资产完整性。HTML 渲染失败立即停止并报告依赖缺失；图片生成模型不可用时跳过该张配图但不阻塞整体交付，并在最终报告中列出缺失图位。

## 高优先级 gotchas（短版）

- 输出文件名禁止 `merged_document_final.docx` 等通用名，使用文章标题或 `<源名>_final.html`；
- 标题降级必须用占位符回填两步法，禁止连续 `re.sub` 同前缀；
- `Set-Content -Encoding UTF8` 等价于带 BOM；写文件请用字节级或显式 `UTF8Encoding($false)`；
- 终端输出含 emoji 时先设 `PYTHONIOENCODING=utf-8`；
- 跨平台含中文路径，shell 调用 Python 推荐先 `cd` 源目录再执行。

更细的失败模式见 `references/gotchas.md`。

## 输出位置

产物回写源文件目录：

```
源目录/
├── 原始课程.docx
├── 原始课程_raw.md
├── 原始课程_cleaned.md
├── 原始课程_final.html
└── img/
```

完成时必须向用户报告实际输出路径与 `img/` 中已生成的图片清单。

## 运行时差异

Claude Code / Codex / 弱 runtime 之间的工具与路径差异见 `references/runtime-compatibility.md`；普通任务无需加载。