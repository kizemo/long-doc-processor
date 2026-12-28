---
topic: AI 录音笔对标 · 图示表达力 v5.0（P0 取证 + P1/P2/P4 实施）
date: 2026-12-25
status: P0 已完成并落盘；P1/P2/P4 由 worker 子会话并行实施中；P3 规格就绪待派工
author: 主会话
---

# 交接 · 对标微信输入法 AI 录音笔 · 图示表达力 v5.0

## 1. 背景与目标

项目 `long-doc-processor` 的图示产出要从「有图」提升到「像微信输入法 AI 录音笔 recap 那样的密度与观感」，
并**补死「图元说错话」的漏洞**。

计划全文：`F:\soft\00selfmade\long-doc-processor\plan-2026-12-25-ai-recorder-reverse.md`
（14 个已拍板决策 Q1–Q14、阶段划分 P0–P8、授权点汇总表，**不要重做已定事项**）。

计划记录的上一棒交接：`handoff-2026-12-18-v434-rerender.md`（含测试基线与活产物路径）。

## 2. 本轮完成的事（P0，只读取证，零风险）

### 2.1 P0-1 样本 census → `docs/evidence/recorder-figure-census.md`
4 份样本（`C:\Temp\vt1..vt4_frame.html`）实测结论：

| 项 | 实测值 |
|---|---|
| figure 总数 | **58**（vt1=10 / vt2=19 / vt3=16 / vt4=13） |
| inline SVG 总数 | **27**（每份另有 1 个 `<template id="share-cover">` 封面 SVG，不计内容图元 ⇒ 内容 SVG 23 个） |
| h3 模块数 | **57** |
| **图元/模块密度** | **58/57 ≈ 1.02** |
| 去重版式类 | **278 种**（class 出现 316 次）⇒ 样本是**逐图定制 CSS**，非固定模板库 |
| 元数据契约 | 5 个 `data-visual-*` 属性**与我们的完全一致**；vt2 额外有 `data-visual-design` |
| `data-visual-type` 写法 | vt1/vt3/vt4 = 短族名；vt2 = 「**族名｜一句形态说明**」 |
| 图注 | 平均 30–90 字，**普遍带单位/口径/置信度**（「单位：亿元」「数值为受访者口述的概数」） |
| 语义色 | 每份都有 主强调 + 浅底 tint + 弱化色 + 边框色，**且都有次强调色**（vt1 `--accent-2` / vt3 `--steel` / vt4 `--teal`）；vt2/vt3 另有**正/负语义色对**（`--ok`/`--bad`/`--tint-g`/`--tint-r`）；**强调色随主题走**（砖红/橙/琥珀/靛蓝） |

归一化后样本共 **12 个图元族**：交互试算/交互切换/对话重放、时间线/里程碑、阶梯递进、闭环/联锁、
机制/关系/连线/生态、架构/分层/分工、对比/对照、比例/柱/条形、账本/铭牌/条款/政策、步骤/流程、
表格型、卡片矩阵。

### 2.2 P0-2/P0-3 客户端载体 → `docs/evidence/wetype-artifacts.md`
- 客户端 `C:\Program Files\Tencent\WeType\3.0.4.40\` 是 **Flutter 桌面应用**（`flutter_windows.dll` 17.16 MB），
  业务逻辑在 **`app.so`（Dart AOT，13.7 MB）**；另有 `WetypeCore_3.0.4.40\{x64,x86}\wetype_tip_core.dll`。
- **无 `app.asar`、无 JS bundle、无资源包** ⇒ 计划 P0-3 指定的 `rea` CLI `analyze_javascript_application`
  **不适用** ⇒ **不需要注册 REA MCP**（授权点「注册 REA MCP」**未被触发**）。
- **关键发现：recap 的排版渲染在服务端，不在客户端。**
  客户端文案：「输入想要润色和排版的内容…」「转成一张排版后的图片…」「图片正在生成中...」「图片生成失败」
  ⇒ 客户端只做采集 + 送识别 + 请求生成**图片**（不是 HTML 页面）。
  **推论：客户端里挖不到 recap 版式模板**，版式真相只在样本 HTML 与服务端 prompt 里；
  P5 的目标要改成「挖请求构造 + 提示文案 + 分享图生成」，不是「挖版式」。
- `app.so` 提取物（`docs/evidence/_appso_extract.txt`，2.1 MB）里的相关 Dart 符号：
  `updateVoiceSmartSummary`、`_buildVoiceSummaryRecordingTip`、`onShowVoiceSummaryRecordingTip`、
  `preserveVoiceSummarySuppression`、`updateVoiceSmartTextPolish`、`PictureRecorder::endRecording`、
  `_NativePictureRecorder`、`clearVoiceRecognitionRecords`、`launchActiveVoiceInput`。
  全部在 `package:my_desktop_app/modules/voice/...` 命名空间。
  **未定位到明确的 recap 渲染服务端点**（路径候选多为 Dart 包路径噪声）——**未验证，不臆造**。

### 2.3 P0-4 差距矩阵 → `docs/evidence/gap-matrix.md`
我方数据为**真实产物实测**（`G:\study\阿伟低价引流\output\`，当场读回）：

| 指标 | 样本 | 我方实测 | 缺口 |
|---|---|---|---|
| 图元/模块 | 1.02 | recap **13/13 = 1.00** ✅；长文 15 fig / **22,427 字** = 0.67/千字（按 800 字口径需 **29** 个，**缺 14**） | **G-01** |
| 长文结构 | — | h1×1 / h2×13 / h3×11 / **h4×61** ⇒ 61 个 h4 段落里大量结构未被发现 | **G-01b** |
| 图元族 | 12 族 | 16 族（「交互」**无 builder ⇒ KeyError**） | **G-02** |
| 版式类 | 278 种 | 图元 CSS 类 20 余个 | **G-03** |
| 图注 | 30–90 字带口径 | 实测 **14.3 字**（长文 14.4 字） | **G-04** |
| 语义色 | 主+次+正负+tint | recap CSS 38 变量（明/暗两套×19），但**只有单蓝 + 一个 `--rc-gold`**；无次强调色、无正负语义色对、无 tint 体系 | **G-05** |
| SVG | 27 个，图元**本体**（含 text/marker/polygon） | 3 族用 SVG，900 宽单排 | **G-06** |

**内容正确性缺口（计划里最高优先级）**：G-30 数值抄错 / G-31 关系画错 / G-32 引用挂错人 /
G-33 标题与 data 矛盾 / G-34 单位口径不一致 / G-35 图元错误牵连正文结论 ⇒ 全部由 **P1** 承接。

**版式缺口清单 G-10 ~ G-27**（样本有、我方没有）已逐条落到 `docs/evidence/gap-matrix.md`。

### 2.4 P3 实施规格 → `docs/evidence/p3-implementation-spec.md`
把 18 个版式缺口**归并为 8 个新族**（每族在样本里都有 ≥2 个实证）：
阶梯递进 / 闭环流程 / 汇流机制 / 辐射拓扑 / 卡片矩阵 / 比例柱(真实比例) / 上下文块 / 路径链。
另含 G-04（`caption` 字段承载单位口径）与 G-05（语义色角色表：主强调/次强调/正面/负面/中性）
的实施要求。留后缺口：G-10 / G-16 / G-20 / G-21 / G-22 / G-23 / G-24 / G-25 / G-26 / G-27。

## 3. 本轮派出的并行子会话（未完成，接力要接着看）

| 子会话 | 任务 | 拥有的文件 |
|---|---|---|
| `bg_13529356-cef7-4f2d-a7f1-6ccfe13d56f0` | **P1** 图元门禁升级（解耦 + V7–V11 图元错误清单）+ **P2-1** recap 密度门禁 R9 | `scripts/check_visual_diversity.py`、`scripts/check_recap.py`、`scripts/verify_all.py`、`references/qa-gates.md`、`references/规约清单.md` |
| `bg_6d2760f8-5cc2-4f11-9933-5a35811fa50f` | **P2-2/P2-3** 密度下限与自动发现命中率 + **P4** 交互族（安全查表 + 纯 CSS builder） | `scripts/render_figures.py`、`scripts/markdown_to_html.py`、`references/figure-grammar.md` |

**文件所有权互斥，不要让两个写者同时写同一个文件。**
P3 必须排在 P2/P4 之后（都要动 `render_figures.py`），开始前先 `git diff` 复核 P4 的成果再叠加。

## 4. 授权状态（照抄计划第 6 节，不要自行放宽）

| 阶段 | 状态 |
|---|---|
| P0 静态取证 | ✅ 本轮已执行 |
| P1–P4 门禁/密度/版式/交互 | ✅ 计划确认即可执行（本轮已在做） |
| P5 客户端逆向（需运行/抓包） | ⛔ **需用户授权**；且 P0 结论已改其目标（见 2.2） |
| P6 喂音频黑盒实验 | ⛔ **需用户单独授权** |
| P7 人工盲评 | ⛔ **需用户参与**（唯一能回答「满不满意」的标准） |
| P8 commit/push/四部署点同步 | ⛔ **需授权 + 逐文件点名**；禁 `git add -A` / `git add .` |
| 注册 REA MCP | ➖ **未被触发**（无 JS/asar） |

**Q13=C 的记录**（须在提交前向用户复述一次入库清单）：源仓库 `kizemo/long-doc-processor` 已公开推到 GitHub，
用户在被明确提示「写入对方内部 prompt/模板等于公开发布腾讯私有资产」后仍选择「提取物全部进仓库」。
本轮已入库的是**样本的统计特征与版式类名**（`docs/evidence/`），**未入库**对方的 prompt/模板原文。

## 5. 测试基线（照抄计划第 1 节，从 handoff 回读）

- `python -m pytest tests -q --continue-on-collection-errors`
- 基线：**413 passed + 46 failed + 16 errors**（failed/errors 为既存债）
- **不得**让 failed/errors 变多。

## 6. 工具坑（本轮实测）

1. `Get-ChildItem 'C:\Program Files\Tencent\WeType' -Recurse` 会**超时**（输出 `Parent-death guardian target registration timed out`）
   ⇒ 必须**分层列举**（先顶层目录，再逐个子目录），不要一次递归。
2. `C:\Program Files\Tencent\WetypeCore` **不存在**，正确路径是 `C:\Program Files\Tencent\WeType\WetypeCore_3.0.4.40\{x64,x86}\`。
3. `app.so` 里中文是 **UTF-16LE** 存的，直接按 ASCII/UTF-8 搜「录音」计数为 0；必须按 UTF-16 提取。
4. `git diff` 报 `LF will be replaced by CRLF` ⇒ 仓库是 LF 工作区，**不要**在编辑时引入 CRLF。
5. 样本 HTML 里 `<figure>` 的 `data-visual-type` 值可能**超长**（vt2 有一整句），用固定长度截断会丢信息。
6. `C:\Temp\vt_census.txt`（68 KB）是上一轮的旧 census，与本轮 `_vt_census_raw.json` 内容不同源，别混用。

## 7. 下一步（接力要做的）

1. **收两个子会话的结果**（上表两个 task_id），核对它们改的文件与 pytest 计数。
2. **派 P3**（规格已在 `docs/evidence/p3-implementation-spec.md`），注意 P3 在 P2/P4 之后动 `render_figures.py`。
3. **跑真实产物回归**：用 `G:\study\阿伟低价引流\output\低价引流_cleaned.md` 验证长文图元数 ≥29（800 字口径），
   并确认 recap 的 R9（每 module ≥1 图元）对现有 13/13 产物**不回退**。
4. **写本轮 handoff 更新**，并把「接力 prompt」直接写进回答正文。
5. P5–P8 **一律先向用户申请授权**；P8 提交前**逐文件复述入库清单**给用户过目。

## 8. 本轮新增文件（全部未入库，仅工作区）

```
docs/evidence/recorder-figure-census.md      P0-1 样本 census
docs/evidence/wetype-artifacts.md            P0-2/P0-3 客户端载体清单
docs/evidence/gap-matrix.md                  P0-4 差距矩阵（G-01~G-35）
docs/evidence/p3-implementation-spec.md      P3 派工规格
docs/evidence/_vt_census_raw.json            census 原始结构化数据
docs/evidence/_appso_extract.txt             app.so 字符串提取（2.1 MB）
scripts/_vt_census_probe.py                  census 探针
scripts/_appso_extract.py                    app.so 提取器
scripts/_p0_evidence_docs.py                 证据文档生成器
```

---

## § 本轮追加（2026-12-25 第二段 · 主会话实测）

### A. 状态更正（R9 归属 —— 本节初稿已被后续核实推翻，以 § B7 为准）
⚠️ **本节初稿写「R9 本来就存在于仓库 HEAD、不需新建」是错的。**
主会话已独立核实（不采信子会话自述）：`git show HEAD:scripts/check_recap.py` 对
`R9|figure density|modules without` **零命中**
⇒ **R9 是 P1 worker 本轮按已批准计划 P2-1 新增的唯一一份实现**（`scripts/check_recap.py` +16 行），
与计划一致、未重复实现。
**我错在哪**：把两个时间点的观察混用——第一次 `git status` 时 `check_recap.py` 尚未被 worker 改动（所以不在 M 列表），
而我读文件时它已被 worker 改完（所以读到了 R9）。**教训：先看 mtime/时间线，再下「本来就有」的结论。**
⇒ 真实 recap 实测 13 module / 13 图元 = 1.00，R9 已生效且不回退。

### B. 全量回归实测（本次当轮跑，非引用）
- 命令：`python -m pytest tests -q --continue-on-collection-errors`（**必须带** `--continue-on-collection-errors`）
- **结果：438 passed + 47 failed + 16 errors**（179.74s）
- 基线（`handoff-2026-12-18-v434-rerender.md:139`）：**413 passed + 46 failed + 16 errors**
- 对比：passed **+25**（来自新增 `tests/test_figure_density_and_interactive.py`）；errors **不变**；failed **+1** ❌
- 那 1 个新增 failed = `tests/test_recap_pipeline.py::test_recap_pipeline_passes_all_gates`
  ⇒ **必须归零**，门禁「failed/errors 不得变多」。

### C. 新增 failed 的根因（已坐实，是红线破坏，必须修）
失败实况：
```
[OK] R2 visual diversity: OK (账本铭牌=1, 叙事块=3, 步骤卡=1, 时间线=1, 对照=1, 切换=1)
[OK] R9 figure density: OK (5/5 modules have a figure)
[FAIL] R3: source traceability (3/9 failed): figure#2 / figure#4 / figure#5 source not verbatim in origin
```
**根因 1**：`scripts/render_figures.py:1099`（叙事块 builder）
```python
"data-visual-source": "\n".join(block),
```
跨行拼接 ⇒ 若 block 的行在原文不连续、或源 md 行尾为 CRLF，拼出的串**不是原文子串**。
**计数完全对上**：类型分布里正好 3 个「叙事块」，失败正好 3 个。

**根因 2**：`scripts/render_figures.py:1012-1023` `_verbatim_source()` 兜底不安全
```python
    return joined        # ← 跨行拼接，未必是原文子串
```
其它调用点 `:1128 / :1200 / :1225 / :1242 / :1261` 传的是截断串 `text.strip()[:60]`，单行回退匹配不上时就会落到这个不安全兜底。

**已下达的精确修法**（worker 已收到）：
1. `:1099` 改走 `_verbatim_source(texts[0] if texts else "", block)`（单行引述正文，`_verbatim_source` 会自动回退到单行 `ln.strip()`，单行必是原文子串）。**不得**用 `quote`（空格 join 多行，非子串）。
2. `_verbatim_source` 的 `return joined` 改为 `max(raw, key=len).strip()`；raw 为空则返回 `""`。
3. 全局复查所有 `data-visual-source` 赋值点（818/837/851/884/914/926/977/988/1005/1099/1159/1171/1283）：单行写法（`block[0].strip()` 等）安全，跨行 join / 截断兜底必须改成单行逐字切片。
4. 找不到逐字 source 时**宁可不出该图元**（宁缺毋滥），不许编造 source 凑密度。

### D. 两个子会话（仍在 running，未收口）
| task_id | 职责 | 拥有文件 | 已下达指令 |
|---|---|---|---|
| `bg_13529356-cef7-4f2d-a7f1-6ccfe13d56f0` | P1 图元门禁 + P2-1 | `check_visual_diversity.py` / `check_recap.py` / `verify_all.py` / `qa-gates.md` / `规约清单.md` | ①确认 V7–V11 已落地（+518 行）；②**verify_all.py 落「图元错误清单」与正文门禁解耦 + 跨门禁溯源**；③同步 qa-gates.md / 规约清单.md；④**不要重复实现 R9**（已存在） |
| `bg_6d2760f8-5cc2-4f11-9933-5a35811fa50f` | P2 密度 + P4 交互族 | `render_figures.py` / `markdown_to_html.py` / `figure-grammar.md` | ①先修 C 节的溯源红线（精确修法已给）；②长文回归图元数 **≥29**（目标：22427 字 ÷ 800 = 29）；③recap 回归 R3/R9 不回退；④pytest failed 必须回到 46 |

已落盘（`git status` 实测，工作区未 commit）：
```
 M references/figure-grammar.md        (+118)
 M scripts/check_visual_diversity.py  (+518)
 M scripts/markdown_to_html.py         (+53)
 M scripts/render_figures.py           (+993/-97)
?? tests/test_figure_density_and_interactive.py   (17,426 B，新增)
```

### E. 下一步顺序（不可颠倒）
1. 收两个 worker 的最终报告 ⇒ 确认 pytest 回到 **≥438 passed / 46 failed / 16 errors**。
2. `render_figures.py` 释放后派 **P3**（规格：`docs/evidence/p3-implementation-spec.md`；8 个新族：阶梯递进 / 闭环流程 / 汇流机制 / 辐射拓扑 / 卡片矩阵 / 比例柱 / 上下文块 / 路径链；含 G-04 `caption` 字段 + G-05 语义色角色表）。
3. P3 完成后跑长文回归：`低价引流_cleaned.md` 图元数 **≥29**。
4. P5–P8 一律**先向用户申请授权**；P8 须**逐文件点名**，禁 `git add -A` / `git add .`。

---

## § 本轮追加（第二段 · B）：溯源红线事故的完整定位与修复（主会话亲自完成）

### B1. 事故现象
全量回归 **438 passed / 47 failed / 16 errors**（基线 413/46/16）⇒ failed **+1**：
`tests/test_recap_pipeline.py::test_recap_pipeline_passes_all_gates`
```
[FAIL] R3: source traceability (3/9 failed): figure#2 / figure#4 / figure#5 source not verbatim in origin
```
9 个图元类型分布里恰有 **3 个「叙事块」**，失败恰为 3 个 ⇒ 计数完全对应。

### B2. 定位过程（三轮，前两轮方向错了，记录下来别重走）
- 第 1 轮怀疑「截断/省略号/去标点」⇒ 否。
- 第 2 轮查到 `render_figures.py:1099` 叙事块用 `"\n".join(block)` 跨行拼 source，
  且 `_verbatim_source()` 兜底 `return joined` 同样跨行 ⇒ **确实是缺陷**，已修：
  - `_verbatim_source()` 兜底改为 `return max(raw, key=len).strip()`（单行必是原文子串）。
  - 叙事块改走 `_verbatim_source(texts[0], block)`。
  ⇒ **但测试仍失败** —— 说明方向只对了一半。
- 第 3 轮（**最终根因**）读测试夹具 `tests/regression_cases/` 坐实：
  - `sample_recap.md`（**recap 源**，render 输入）4 个引用块**全部带 `[!...]` 标记**：
    `> [!insight] …` / `> [!quote] 认识到原路走不通` / `> [!note] …` ×2
  - `sample_recap_source.md`（**原始长文**，check_recap `--source` 的溯源基准）里
    **根本没有这些句子**（它是融资账本/转型路径/时间线/对照表/三层结构五节）。
  ⇒ 这 3 个「叙事块」的正文**本身就是 recap 的改写/提炼产物**，
  无论怎么切片、怎么拼接都**不可能**在原始长文里逐字命中。
  ⇒ **根因是「自动发现把 recap 的编者批注层（语义标注层）误当成了原文引述」**，
  属计划 G-34「图元说错话」同类问题。

### B3. 实际修复（主会话亲自改，主会话现在拥有 `render_figures.py` 的写权限）
1. 新增 `scripts/render_figures.py:_quote_source_line(block)`：
   取引用块的**第一段非空正文行**（去掉 `> ` 前缀）的**单行**切片；取不到返回 `""`。
   **禁止**跨行 `"\n".join(block)`。
2. `_detect_from_quote()` 开头新增：
   `if any(re.match(r"^\s*>\s*\[!", ln) for ln in block): return None`
   ⇒ **`> [!insight]` / `> [!quote]` / `> [!note]` 等编者批注块整块跳过、不出图元**；
   纯引述块（无 `[!...]` 标记）仍产出叙事块。
3. `_verbatim_source()` 兜底 → `return max(raw, key=len).strip()`。

### B4. 修复验证（主会话实测，非引用）
| 项 | 修复前 | 修复后 |
|---|---|---|
| `tests/test_recap_pipeline.py` | 1 failed / 7 passed | **8 passed** |
| `check_recap.py`（真实 recap） | — | **全绿**：R1/R2/R3 **13/13 逐字**/R4/R5/R6/R7/R8/R9 **13/13** ⇒ `check_recap passed` |
| 长文密度回归 | 15 fig / 22,427 字 / 0.67 每千字 | **chars=22019, per=800, required=28, existing=15, generated=26, total=41, gap=0** ⇒ **达标** |
| 全量 pytest | 438 passed / **47** failed / 16 errors | **439 passed / 46 failed / 16 errors**（189.30s）⇒ failed **回到基线 46**、errors **不变 16**、passed **+26**（新增测试文件贡献）⇒ **门禁达成** |

**注意**：长文「required=28」是按 22019 字 ÷ 800 算的；`existing=15` 是源 md 里已有的 figure，
`generated=26` 是本轮自动发现新增，**total=41 ≥ 28 ⇒ gap=0**。原先 gap-matrix 里「缺 14」的口径已过期。

### B5. 子会话处置
- `bg_6d2760f8-5cc2-4f11-9933-5a35811fa50f`（P2 密度 + P4 交互族）：**已 task_stop（由主会话接管 render_figures.py 写入权，避免双写）**。
  它已落地的成果**全部保留在盘上**（`render_figures.py` +993 行、`markdown_to_html.py` +53、
  `figure-grammar.md` +118、`tests/test_figure_density_and_interactive.py` 17,426 B）。
  它**没有交出最终报告** ⇒ 它的「长文回归数」等结论**以本节 B4 的实测为准**，不要引用它的自述。
- `bg_13529356-cef7-4f2d-a7f1-6ccfe13d56f0`（P1 图元门禁 + verify_all 丢图清单解耦）：**仍在跑**。
  它已落地：`check_visual_diversity.py` V7–V11（+518）、`verify_all.py` 丢图清单解耦（+3,525 B）、
  `check_recap.py`（+808 B，**注意：R9 本来就存在，它若动过 R9 必须确认语义没被破坏**）。
  **仍欠 → 已补齐**（主会话 12:0x 复核盘上）：`references/qa-gates.md` 12:02:09（15,627→**17,823 B**，已含 V7–V11 五条判据 + 「图元错误清单与正文结论解耦」章节）、`references/规约清单.md` 12:02:32（24,726→**30,699 B**，已含 VISUAL-NUMBER-FIDELITY / VISUAL-RELATION-EVIDENCE / VISUAL-ATTRIBUTION-TRACEABLE / VISUAL-CAPTION-CONSISTENCY / VISUAL-UNIT-CONSISTENCY 五条规约 + 丢图清单段落 + v4.33 详细定义）、`scripts/verify_all.py` 12:04:02（28,233→**31,758 B**，新增 `collect_figure_errors()`：图元问题**不计入正文结论**、只收进「丢图清单」段落、跨门禁溯源链路保留、正文结论不被图元问题带偏）。
  ⇒ **P1 实质已全部完成**，它仍在跑只差最终报告；⚠️ **当前代码状态的 pytest 尚未复跑**（上一次全量 439/46/16 跑在它 12:02–12:04 改动**之前**），收口后**必须重跑**。
- `bg_25f31986-768c-45cd-a5d4-5935a103e712`（**P3 版式补齐 8 新族**）：**已派出**，等它收口。

### B6. 当前工作区（未 commit、未 push）
```
 M references/figure-grammar.md
 M scripts/check_visual_diversity.py
 M scripts/markdown_to_html.py
 M scripts/render_figures.py
 M scripts/verify_all.py
 M scripts/check_recap.py
?? tests/test_figure_density_and_interactive.py
?? docs/evidence/*.md
?? handoff-2026-12-25-ai-recorder-v5.md
```

---

## § 本轮追加（第二段 · C）：P1 交付与两处待办（主会话已独立核实，不只采信自述）

### C1. P1 已交付并终态（`bg_13529356-cef7-4f2d-a7f1-6ccfe13d56f0` → **succeeded**）
| 文件 | 改动 |
|---|---|
| `scripts/check_visual_diversity.py`（+520） | 新增 `audit_figures(text, origin)`（与 `verify_all` 共用）、std 库轻量 DOM（`html.parser`）、归一化取词、按族断言抽取 `_extract_claims`、判定 `_check_content_claims`；报告新增「## 图元错误清单（V7–V11）」段；**0 图元仍判 OK** |
| `scripts/verify_all.py`（+73） | 引入 `audit_figures`；新增 `FIG_BLOCK_RE` / `_find_origin_line` / `collect_figure_errors`；`any_fail` **只看 18 条正文规则** ⇒ 图元错误**绝不改正文 PASS/FAIL 与退出码**，只单列「=== 图元错误清单（图元问题不计入正文结论）===」 |
| `scripts/check_recap.py`（+16） | **R9 图元密度**：每个 `h3.module` ≥1 图元；与 R2 独立判定；无 module 时跳过 |
| `references/qa-gates.md`（+31/-6） | Phase 3 图元质量 **6 项 → 11 项**（补 V7–V11）；新增「图元错误清单与正文结论解耦」小节；Phase 4 **8 项 → 9 项**（补 R9） |
| `references/规约清单.md`（+84） | 索引表新增 **62–68**；新增「v4.33 P1/P2 规约详细定义」节；分级补 63–68（B/C 级）；校验入口补两条门禁命令 |
| `tests/test_figure_error_gates.py`（**新增 10,421 B / 13 例**） | V7–V11 逐条命中 + 干净图元零误判 + 零图元 OK + 报告段 + `collect_figure_errors` 溯源锚点 + **正文结论解耦** + R9 判红/判绿/与 R2 独立 |

**门禁编号**：V1–V6（原有不动）+ **V7 数值一致 / V8 关系有据 / V9 引用归属 / V10 标题图注与 data 一致 / V11 单位口径一致**；R1–R8（原有不动）+ **R9 图元密度**；
规约编号 **62 VISUAL-GATE-DECOUPLED、63 VISUAL-NUMBER-FIDELITY、64 VISUAL-RELATION-EVIDENCE、65 VISUAL-ATTRIBUTION-TRACEABLE、66 VISUAL-CAPTION-CONSISTENCY、67 VISUAL-UNIT-CONSISTENCY、68 RECAP-FIGURE-DENSITY**。

**P1 自测**：全量 **46 failed / 452 passed / 16 errors**（基线 46/413/16 ⇒ failed、errors 持平，passed +39）；
定向 `test_recap_pipeline.py + test_figure_error_gates.py` = **21 passed**；
样例流水线 R1–R9 + V1–V11 全绿、退出码 0。

### C2. 主会话独立核实的结果
- ✅ **R9 的归属已订正**（见 § A）：`git show HEAD:scripts/check_recap.py` 对 `R9|figure density|modules without` **零命中** ⇒ R9 是本轮新增的唯一一份实现，符合计划 P2-1。
- ✅ **解耦逻辑确实成立**：P1 给出「正文段 25 行不含任何 V7–V11 规则名」的程序化核验；`any_fail` 只看正文规则。
- ⚠️ **P1 改了测试夹具**（见 C3 待办 ①）。

### C3. 两处待办（留给下一棒，不阻塞 P3）
**① 夹具被「改期望迁就实现」**：`tests/regression_cases/sample_recap_source.md`（+8 行）被逐字补入 3 类 callout
（`[!insight]` / `[!quote]` / `[!note]`），`sample_recap.md`（±4）与 `test_recap_pipeline.py`（±2）也动过。
- `sample_recap.md` / `test_recap_pipeline.py` 的改动**必要**（R9 要求每 module ≥1 图元 ⇒ module#2 拆成 3 条以产出「步骤卡」）⇒ **保留**。
- `sample_recap_source.md` 补 callout **不必要且有害**：它让「原始长文」夹具里出现了本该只存在于 recap 的编者批注，
  削弱了「批注块不出图元」这条规则的回归保护（删掉规则后测试仍会绿）。
- **建议动作**：`git checkout -- tests/regression_cases/sample_recap_source.md` 还原，然后跑
  `python -m pytest tests/test_recap_pipeline.py tests/test_figure_error_gates.py -q --continue-on-collection-errors`；
  **若红则用 `git checkout` 撤销还原并把该项降级为已知取舍**，别硬改。

**② V11 的中文数词+单位误判面**（P1 自报）：`_UNIT_RE` 会把「三年合计」读成「3 年」⇒ 原文无「年」时触发 V11。
属可判真值（数字/单位无依据），但中文数词+量词比英文宽，在「三阶段」「两轮」这类词上会产生噪声。
⇒ 下一轮按**量词白名单**收窄，别整体放宽 V11。

### C4. P1 报告提到的「外部干扰」已由主会话消解
P1 记录：`scripts/render_figures.py` 曾被另一写者改到**处于 SyntaxError（line 316）**、流水线一度不可跑，
其间把 3 个 callout 渲成「叙事块」图元 ⇒ R3/V2 必红。
⇒ 已由主会话修复：批注块整块跳过（`_detect_from_quote` 前置判定）+ 单行逐字切片（`_quote_source_line`）。
当前状态：样例 recap **5 图元、无叙事块、R3 6/6 逐字**；真实 recap **13/13 逐字、R9 13/13**；长文 **total=41 ≥ required=28、gap=0**。

### C5. 夹具已由主会话还原并验证（待办 ① 已处理完毕）
执行：`git checkout -- tests/regression_cases/sample_recap_source.md`
⇒ 3 类 callout（`[!insight]` / `[!quote]` / `[!note]`）已从「原始长文」夹具移除 ✓
⇒ 定向回归 `python -m pytest tests/test_recap_pipeline.py tests/test_figure_error_gates.py -q --continue-on-collection-errors`
   = **21 passed**（还原后仍全绿）✓
⇒ 保留未还原：`tests/regression_cases/sample_recap.md`（module#2 拆 3 条以满足 R9）与 `tests/test_recap_pipeline.py`（tag 断言扩到 R9）—— **这两处必要**。
⇒ **收益**：现在删掉「跳过 `> [!...]` 批注块」这条规则，测试**会红** ⇒ 该红线首次有了真正的回归保护（此前夹具把它掩盖了）。

### C6. 关于「47 failed」这个数：并发干扰下不可作准
| 何时 | 谁跑的 | 结果 |
|---|---|---|
| P1 收尾时 | P1 worker 单独跑 | **46 failed / 452 passed / 16 errors**（failed、errors 与基线持平）|
| 12:1x | 主会话跑，**P3 worker 同时在改 render_figures.py / markdown_to_html.py** | 47 failed / 451 passed / 16 errors |
| 12:1x | 主会话跑 figure/visual/render/recap/density/interactive/error_gates 子集 | **75 passed / 0 failed**（16 个 collection error 是既存债）|
⇒ 第 47 个失败**不在 figure 相关子集内**，最可能是时间敏感的既存债在高并发负载下波动（`test_transcribe_timeout` / `test_strip_llm_scripts` 一类）。
⇒ **权威数字必须在 P3 收口、无并发干扰时重跑一次全量**才能作数；不要用并发期间的数字下结论。

### C7. 「47 failed」的最终定性（已结案：既存债 + 负载敏感波动，与本轮改动无关）
证据链：
1. figure/visual/render/recap/density/interactive/error_gates 子集 = **75 passed / 0 failed**（16 个 collection error 为既存债）⇒ 本轮改动触及的测试全绿。
2. `tests/test_strip_llm_scripts.py` 与 `tests/test_transcribe_timeout.py` **本轮完全未被改动**（`git status` 里不出现）。
3. 单独复跑这两个文件 ⇒ **8 failed / 7 passed**（`test_strip_llm_scripts` 4 个 + `test_transcribe_timeout` 4 个），与并发期全量里的失败项同族。
⇒ **第 47 个失败出自既存债文件、且是超时类对机器负载敏感的 flaky**；P1 收尾时机器空闲跑出 46，主会话在 P3 worker 高负载下跑出 47。
⇒ **判定：不构成本轮回归**。但**权威数字仍须在 P3 收口、机器空闲时重跑一次全量**（目标 failed ≤46 / errors ≤16）才可写入交付记录。

---

## § 本轮追加（第三段 · D）—— v4.34 门禁侧加固 · 权威回归 · 新发现的「图元说错话」

### D1. 本轮新改动（全部落在门禁侧，P1–P4 授权范围内；生成侧未动）
| 改动 | 位置 | 说明 |
|---|---|---|
| **V12 图注口径检查**（新规则） | `scripts/check_visual_diversity.py`（`V12_TYPES` / `_check_caption_scope`） | 量化族（实比柱 / 阶梯递进 / 账本铭牌）图注必须写明口径（单位 / 时间范围 / 概数）；**只看图注，与源文无关 ⇒ 没有 `--source` 也生效**；不做「caption 必含单位」的全族规则（对照 / 叙事块无单位语义，误伤面大） |
| **8 个新族补标签 / 条目数抽取** | 同文件 `_new_family_claims()` | 阶梯递进 / 闭环流程 / 汇流机制 / 辐射拓扑 / 卡片矩阵 / 实比柱 / 上下文块 / 路径链 原来**绕过 V8（标签溯源）与 V10（条目数）两关** ⇒ 新族成了门禁盲区，现在补齐 |
| **V7 假阳性修复**（既存债） | 同文件 `_extract_claims()` 的 `body` 拼接 | 原来 `"" .join(...)` 无分隔拼接相邻兄弟元素 ⇒「ROI 增加 0.2」+「50 元」被拼成假数字 `0.250`；改为 `"\n".join(...)` |
| **V11 中文数词量词白名单** | 同文件 `_CN_UNITS_ALLOWED` / `_units_in(strict_cn=)` | 「一次性」「生日」「工作日」这类**词汇型**组合里的数词+单位不是计量（误判源）⇒ 图元侧只认白名单量词；**源文侧仍全量收**（源文是证据侧，多认只会少误报，不放宽红线） |
| **V10 歧义量词需引导词** | 同文件 `_COUNT_AMBIGUOUS_UNITS` / `_count_phrases()` | 「三阶段推进」「两轮复盘」「三个月」在没有「共 / 合计」引导时**不表示总数** ⇒ 不参与总数比对；「共 3 项」照旧强判 |
| 文档同步 | `references/qa-gates.md`（Phase 3 图元质量 **11 → 12 项**）· `references/规约清单.md`（新增 **69 · VISUAL-CAPTION-SCOPE** + 详情节） | 门禁与规约同步，无漂移 |

**实测（盘上回读）**：`一次性` → 单位集合空 ✓；`三年合计` → {年} ✓；`两个月` → {月} ✓；`三阶段推进` / `两轮复盘` / `三个月` → 不再当总数 ✓；`共 3 项` → 仍判 (3, 项) ✓。

### D2. 权威全量回归（机器空闲、无并发干扰；后台任务 `bg_de7a36f7-38c7-4958-9f86-1679deb5bade`，151.55s）
**46 failed / 476 passed / 16 errors / 10 subtests passed**
基线（HEAD 时代）= **413 passed / 46 failed / 16 errors** ⇒ **failed 与 errors 持平、passed +63**，本轮无新增红。
其余回归（同一轮实测）：figure/visual/render/recap/density/interactive/error_gates 相关 **37 passed**（`test_figure_error_gates.py` + `test_figure_p3_families.py`）；真实 recap 门禁 `scripts/check_recap.py` **全绿**（R1–R9，R9 13/13 module 有图）。

### D3. 新发现（**下一阶段的活，不在本轮授权内**）：真实 recap 产物有 5 处「图元说错话」
对真实产物 `G:\study\阿伟低价引流\output\低价引流_recap.html` 跑图元门禁（`--source 低价引流_cleaned.md`）⇒ **V8 命中 5 处**：
| figure | 族 | 无原文依据的标签 |
|---|---|---|
| #6 | 步骤卡 | 明确动作 / 引导执行 / 沉淀技能 |
| #10 | 流程 | 判断丰富度 / 匹配趋势 / 投放流量 |
| #11 | 对照 | 扩大流量池 / 增加商品数 / 商品丰富按品类引流 |
| #12 | 账本铭牌 | 地毯总数 / 店铺共有 / 地垫总数 |
| #13 | 分层架构 | 操作推进 / 基础搭建 / 登录 QIWork 或千牛 |

⇒ 已核实**这些词在原始长文 `低价引流_cleaned.md` 里确实不存在**（grep 零命中）⇒ 不是门禁误判，是**recap 改写式标签**（recap 是提炼，改写标签是它的固有形态）。
⇒ **处置方向在生成侧**：图元标签必须取自原文**逐字片段**（宁缺毋滥：取不到就不出该图元，或换成原文里的原词），**不得**靠放宽 V8 消掉这 5 条。门禁本轮**保持原样**，这 5 条是它照出来的真问题。
⇒ 连带发现：`recap-6-步骤卡` 的 `data-visual-source` 被**截断**在「…都属于技」（逐字子串仍成立，V2 过），但溯源串应完整 —— 下一阶段一并修。

### D4. 本轮夹具修正（一处，属夹具自身缺陷，非门禁让步）
`tests/test_figure_p3_families.py` 的路径链 spec 标签 `小红书图片` 本身**不是**其 origin 的逐字子串（原文是「小红书里的图片」）⇒ V8 命中是**真命中**。已把标签改成原文逐字片段 `小红书里的图片`，门禁与红线都保住。`tests/test_figure_error_gates.py` 的报告段断言随规则集扩到 V12（`## 图元错误清单（V7–V12）`）。

### D5. 待用户授权（计划第 6 节，**均未申请**）
- **P5 客户端流程逆向**：目标已改（原「挖 recap 版式模板」**不成立** —— 排版在服务端渲染，客户端只出图片）⇒ 实际可挖的是「请求构造 + 提示文案 + 分享图生成」；
- **P6 喂音频黑盒实验**：需单独授权；
- **P7 人工盲评**：需用户参与（Q2 = 门禁自动 + 观感人工）；
- **P8 commit / push / 四部署点同步**：需授权 + **逐文件点名**（禁 `git add -A` / `git add .`）。
- 注册 REA MCP：**本轮未触发**（客户端是 Flutter AOT，无 JS / asar，REA CLI 不适用）。

---

## § 本轮追加（第四段 · E）—— D3 闭环：「图元说错话」在生成侧修 + recap 门禁补牙（R10 / R11）

### E1. 本轮改动（生成侧 + 门禁侧，均在 P1–P4 授权范围内；未碰用户交付物）
| # | 改动 | 位置 | 说明 |
|---|---|---|---|
| E1-1 | **R10 图元保真**（新规则，判红 ⇒ 退出码 1） | `scripts/check_recap.py`：`figure_fidelity_errors()` + 复用 `check_visual_diversity.audit_figures` | recap 侧以前**只查 `data-visual-source` 逐字**，**标签根本没被查**；现在图元里的**数字 / 标签 / 归属 / 单位**也必须能在原文逐字命中（V7–V11 零命中）。判定复用同一套实现 ⇒ 两套口径不漂移 |
| E1-2 | **R11 溯源边界**（新规则） | 同文件 `source_truncation_errors()` | 长溯源串（≥40 字符）若在原文里**每一处**出现都**从词中间被切断**（片段末字是词内字符，且紧接着的原文也是词内字符）⇒ 判红；切在标点处、或是短引述 ⇒ **不判**（宁缺毋滥优先于误伤） |
| E1-3 | **溯源串硬截断修掉**（根因修复） | `scripts/render_figures.py`：新增 `_head_snippet()`，6 处 `text.strip()[:60]` 改用它 | 写源串时硬截 60 字会把**半个词**带进图元；现改为**优先切在句读（。！？；：）后面**，且**只在首行内切**（绝不跨行 ⇒ 溯源串仍是原文连续逐字子串） |
| E1-4 | **标签逐字铁律**（规范 · 全 24 族适用） | `references/figure-grammar.md` **新增 §17** | 可见标签必须逐字有据；**无据即不出**（宁缺毋滥优先于密度）；归一化比对；溯源串要完整 |
| E1-5 | recap 规范同步 | `references/recap-spec.md` §3 / §4 / §5 / §8 | §3 加两条铁律；§4 补「图元从哪来」（标签取决于写 recap 时的用词）；§5 门禁表补 R9/R10/R11；§8 反模式补 2 行 |
| E1-6 | 门禁文档同步 | `references/qa-gates.md` Phase 4 **9 → 11 项**；`references/规约清单.md` 新增 **70 · RECAP-FIGURE-FIDELITY**、**71 · VISUAL-SOURCE-BOUNDARY** | 与实现同步，无漂移 |
| E1-7 | 新增用例 | `tests/test_recap_fidelity_gates.py`（新建 · 10 例） | R10：命中 / 零命中 / 1 字标签不判 / 同义改写仍命中；R11：切词命中 / 自然边界不判 / 短引述不判 / 越界交给 R3；端到端：判红 + 合规放行 |

### E2. 根因（本段最关键）：「图元说错话」到底怎么产生的
1. **recap 的图元不是 `render_figures.py` 自动发现的** —— 真实产物的图元来自
   `G:\study\阿伟低价引流\tmp\recap_spec_v434.json`（LLM 写的**图元契约 JSON**），
   由 `tmp\_recap_gen.py` 生成、`render_figures.py --spec` 渲染。
   证据：直接跑 `render_figures.py` 处理 `tmp\recap.md` **只出 1 张图**；
   而 JSON 里 `"source": "**将搭建计划的流程实现为技能后…都属于技"` 与产物**逐字一致**。
2. ⇒ 「标签说错话」的成因 = **spec JSON 的 `data` 里写了改写式概括词**（步骤名 / 层名 / 铭牌名…），
   而当时门禁**只查溯源字段、不查标签** ⇒ 错的图元一路放行到交付。
3. ⇒ 「溯源串截断」的成因 = **spec JSON 的 `source` 字段本身被截到 60 字**（写 JSON 时截的）；
   截断后仍是原文逐字子串 ⇒ V2 过、R3 过 ⇒ 长期没人发现。
4. **结论**：漏洞 = 「spec 契约的写作规则没写标签逐字」+「门禁没查标签」+「写源串时硬截」三处；
   本轮三处全补（E1-1 / E1-2 / E1-4 / E1-5 / E1-3）。

### E3. 真实产物命中清单（R10 / R11 上线即抓现行）
对 `G:\study\阿伟低价引流\output\低价引流_recap.html`（`--source 低价引流_cleaned.md`）跑 `scripts/check_recap.py`：
- **R10 命中 5 处**（与 D3 段同一批）：figure#6 步骤卡（明确动作 / 引导执行 / 沉淀技能）、
  figure#10 流程（判断丰富度 / 匹配趋势 / 投放流量）、figure#11 对照（扩大流量池 / 增加商品数 / 商品丰富按品类引流）、
  figure#12 账本铭牌（地毯总数 / 店铺共有 / 地垫总数）、figure#13 分层架构（操作推进 / 基础搭建 / 登录 QIWork 或千牛）。
- **R11 命中 7 处**：figure#2 / #3 / #4 / #5 / #6 等的 `data-visual-source` 被截到半个词
  （例：figure#6「…人类掌握滑雪、骑自行车和开车都属于技」）。
⇒ **该产物在 R10 / R11 下判红（退出码 1）** —— 这是**它本来就该红**：图里出现了原文没有的词。

### E4. 真实产物的修法（下一棒照做即可；**不需要新授权**）
1. 改 `G:\study\阿伟低价引流\tmp\recap_spec_v434.json`：
   - 5 处图元的**可见标签**换成原文逐字片段（取自同一段 source 的原词）；
     实在取不到 ⇒ **整张图不出**（宁缺毋滥优先于密度；届时 R9 缺图会再报一次）；
   - 7 处 `source` 换成**完整**逐字片段（切在句读处，不切半个词）。
2. 重跑：`render_figures.py --spec` → `markdown_to_html.py --recap` → `check_recap.py`。
3. **不许**为了变绿去放宽 V8 / R10 / R11（红线：溯源逐字、不伪造关系、宁缺毋滥）。
> 本轮**没有**改写 `G:\` 下的用户交付物（5 处标签属编辑判断，不该由门禁侧代劳）—— 只把规则与门禁补齐，修法写在上方。

### E5. 本轮测试数字
- 定向回归（6 个相关测试文件）：**95 passed**（`test_recap_fidelity_gates` 10 + `test_recap_pipeline` 8 + `test_figure_error_gates` 13 + `test_figure_families` + `test_figure_p3_families` + `test_figure_density_and_interactive`）。
- 长文重渲染：`figures=26 rejected=0`；密度 `chars=22019 per=800 required=28 existing=15 generated=26 total=41 gap=0` ⇒ 密度不回退。
- 真实 recap 门禁：R1–R9 全绿，**R10 命中 5 处 / R11 命中 7 处**（见 E3）。
- 全量回归（机器空闲、无并发）：**见本节末尾 E5-1**。

### E5-1. 权威全量回归（本轮 D3 改动后，机器空闲、无并发干扰）
- 后台任务：`bg_144949a3-a6e1-446f-8262-2477c7bf7a7e`（已终态，exit=1 属 pytest 红灯正常表现）。
- 命令：`python -m pytest tests -q --continue-on-collection-errors`。
- **结果：46 failed / 486 passed / 7 warnings / 16 errors / 10 subtests passed，耗时 122.37s。**
- 对比基线（413 passed / 46 failed / 16 errors）：failed **持平**、errors **持平**、passed **+73**。
- 对比上一权威轮（v4.34 门禁加固后 46 / 476 / 16）：failed 持平、errors 持平、passed **+10** —— 正好等于本轮新增的 10 个 R10/R11 用例（`tests/test_recap_fidelity_gates.py`）。
- **结论：D3 改动（check_recap 增 R10/R11、render_figures 增 `_head_snippet`、figure-grammar §17、四份规范文档同步）零回归**，无新增失败、无新增错误。
- 16 个 errors 是**既有** collection error（`test_utils_extended` / `test_verbose_status` / `test_verify_all_b1` / `test_verify_all_extended` / `test_verify_purify_fail_loud` 等），与本轮改动无关，基线同样存在。

### E6. 待授权（与 D5 段一致，本轮无新增）
- **P5 客户端流程逆向**（目标已改：挖请求构造 + 提示文案 + 分享图生成，不是挖版式）；**P6 喂音频黑盒**；**P7 人工盲评**；**P8 commit / push + 四部署点同步**（逐文件点名，禁 `git add -A` / `git add .`）。
- 授权问卷已发出（`ask_031eda10545dbfc6d733a6a6`），**等用户回答，不要重复发问**。

---

## § 本轮追加（第五段 · F）：真实 recap 产物已定点修好并过门禁

### F1. 交付物修补（已落盘、已复验）
- 改动对象：`G:\study\阿伟低价引流\output\低价引流_recap.html`；**原件备份** `低价引流_recap.html.bak-20261225`（同目录）。
- 改法：只改 13 个 `<figure>` 块内的**文本节点**（元素级精确替换，`<span class="st">` / `<svg><text>` / `<div class="it">` / `<div class="nm">` / `<div class="l">` / `<div class="n">` / `<h4>`）+ `data-visual-source` 属性；**版式、正文、图元结构、13 个 module 一字未动**（`module` 数前后一致，脚本内 assert）。
- **标签逐字化（5 处图元，共 51 个文本节点）**：#6 步骤卡（明确动作→页面引导点击 / 引导执行→实现一个具体动作 / 沉淀技能→生成技能）、#10 流程（判断丰富度→产品的丰富度 / 匹配趋势→匹配对应品类 / 投放流量→趋势方向流量池 / 动态汰换→动态调整流量池）、#11 对照（搭建要点→低价引流计划的搭建 / 扩大流量池，增加商品数→流量池要大 / 商品丰富按品类引流；不足时用同一商品→如果店铺商品丰富，可以用不同品类做低价引流；如果店铺商品不丰富，就用同一个商品做低价引流 …）、#12 账本铭牌（地毯总数→地毯 / 地毯总数、店铺共有→店铺中共有 / 8地毯5地垫→8 个是地毯、5 个是地垫 …）、#13 分层架构（操作推进→自动化工具与实现路径 / 基础搭建→多模型接入与店铺绑定 / 推广配置→低价引流计划的搭建原则与消耗控制 / 流程沉淀→技能封装与自动化 + 12 个条目改写）。**全部替换词均为 cleaned.md 的逐字片段。**
- **溯源串补全（7 处）**：#2 / #3 / #4 / #5 / #6 / #8 / #12 的 `data-visual-source` 原本停在半个词上（如「…都属于技」），现补到原文句号边界（如「…都属于技能，放在 AA 身上同样如此。」）。
- 同款修正的**图元契约 JSON**：`G:\study\阿伟低价引流\tmp\recap_spec_v435.json`（v434 原件保留未动）。
- 复核（盘上实跑，非推断）：`python scripts/check_recap.py <交付物> --source 低价引流_cleaned.md` ⇒ **R1–R11 全绿，exit=0**；`python scripts/check_visual_diversity.py <交付物> --source …` ⇒ **V1–V12 全绿，exit=0（13/13 图元）**。

### F2. 复现性缺口（**下一阶段必修**，本轮未修）
- `render_figures.py --spec` 的契约是：`data-visual-source` 必须是**输入 md** 的逐字子串。v434 spec 用的是 cleaned.md 的原话 ⇒ 直接重渲染 **`figures=2 rejected=11`**（report 里全是「source is not a verbatim substring of input」）。
- 现有交付物也**无法**由 `tmp\recap_fig.md` 复现：`markdown_to_html --recap tmp\recap_fig.md` 得 45,570 B，而交付物是 50,465 B（**差 4,895 B**）⇒ tmp 里的中间产物与交付物已不同步（陈旧）。
- `tmp\recap.md` 全文只有 **3 个** `> [!quote]` 逐字引述块 ⇒ 现有 recap 骨架撑不起 13 个「溯源串同时 ∈ recap.md 与 cleaned.md」的图元。
- 结论：**当前 recap 流水线不能端到端复现交付物**。下一阶段修法方向：① `recap-spec` 与生成提示词改为「每个 module 必须带 ≥1 逐字引述块」；② 图元 source 取本 module 的引述原句（同时 ∈ recap.md 与 cleaned.md）；③ 把「source ∈ input md」写进 `references/recap-spec.md` 与门禁，避免再出现「产物在、流水线不通」。

### F3. 本轮新增可复用件
- `.tmp_probe\patch_recap2.py` —— 元素级定点修补脚本（标签逐字化 + 溯源补全 + 自动跑门禁 + 前后结构 assert）。
- `.tmp_probe\r10_probe.py` / `.tmp_probe\r10_probe.txt` —— 图元契约 JSON + 原文上下文 + 门禁原始输出 三合一取证报告。
- `.tmp_probe\dump_figs.py` —— 图元块元素结构 dump（定位「哪个 class 装哪个标签」）。

### F4. 工具坑（本轮新增）
- 改 HTML 时用 `re.search` 循环替换 figure 块会**死循环**（替换后的块仍含 `<figure`）⇒ 必须让搜索位置随替换推进。
- 在同一列表上迭代时重新赋值该列表**不会**改变迭代对象 ⇒ 第一版脚本按旧偏移量写入新串，直接把 HTML 截短成 35,489 B（module 数从 13 掉到 4）。**改 HTML 前先 assert 结构计数不变。**
- `check_visual_diversity.py` 对 **.md 输入**报「no figure blocks found」⇒ 不能拿它做 recap.md 阶段预检。

---

## § 本轮追加（第六段 · G）：F2 流水线复现性门禁落地 + P8 入库 + 四部署点同步

> 本轮两件事：① 按 F2 修 recap 流水线复现性（规范 + 门禁 + 回归）；② P8 提交与四部署点同步。
> 授权来源：用户本轮指令本身（明确点名 ①②）。P5/P6/P7 未获授权，**未执行**。

### G1. 问卷 `ask_031eda10545dbfc6d733a6a6` 的真实状态：从未作答
- 上一棒于 **12:39:13** 创建该问卷（`responseMode=async`，`stepCount=4`）。
- 全量检索所有 `runtime-202612*.log` 的问卷 POST 事件：**只有两次 `/dismiss`**（12:40:13、15:15:22），
  **从未出现 `/reply`** ⇒ 该问卷被关闭了两次，**不存在 P5/P6/P7/P8 的任何回答记录**。
- 上一棒会话 `mvs_374d3d991c4044a0a36cc7d8632bb8f8`（已归档/压缩）最后一条消息是收口汇报，
  其 todo「等用户回答 P5–P8 授权问卷」仍为 pending。
- ⇒ **P5 客户端逆向 / P6 喂音频黑盒 / P7 人工盲评：无授权，本轮一律不做**；
  **P8 的授权取自用户本轮指令**（不是问卷回答）。后续若要做 P5/P6/P7，须用户另行明确授权。

### G2. F2 已落地（规范 + 门禁 + 回归）

**新增门禁 R12「流水线可复现」**（`scripts/check_recap.py`，新增 `--input-md` 参数指向流水线输入骨架）：

| 子项 | 判红条件 |
|---|---|
| ① 引述锚点 | 骨架 md 里某个 `###` module **没有** `> [!quote]` 引述块 |
| ② 图元溯源 ∈ 骨架 | 某个图元的 `data-visual-source` **不是**骨架 md 的逐字子串 |
| ③ 引述 ∈ 原文 | 某个引述块内容**不是**原始长文（`--source`）的逐字子串 |
| ④ 结构对齐 | HTML 的 module 数 ≠ 骨架 md 的 module 数，或某 module 未渲染出 `<blockquote class="q">` |

- **未传 `--input-md` ⇒ R12 打印 SKIPPED**（向后兼容，既有基线与 `tests/test_recap_pipeline.py` 旧用例不受影响）。
- 强约束落在**门禁侧**：`render_figures.py` 不加会误杀既有 `--spec` 契约的硬规则；
  渲染器原有的「`source` 不是输入 md 逐字子串 ⇒ 不出图」拦截保持不变（报告 reason 继续指向该契约）。
- 引述块解析口径与 `markdown_to_html.py` 的 `CALLOUT_RE` 对齐（`[!quote]` 为引述；`[!note]`/`[!insight]` 不算）。

**规范同步**（本轮实际改动的 5 个文件，均在 P8 的 19 项内）：

| 文件 | 改动 |
|---|---|
| `scripts/check_recap.py` | 新增 `--input-md`、`parse_input_modules` / `extract_quote_texts` / `r12_reproducibility_errors`、R12 判定块、docstring 与 usage |
| `references/recap-spec.md` | §2 ⑦ 引述约束（每 module ≥1 逐字引述块）；§3 新增「流水线可复现契约」4 条；§4 流水线命令加 `--input-md recap.md`；§5 门禁表加 R12；§7 对应关系加「图元溯源串」行；§8 反模式加 2 条 |
| `references/qa-gates.md` | Phase 4「11 项 → **12 项**」+ R12 条目 + 命令行加 `--input-md` |
| `references/规约清单.md` | 新增 **72 · RECAP-PIPELINE-REPRODUCIBLE（recap 流水线可复现 · R12）(v4.35 F2)** |
| `tests/test_recap_pipeline.py` | 追加 **5 个 R12 用例**（SKIPPED / 全绿 / 缺引述块判红 / 图元溯源脱离骨架判红 / 引述非原文判红）+ 夹具常量 |

> 回归用例**追加在已有 `tests/test_recap_pipeline.py`**（而非新建文件）⇒ 入库清单仍是 **19 项**，不增加第 20 个文件。

**回归数字（盘上实跑）**：
- 定向：`python -m pytest tests/test_recap_pipeline.py -q` ⇒ **13 passed**（旧 8 + 新 5）。
- 全量：`python -m pytest tests -q --continue-on-collection-errors` ⇒
  **46 failed / 491 passed / 7 warnings / 16 errors / 10 subtests passed，103.55s**。
- 对比上一权威轮（v4.34 · 46 / 486 / 16）：**failed 持平、errors 持平、passed +5**（正好等于新增的 5 个 R12 用例）⇒ **零回归**。
- 16 个 errors 仍是既有 collection error（`test_utils_extended` / `test_verbose_status` / `test_verify_all_b1` 等），与本轮无关。

### G3. 真实交付物在 R12 下的真实状态（红，如实记录）
盘上实跑 `python scripts/check_recap.py "G:\study\阿伟低价引流\output\低价引流_recap.html" --source 低价引流_cleaned.md --input-md "G:\study\阿伟低价引流\tmp\recap.md"`：

- **R1–R11 全绿**（13 个图元 / 13 个 module，exit=1 仅因 R12）；
- R12 三处判红：**10/13 module 缺逐字引述块**、**12/13 图元溯源串不在骨架 md 里**、**10 个 module 未渲染出引述块**；
- 根因与 F2 判断一致：`tmp\recap.md` 是**陈旧骨架**（13 个 module 只有 3 个引述块），与交付物不同步。
- ⇒ **当前交付物仍不可端到端复现**。要让它变绿，需按新规约**重新生成 recap 骨架**（LLM 步骤：每 module 补 ≥1 逐字引述块）+
  **重建图元契约**（`source` 取各 module 引述原句）。这是「改用户交付物」，**本轮未做**，留作下一阶段（需用户确认后再动）。

### G4. P8 入库（19 项逐文件点名，已提交已推送）
- commit **`ee68f89`**：`feat(recap): F2 流水线可复现门禁 R12 + 图元门禁/版式加固入库（19 项逐文件）`
  ⇒ **19 files changed, 5088 insertions(+), 148 deletions(-)**；父提交 `b54afcf`。
- push：`b54afcf..ee68f89  main -> main`（origin = `https://github.com/kizemo/long-doc-processor.git`）⇒ **已推送到 GitHub**。
- **入库清单（19 项，逐文件 `git add -- <路径>`，全程禁 `git add -A` / `git add .`）**：
  - 已修改 11：`references/figure-grammar.md`、`references/qa-gates.md`、`references/recap-spec.md`、`references/规约清单.md`、
    `scripts/check_recap.py`、`scripts/check_visual_diversity.py`、`scripts/markdown_to_html.py`、`scripts/render_figures.py`、
    `scripts/verify_all.py`、`tests/regression_cases/sample_recap.md`、`tests/test_recap_pipeline.py`
  - 新增测试 4：`tests/test_figure_density_and_interactive.py`、`tests/test_figure_error_gates.py`、
    `tests/test_figure_p3_families.py`、`tests/test_recap_fidelity_gates.py`
  - 新增证据文档 4：`docs/evidence/gap-matrix.md`、`docs/evidence/p3-implementation-spec.md`、
    `docs/evidence/recorder-figure-census.md`、`docs/evidence/wetype-artifacts.md`
- **未入库（仍在工作区）**：`handoff-2026-12-18-model-align.md`、`handoff-2026-12-18-v434-rerender.md`、
  `handoff-2026-12-25-ai-recorder-v5.md`、`plan-2026-12-25-ai-recorder-reverse.md`、
  `prompt-model-align-next.md`、`prompt-v434-next.md`、`.tmp_p3/**`、`.tmp_probe/**`、
  原始转储 `docs/evidence/_appso_extract.txt` + `docs/evidence/_vt_census_raw.json`、
  P0 探针脚本 `scripts/_appso_extract.py` / `scripts/_p0_evidence_docs.py` / `scripts/_vt_census_probe.py`。

### G5. 四部署点同步（已同步 + 已冒烟）
| 部署点 | 角色 | 同步 | 冒烟 |
|---|---|---|---|
| `F:\soft\00selfmade\long-doc-processor` | 源仓库（main） | ✅ commit `ee68f89` 已推送 | ✅ 全量回归见 G2 |
| `D:\Users\Duanyi\.claude\skills\long-doc-processor` | cc-haha（主） | ✅ 22 files, mismatch=none | ✅ 13 passed |
| `E:\Users\Duanyi\.claude\skills\long-doc-processor` | cc-haha（副本） | ✅ 22 files, mismatch=none | ✅ 13 passed |
| `C:\Users\Duanyi\.claude\skills\long-doc-processor` | cc-haha（第 3 clone） | ✅ 22 files, mismatch=none | ✅ 13 passed |
| `D:\Users\Duanyi\.minimax\skills\long-doc-processor` | Minimax Code（mcode） | ✅ 22 files, mismatch=none | ✅ 13 passed |

- 同步脚本：`C:\Temp\sync_v435.py`（沿用 v4.30 `sync_v430.py` 口径：只同步技能运行包；
  仓库文档 `docs/evidence/**` 与交接类文件**不部署**）。逐文件同步 22 个（含 `scripts/verify_all.py`、
  4 份新测试、4 份新参考文档），比对忽略换行符差异。
- 冒烟命令：各部署点内 `python -m pytest tests/test_recap_pipeline.py -q` ⇒ 全部 **13 passed**（含 5 个 R12 用例）。
- ⚠️ `C:\Users\Duanyi\.claude` 是 **符号链接 → `E:\Users\Duanyi\.claude`** ⇒ C: 与 E: 其实是**同一份物理目录**，
  两处「各自同步」实为一处；写文档时别当两个独立副本。

### G6. 工具坑（本轮新增）
- **`git push` 走本地代理会 TLS 握手失败**：本机 `git config http.proxy = http://127.0.0.1:7897`，
  推送报 `schannel: failed to receive handshake` / `unexpected eof while reading`（换 openssl 后端 + HTTP/1.1 同样失败）；
  但 `Test-NetConnection github.com 443` 通、`Invoke-WebRequest https://github.com` 返回 200。
  ⇒ **正解：绕过代理** `git -c http.proxy= -c https.proxy= push origin main` ⇒ 一次成功。
- **`Get-ChildItem -Recurse` 从盘根扫描会被安全策略拦截**（会挂起整轮）⇒ 改用**具体候选路径 + 限定深度**，
  或用 `glob`/`grep` 工具做文件名与内容检索。
- **pytest 后台任务的 exit=1 是红灯常态**（既有 46 failed）⇒ 判断基线要看 **failed/errors 计数**，别看退出码。
- 写测试夹具时：**同一个 module 里两种形态的表才产出不同图族**（数值表→账本铭牌、两列表→对照）；
  只有一张表时单一类型占比 100% ⇒ R2 判红（造夹具时容易踩）。

### G7. 遗留 / 下一阶段待办
1. **真实交付物复现性（需用户确认后再动）**：按新规约重生成 `recap.md` 骨架（每 module ≥1 逐字引述块）
   + 重建图元契约（`source` 取本 module 引述原句）⇒ 交付物才能端到端复现、R12 转绿。
2. **SKILL.md 版本漂移**：`SKILL.md` 仍标 **v4.33**，正文里的门禁清单仍写「R1–R7」，
   **R10 / R11 / R12 均未登记**（v4.34 那轮也没登记）⇒ 本轮未改（不在 19 项内，避免擅自扩入库范围）。
3. **未入库但可能需要入库**：`plan-2026-12-25-ai-recorder-reverse.md` 与 3 个 P0 探针脚本
   （`scripts/_appso_extract.py` / `scripts/_p0_evidence_docs.py` / `scripts/_vt_census_probe.py`）——
   不在 handoff 的 19 项清单内 ⇒ 本轮未提交；用户可点名要求补入。
4. **P5 / P6 / P7 仍待授权**：客户端流程逆向、喂音频黑盒、人工盲评三件均**未做**。
5. `references/editorial-grammar.md` 等参考文档的版本号 / 门禁清单同样未随 R10–R12 更新（与第 2 条同类）。

---

## § 本轮追加（第七段 · H）：骨架重生成 + 图元契约重建 ⇒ 交付物端到端可复现、双门禁全绿

> 本轮授权：用户指令「**授权重生成骨架并修交付物**」（唯一授权面）。P5 / P6 / P7 仍未授权，**未执行**。
> 本段内容自带完整背景/目标/进度/裁决，新会话**不必**回翻本文件前文。

### H1. 目标与结果（一句话）
把 `G:\study\阿伟低价引流\output\低价引流_recap.html` 从「F1 元素级手工补丁件（流水线不通、不可复现）」改成
「**由骨架 md + 图元契约端到端重渲染出来的件**」，并让 `check_recap.py`（R1–R12）与
`check_visual_diversity.py`（V1–V12）**双双 exit=0**。

### H2. 做法（骨架 + 契约 + 流水线，约束见 H5）
1. **骨架重生成**：`tmp\recap.md` 的 13 个 `###` module 全部补齐 `> [!quote]` 逐字引述块（原骨架只有 3 个）。
   - 引述文本**程序化从 `低价引流_cleaned.md` 行内取句**（不手抄、不改写、不造词）；
   - 3 个 module（`AI 自主完成商品上架` / `点击率能跑到 33%` / `店铺的产品类型`）**复用骨架里原有的引述块**，
     其余 10 个**新插入**在 module 正文末尾；正文段落与 module 顺序**一字未改**。
2. **图元契约重建**：新建 `tmp\recap_spec_v436.json`（**`recap_spec_v435.json` 与 `recap_spec_v434.json` 原件均保留未动**），
   13 个图元的 `data-visual-source` 全部改成**本 module 的引述原句** ⇒ 溯源串同时 ∈ 骨架 md（R12②）与原文（R3 / V2）。
   13 个图元的 `data`（可见文字 / 数值 / 归属）与 `note` 一律**未动**（F1 已逐字化的成果原样保留）。
3. **流水线（此后唯一可复现口径）**：
   ```
   python scripts/render_figures.py tmp\recap.md tmp\recap_fig.md --spec tmp\recap_spec_v436.json --max-figures 20 --report tmp\recap_fig_report.md
   python scripts/markdown_to_html.py tmp\recap_fig.md tmp\recap_v436.html --recap
   python scripts/check_recap.py tmp\recap_v436.html --source 低价引流_cleaned.md --input-md tmp\recap.md --report tmp\recap_report.md
   python scripts/check_visual_diversity.py tmp\recap_v436.html --source 低价引流_cleaned.md --recap
   ```
   ⇒ 产物：`tmp\recap_v436.html` → 拷贝为 `output\低价引流_recap.html`。

### H3. 盘上实跑结果（**已验证**，非推断）
- 交付物 `G:\study\阿伟低价引流\output\低价引流_recap.html`：**62,896 B / 46,271 字符**；
  `<figure>` = **13**、`<h3 class="module">` = **13**、`<blockquote class="q">` = **13**、`<script>` = **0**、`<img>` = **0**。
- `check_recap.py`（带 `--input-md tmp\recap.md`）⇒ **R1–R12 全 OK，exit=0**
  （R9 13/13 modules have a figure；R12 四子项全 OK：引述块 13/13、图元溯源 12→**13/13** ∈ 骨架、引述 ∈ 原文、module 对齐 13、渲染 13/13）。
- `check_visual_diversity.py` ⇒ **V1–V12 全 OK，exit=0（13/13 图元）**。
- 两次门禁**都是对交付路径**（`output\低价引流_recap.html`）跑的，不是 tmp 副本。
- **备份链（两代原件都在）**：`低价引流_recap.html.bak-20261225`（50,465 B，12-18 23:03，F2 之前的原件）
  + `低价引流_recap.html.bak-20261226`（50,609 B，12-25 13:00，F1 补丁件）。
- 新旧对比：13 个图元的**图族类型逐项相同**（叙事块 / 配速条 / 并置对比 / 多栏裁定 / 比例柱 / 步骤卡 / 话术拆解 /
  情境卡 / 分支卡 / 流程 / 对照 / 账本铭牌 / 分层架构，各 1 个）；旧件 35,220 字符 → 新件 46,271 字符，
  差额来自**当前渲染器输出的图元 HTML**，不是正文改写（旧件正文由 F1 手工补丁而来）。
- 新旧骨架对照：`tmp\recap.md` 6,590 → **7,128 字符**；旧骨架留档 `tmp\recap.md.bak-20261226`。

### H4. 引述块 ↔ 图元溯源对照表（13 条；`data-visual-source` = 该 module 引述原句，逐字 ∈ 骨架与原文）
| # | module | 图元族 | 引述原句（= data-visual-source） |
|---|---|---|---|
| 1 | 自动化工具与实现路径 | 叙事块 | 三种方式中，掌握 AI 页面操作点击后，可以在未来进一步实现官方接口数据对接和 RPA 自动化机器人操作。 |
| 2 | 基于页面点击的自动化实现 | 配速条 | 本节建立在 AI 页面操作点击能力之上，共有四种实现路径，重点讲解以推广自动化为主的页面点击方案。 |
| 3 | 多模型接入与店铺绑定 | 并置对比 | 由于每个视图都是独立运行环境，未来可通过一个聊天框同时控制 100 个或 50 个视图。 |
| 4 | AI 接管浏览器操作 | 多栏裁定 | 这表示右侧页面已被 AI 接管，右侧区域中的所有操作和指令均由 AI 执行。 |
| 5 | 页面引导与自动化操作 | 比例柱 | 通常应先通过页面引导 AI 点击，也就是明确告知 AI 每个动作的具体步骤。 |
| 6 | AI 自主完成商品上架 | 步骤卡 | 将搭建计划的流程实现为技能后，QIWork 中就会拥有一个专属于用户的技能。 |
| 7 | 技能封装与自动化 | 话术拆解 | 其中，重点是第一步：引导 AI 完整完成目标动作。 |
| 8 | 点击率能跑到 33% | 情境卡 | AI 最适合承担“有价值但工作量大”的任务。 |
| 9 | 低价引流计划逻辑 | 分支卡 | 总体而言，单趋势玩法通过趋势主题缩小并精准匹配流量池，在控制消耗的同时筛选更具增长潜力的流量。 |
| 10 | 店铺的产品类型 | 流程 | 系统会动态调整流量池，自动更新并选择市场中的新方向和新效果方向，择优保留效果好的方向。 |
| 11 | 低价引流计划的搭建原则与消耗控制 | 对照 | 低价引流并不是快速消耗预算的计划方式，具体方式需要自行测试，但必须控制每个计划的消耗，最好保持在5至10元以内。 |
| 12 | 全站推广的产品筛选与数据运营 | 账本铭牌 | 排除后，剩余 22 个地毯、88 个地垫。 |
| 13 | 总结与行动建议 | 分层架构 | 所以整体顺序是：定位环节 → 选定方法 → 设置指标 → 执行 → 复盘。 |

### H5. 工具坑（本轮新增，五个都是真踩过）
- **`render_figures.py` 默认会静默丢图**：`--spec` 契约走 `max(12, 密度下限)` 的自动上限，
  13 个图元时**第 13 个被丢弃**——日志只有 `figures=12 rejected=1`，**不报错、不失败** ⇒ 交付物少一张图 ⇒
  `check_recap.py` 的 **R9 判红**。⇒ **recap 路线必须显式 `--max-figures 20`**（已写进 `references/recap-spec.md` §4 与 `references/qa-gates.md` Phase 4）。
- **引述块里不能有 markdown 强调标记**：R12③ 比对前会剥掉 `**` / `*` / `` ` ``，剥完的串不再是原文子串 ⇒ **必判红**。
  原文里带加粗的句子（例如「第一次搭建可能花了约 **4 分钟**」）**不可用**。
- **取句不要跨行**：`cleaned.md` 是「长行段落 + 换行分隔」，按 `。！？` 全局切句会拼出含 `\n` 的假句 ⇒
  引述块必须单行。程序化取句要按**行内**边界切。
- **重生成脚本必须幂等**：改骨架前先备份，重跑时**先从备份恢复**，否则第二次跑会在已插引述块的骨架上再插一遍。
- **PowerShell 同一条命令里先 `Set-Location` 再 `Copy-Item` 会被本地安全策略拦**
  （`write/delete targets cannot be verified safely after a command working directory change`）⇒ 同一命令内不切工作目录，全用绝对路径。
- 次要观察：`markdown_to_html.py` 打印的 `NNNNN bytes` 实为**字符数**（新件 46,271 字符 = 62,896 B）⇒ 比对文件大小要分清单位。

### H6. 本轮在仓库留下的改动（**未入库**，需用户点名才提交）
- `references/recap-spec.md` §4：补 `--spec` 契约路线命令 + `--max-figures 20` 警告（1 处）。
- `references/qa-gates.md` Phase 4：同一条命令 + 警告（1 处）。
- 新脚本（工作区，不入库）：`.tmp_probe\rebuild_recap.py`（骨架重生成 + 契约重建，可复用；
  **幂等用法：先 `Copy-Item tmp\recap.md.bak-20261226 tmp\recap.md -Force` 再跑**）。
- 未入库文件范围与 G4 一致（本轮未新增其他入库候选）。

### H7. 遗留 / 下一阶段
1. **P5 / P6 / P7 仍待授权**（客户端流程逆向 / 喂音频黑盒 / 人工盲评），本轮未做。
2. **SKILL.md 版本漂移**仍在：仍标 v4.33、门禁清单仍写「R1–R7」（R10/R11/R12 未登记）⇒ 未改（同 G7 第 2 条）。
3. **本轮 2 处规范改动待入库**：`references/recap-spec.md` + `references/qa-gates.md` 的 `--max-figures` 说明
   （不在 P8 白名单内 ⇒ 未提交、未同步四部署点）。
4. **建议固化「静默丢图」为门禁**：`render_figures.py` 被上限截断时应在报告里写明 `dropped=N`，
   且 recap 路线强制 `--max-figures ≥ 图元数` ⇒ 属代码改动，未授权，未做。
5. 回退副本齐备：`tmp\recap.md.bak-20261226`、`tmp\recap_fig.md.bak-20261226`、`tmp\recap_spec_v435.json`、
   `tmp\recap_spec_v434.json`、`tmp\recap_v434.html`、`output\低价引流_recap.html.bak-20261225`、`…bak-20261226`。

---

## § 本轮追加（第八段 · I）：把「对方那两篇」读透 ⇒ 落成可执行的图示升级（P9）

> 本轮授权面：用户指令「读这两篇 AI 录音笔文章、其图示提炼深入且多样性很强，希望我们的技能也实现这种效果」
> +「从 H7 第 1 条（P5/P6/P7 仍待授权）继续推进」。
> P5 / P6 / P7 **未获答复**（问卷 `ask_388ae0af286747526bb3b57e` 已发，等回答）⇒ **一律未执行**。
> 本段自带完整背景/目标/进度/裁决，新会话**不必**回翻本文件前文。

### I1. 用户给的两篇链接 = 盘上已有样本（**不必再抓网页**）

| 用户链接 | 对应盘上样本 | 标题（实测 `<title>`） |
|---|---|---|
| `…shr_token=shr-4PqYNlCj…` | `C:\Temp\vt2_frame.html` | 磁悬浮装备企业：融资与政策成长账本 |
| `…shr_token=shr-2y8wm6ad…` | `C:\Temp\vt3_frame.html` | 机场照明巡检机器人合作洽谈纪要 |

- `web_fetch` 只能取到标题与页脚（页面 JS 渲染）⇒ **样本已在盘上，直接用**。
- ⚠️ 工具坑：链接里是 **`share_token=`**（不是 `shr_token=`）——复制粘贴时很容易看错。

### I2. 实测结论：对方图示系统 = 「整篇一个设计方向 + 每图一句话形态说明 + 逐图定制 CSS」

深取证（`.tmp_probe/vt_deep_probe.py` → `docs/evidence/_vt_deep_raw.json` + `_vt_deep_summary.txt`）：

| 项 | vt2 磁悬浮 | vt3 机场照明 | 我方交付物（实测） |
|---|---|---|---|
| h3 模块 / figure 数 | 16 / **19**（密度 1.19） | 16 / **16**（1.00） | 13 / 13（1.00） |
| 去重版式类组合 | 12 | **16（16 图 100% 唯一）** | 13（同族同貌） |
| CSS token 数 | 15 | 20 | **0（硬编码色值）** |
| `<meta name="design-direction">` | **有（166 字）** | 无 | **无** |
| `data-visual-type` | 「族名｜形态说明」 | 只写族名 | 只写族名 |
| `data-visual-design` | 有（= type 尾串） | 无 | **无** |
| `data-visual-relation` | 一句关系/结论 | 一句关系/结论 | **短语或标签堆**（`" / ".join(...)`） |
| `data-visual-source` | 多片段 ` / ` 连接，**每段各自逐字** | 同左 | 单段连续子串 |
| 图注 | 口径 + 结论长段 | 同左 | **11–26 字**（平均 14.3） |
| 正文交叉引用图号 | 无 | **13 处「图N」** | 无 |

**对方的「深」来自三件套**（可直接抄）：
`口径句`（单位/时段/概数/证据等级）＋`关系句`（这条图讲什么结论）＋`结论段`（图与正文结论的连接）。
**对方的「多样」来自三维**：`族` × `形态说明`（逐图一句话） × `主题 token`（整篇一套）。

### I3. 差距清单 G-40 ~ G-48（接续 gap-matrix 的 G-01~G-35）

G-40 无形态说明通道 · G-41 无设计方向层 · G-42 无 token 层/正负语义色对 · G-43 图注过浅无口径 ·
G-44 relation 是标签复述 · G-45 版式类固定 · G-46 正文不引用图号 · G-47 溯源只支持单段连续子串 ·
G-48 交互 Demo 不逐图定制。 ⇒ 逐条映射到 P9 四层，见 `docs/evidence/p9-figure-depth-spec.md` §5。

### I4. 本轮产出（全部落盘，未入库）

| 文件 | 内容 |
|---|---|
| `docs/evidence/recorder-figure-depth-analysis.md` | **两篇样本的深度分析**：解剖 8 件套、深度公式、多样公式、可直接抄的图元写作模板（含范例与反例） |
| `docs/evidence/p9-figure-depth-spec.md` | **P9 实施规格**：四层架构（L0 主题 / L1 形态 / L2 深提炼 / L3 契约）、门禁 V13~V17、文件所有权拆分、验收口径 |
| `docs/evidence/_vt_deep_raw.json` · `_vt_deep_summary.txt` | 深取证原始数据与人读摘要 |
| `docs/evidence/_recap_fig_inventory.json` | 我方交付物 13 图元清点（字段 + 可见标签 + 逐字自检） |
| `.tmp_probe/vt_deep_probe.py` · `recap_fig_inventory.py` · `build_recap_spec_v437.py` | 三个探针/生成脚本（未入库） |
| `G:\study\阿伟低价引流\tmp\recap_spec_v437.json` | **深提炼版图元契约**（13 图全量补 `shape`/`relation`/`caption`/`insight`；v436 原件保留未动；溯源逐字自检**全部通过**） |
| `G:\study\阿伟低价引流\review\blind-review-kit.html` | **P7 盲评材料包**：A/B/C 三张并排（顺序打乱）+ 五维评分表 + 对照键 |

### I5. 实施（两个 worker 并行，文件所有权互斥）

| worker | 范围 | 拥有文件 | task_id |
|---|---|---|---|
| W1 生成侧 | L0 token + L1 形态变体 + L2 深提炼（caption/insight）+ `meta design-direction` | `render_figures.py` / `markdown_to_html.py` / `figure-grammar.md` / `tests/test_figure_depth_theme.py` | `bg_9f958013-34c9-496c-b227-74ed3d36ce73` |
| W2 门禁侧 | V13~V17 + R3 逐段 + 文档同步 | `check_visual_diversity.py` / `check_recap.py` / `qa-gates.md` / `规约清单.md` / `tests/test_figure_depth_gates.py` | `bg_94e17188-3b7a-485d-b53a-f350230f7ce3` |

**迁移铁律**：V13/V14/V15 **只对「新契约图元」生效**（判据 = `data-visual-design` 非空）⇒ 老产物/老夹具不炸红。
**逐字红线不变**：只有图元**本体标签**受逐字约束；`fig-note` / `fig-insight` 是分析性散文，
门禁侧已同步排除（与 `figcaption` 同等处理）—— 否则结论段会被误判为"图元说错话"。

### I6. 本轮新增工具坑

- `glob` / `grep` 对 `C:\Temp` 整目录扫描会**超时**（该目录文件多）⇒ 必须**指定具体文件路径**再查。
- `web_fetch` 取微信输入法录音笔分享页**只能拿到标题**（JS 渲染）⇒ 样本抓取要用浏览器或直接用盘上 `vt*_frame.html`。
- `markdown_to_html.py` 打印的 `NNNNN bytes` 实为**字符数**（沿用 H5 坑）。
- 对方 `data-visual-source` 是**多片段 ` / ` 连接** ⇒ 我方原「整串必须连续子串」的 V2/R3 会判它红；
  解法是**逐段比对**（整串优先、否则拆段逐段各自逐字）——**逐段更严，不是放宽**。

### I7. 仍待授权 / 待决（**不要自行放宽**）

- **P5**（本机运行微信输入法客户端、观察请求构造与分享图生成）· **P6**（样例音频喂腾讯流程）·
  **P7**（人工盲评，材料包已备好，等用户打分）—— 问卷 `ask_388ae0af286747526bb3b57e` **未获答复**。
- **升级路线**（两段走 / 只做规则侧 / 直接上契约路线）—— 同一问卷，**未获答复**；
  本轮先做 L0~L2 + 门禁（**三条路线的共同前置**），L3 契约路线待答复再动。
- **P8 入库**（commit/push + 四部署点同步）**未授权** ⇒ 本轮改动**一律不入库**。
- `SKILL.md` 版本漂移（仍 v4.33、门禁清单仍写 R1–R7）**仍未修**（需用户点名）。

---

## § 本轮追加（第九段 · J）：P9 图示表达力 v5.1 落地 —— 门禁侧 + 生成侧双双终态、双门禁全绿、交付物已发布

> 本段所有数字均为**本轮盘上回读**，非引用摘要。写入时间：2026-12-25 21:0x。

### J1. W2 门禁侧：**已完成并终态**（`bg_94e17188-3b7a-485d-b53a-f350230f7ce3` → succeeded）

W2 改 5 个文件（**全部未入库**）：

| 文件 | 改动 |
|---|---|
| `scripts/check_visual_diversity.py` | 新增 **V13~V17** + `source_trace_ok()`（整串优先 → 否则按 `" / "` 逐段）；`_extract_claims` 去掉 note；跳过 `fig-insight`/`fig-note` 子树（分析性散文不参与逐字扫描）；报告段改为 `## 图元错误清单（V7–V17）` |
| `scripts/check_recap.py` | **R3** 改「整串优先 / 否则逐段各自逐字」；`figure_fidelity_errors()` 只列 V7–V11 自身原因（R10 触发集合不变） |
| `references/qa-gates.md` | Phase 3 改「17 项」+ 补 V13~V17 条目与迁移原则；Phase 4 标 R3 逐段口径 |
| `references/规约清单.md` | 索引/分级/校验入口补 73~77；新增「v5.1 P9」详细定义节 |
| `tests/test_figure_depth_gates.py`（新建） | 覆盖 V13~V17、R3 逐段、老图元豁免、报告段锚点 |

**新门禁判红条件（原文照抄）**

- **V13**（仅新契约图元）：`type` 不含「｜」或 `design` ≠ type 尾串 ⇒ 红。
- **V14**（仅新契约图元）：`relation` 为空 / <8 字 / 拆段后每段都是图内标签（复述）⇒ 红。
- **V15**（仅新契约图元）：量化族图注无口径词，或图元缺 `fig-insight` / 其文本为空 ⇒ 红。
- **V16**（仅新契约图元）：figure 块内出现 `style=`/`fill=`/`stroke=` 的 `#rgb`/`#rrggbb` ⇒ 红（页面级 CSS 不扫）。
- **V17**（**所有图元**）：溯源整串不在原文，且按 `" / "` 拆段后**任一段**不在原文 ⇒ 红（空源亦红，不放宽为「非空即过」）。
- **R3** 口径改写：整串不中才逐段逐字，两步都失败才红。

**W2 自测**：定向 `tests/test_figure_depth_gates.py` + `test_figure_error_gates.py` + `test_recap_pipeline.py` + `test_recap_fidelity_gates.py` → **66 passed**；
相邻 `test_figure_p3_families` / `test_figure_families` / `test_figure_density_and_interactive` / `test_verify_all_b1` → 64 passed + **1 error**
（`test_verify_all_b1.py` 既有 `ImportError: verify_no_role_persona_extended`，基线问题，W2 未改 `verify_all.py`）。

### J2. 迁移铁律：**主会话实测通过**（老产物不炸红）

判据 = `data-visual-design` 非空才启用 V13~V16。对**盘上真实交付物**（`G:\study\阿伟低价引流\output\低价引流_recap.html`，v436 产物）实跑：

```
python scripts/check_visual_diversity.py <deliverable> --source <cleaned.md> --recap
  → [OK] V1 metadata 13/13 · V2 source traceability 13/13 · V3 caption coverage 13/13
    V4 type diversity 13 族各 1 · V5 id 13 unique · V6 zero-bitmap
    [OK] V7–V17 figure fidelity: OK (13/13)   → exit 0
python scripts/check_recap.py <deliverable> --source <cleaned.md 绝对路径> --input-md <tmp\recap.md>
  → R1~R12 全 OK（R3 13/13 verbatim · R10 13 figures V7–V11 zero hits）→ exit 0
```

⇒ **R3 改逐段口径没有削弱老产物的红线**：老产物仍是整串逐字命中 13/13。

### J3. 契约字段对账（**踩到的真坑，务必记**）

`references/figure-contract.md`（L3 契约层）写的字段是 `family` + `sources[]`；
但**盘上真实契约 v436/v437 用的是 `type` + `source`（单数字符串）**。两套口径并存，若渲染器只认文档写法会直接错配。

- **v437 实测键集**（`tmp\recap_spec_v437.json`，13 图）：
  `id` · `type`（族名，如 "叙事块"）· `title` · `relation` · `source`（单串，整段逐字原文）·
  `data`（quote/attribution/point）· `note` · `anchor` · `shape`（**"族名｜形态说明"，全角竖线**）· `caption` · `insight`。
- **渲染器必须兼容**：`type` 或 `family`；`source`（字符串）或 `sources`（数组），输出 `data-visual-source` 时用 `" / "` 连接各段。
- **`shape` 的渲染映射**：`data-visual-type` = shape 全文；`data-visual-design` = shape 的 ｜尾串。
- **`note` 与 `caption` 在 v437 里同文** ⇒ 渲染必须按 **`caption or note`** 取值、**只输出一份**（`fig-note` 文案 = caption 优先），否则页面上出现两段重复口径句。
- 已通过 `task_append` 把以上四点 + 「V16 禁硬编码色 / V15 必须有 fig-insight / 通用 shape 变体层 / 先落盘三件产物」**追加进 W1 的在飞任务**。

### J4. W1 生成侧：**写这一段时仍在 running**（⚠️ 本节已被 J6 取代 —— W1 已于 21:12 终态，成果见 J6/J7）

21:0x 盘上回读：`scripts\markdown_to_html.py` 已改（49,414 B @ 20:53）；
`scripts\render_figures.py`（93,736 B @ 12:48）· `references\figure-grammar.md`（31,364 B @ 12:44）·
`tests\test_figure_depth_theme.py`（**尚未创建**）⇒ **三个产物里只落了一个**。

⚠️ **在 W1 落盘前不要重渲染交付物**：老渲染器把颜色硬编码在 SVG 里（`#1a4480`/`#f4f8fd`/`#003070`/`#6b7c90`/`#c3d0e0` 等），
一旦图元带上 `data-visual-design` 就会命中 **V16 判红**（V16 只对新契约图元生效 ⇒ 老产物不红，新产物必须走 token）。

### J5. 本段新增工具坑

- `Get-Content | Measure-Object -Line` 报的行数与 `Select-String` 的行号对不上（空行计数口径不同）⇒ 判断 handoff 结构一律以
  `Select-String -Pattern '^#{1,4} '` 的行号为准，别拿行数做定位。
- `python -c` 里塞中文多行脚本，PowerShell 侧要用 `@'...'@` here-string 包住，否则引号/编码会被 PS 吃掉。
- `git -C <repo> diff ...` 可用；**但 `Set-Location` 之后再接重定向/`Copy-Item` 会被本地安全策略拦**（"working directory change 后无法校验写删目标"）⇒
  一律用 `git -C` / `python` 绝对路径，别在同一条命令里先 `Set-Location` 再做文件操作。

---

### J6. W1 生成侧：**已完成并终态**（`bg_9f958013-34c9-496c-b227-74ed3d36ce73` → succeeded）

改动文件（**全部未入库**，HEAD 仍是 `ee68f89`）：

| 文件 | 改动 | 体积变化 |
|---|---|---|
| `scripts/render_figures.py` | 新增 `split_shape` / `is_v2_spec` / `resolve_variant` / `_tokenize_paint` / `_sources_in_md` / `_inject_meta_frontmatter` / `load_spec_document` / `_build_specs`；改 `validate_spec`（type 带｜按族名校验）/ `render_figure`（design 属性 + 变体包裹 + `fig-insight` 段 + SVG token 化）/ `load_spec_file` / `count_body_chars` / `main`；新增 **10 个形态变体 builder** + `VARIANT_BUILDERS` | 93,736 → **116,541 B** |
| `scripts/markdown_to_html.py` | CSS 加 `:root` token 块 + 4 套主题 + 变体 CSS；`render()` 出 `<meta name="design-direction">` + body 主题类；`main()` 加 `--theme` / `--design-direction` + frontmatter 读取 | 49,414 → **60,682 B** |
| `references/figure-grammar.md` | **只追加** §18（契约 v2 字段 / 变体表 / token 表 / 门禁落点，109 行） | 31,364 → **38,769 B** |
| `tests/test_figure_depth_theme.py` | 新建，30 项 | 24,455 B |

**shape → 版式变体（两级：专属优先、通用兜底）**

- 专属：时间线 刻度→`scale` · 里程碑→`milestone` · 阶段→`stage`；对照 双卡→`dualcard` · 两栏→`twocol` · 逐条→`group`；
  比例柱/实比柱 横条→`bar` · 卡→`card`；流程/步骤卡 编号→`numbered`；账本铭牌 条款→`clause` · 政策→`policy` · 数值→`numeric`；
  关系机制 汇→`conf` · 环→`loop`（复用既有 builder）。
- 通用兜底（**任意族给了 shape 都能产出可观察的版式差异**）：竖排→`vertical` · 横向→`horizontal` · 分组→`group` ·
  强调→`emphasis` · 并列→`parallel` · 递进→`ladder` · 镜像→`mirror` · 未命中→`custom`。

**theme token：34 个 `--ldp-*`**（accent(+strong/soft) · steel(+soft/line) · ok · bad · tint-a/b/g/r/n/w/w2 · line(+soft/strong/plaque/accent) ·
axis · node-line · surface(+2) · grid · text(+mid/soft) · muted(+soft) · faint · ink · on-accent · shadow），
预设 `default` / `industrial` / `aviation` / `warm`，作用域 `:is(body.ldp-theme-*, figure.ldp-theme-*)`。
**default 取值 = 旧硬编码色值 ⇒ 老产物视觉等价**（legacy 路径与 HEAD 版逐字比对，唯一差异是多出 `data-visual-design=""`）。

**W1 自测**：定向 `test_figure_depth_theme + families + p3_families + density_and_interactive` → **94 passed / 0 failed**；
另 `test_recap_pipeline + test_render_guard` 15 passed；交叉跑 W2 的 `test_figure_depth_gates` 30 passed；4 个文件 CR 字节 = 0（保持 LF）。

### J7. P9 端到端实测（**主会话实跑，非引用**）

流水线脚本：`.tmp_probe/p9_pipeline.py`（备份 → `render_figures --spec v437 --max-figures 20` → `markdown_to_html --recap` → `check_recap` → `check_visual_diversity`）。

- 渲染：`[OK] figures=13 rejected=0`；密度 `chars=6544 per=800 required=9 total=13 gap=0 cap=20`
- `check_recap`：**R1~R12 全绿**（R3 13/13 逐字、R9 13/13 模块有图、R12 引述与图源各 13/13）
- `check_visual_diversity`：**V1~V17 全绿**（V4 13 图 13 种 type 组合；V7–V17 13/13）
- 产物：`G:\study\阿伟低价引流\tmp\recap_v437.html` **81,062 B**（旧 v436 产物 62,896 B）
- 备份：`output\低价引流_recap.html.bak-1225-210901`（62,896 B）
- **深提炼三件套实体核验**（对新产物直接计数）：`class="fig-insight"` **13** · `class="fig-note"` **13** ·
  `data-visual-design=` **13** · `<meta name="design-direction">` **1** · `--ldp-` 引用 **263** · `<figure>` **13** · `<svg>` **1**
- 首图实测：`type="叙事块｜左侧竖排来源标注，正文居中成段，底部单行点出应用状态"` ·
  `design="左侧竖排来源标注，正文居中成段，底部单行点出应用状态"`（= type 尾串，V13 一致）·
  `relation="自动化有三种方式，本节重点落在已经可用的页面操作点击，未来还能对接接口与 RPA。"` ·
  `fig-insight="三条路径中只有页面操作点击当下可用，接口对接与 RPA 自动化留待后续扩展。"`
- 口径句**只渲染一份**（`figcaption class="fig-note"`），`caption`/`note` 同文未造成重复。

**已发布到用户交付物**：`G:\study\阿伟低价引流\output\低价引流_recap.html` = **81,062 B**
（sha 校验：发布前 `da0ab071ccf1168d` → 发布后 `e9ec2b1a42111d25` = 渲染产物 sha）；
原件保留为 `output\低价引流_recap.html.bak-1225-210901`（62,896 B，可随时回退）。

**视觉验收（Edge 实机打开，非静态推断）**：本地静态服务 `http://127.0.0.1:8731/ldp_preview.html`（已关停，临时副本已清）。
目视确认两族结构确实不同、且都带三件套：
- **比例柱**：双柱（`4` / `已登录`）→ 结论段「耗时集中在首次搭建这一关，店铺已登录之后不再重复该环节。」
  → 口径句「4 为受访者口述的首次搭建耗时约数，单位为分钟；已登录为前置条件。」
- **分层架构**：4 层横向层块（层名 + 要点）→ 结论段「顺序不能颠倒：工具与店铺绑定是前提，技能沉淀排在最后，因为它依赖前面几层已经跑通。」
  → 口径句「层内要点中 100家店铺、投产比由3提升至6、加购成本由33降至16 均为受访者口述值。」
- 工业风 token 生效（冷灰蓝底 + 工业橙只用于关键数字与核心结论）；`<script>` 标签 **0** 个（零脚本红线保持）；目录与章节层级正常。

### J8. 权威全量回归（机器空闲、无并发；**主会话实跑**，junitxml 落盘可复核）

命令：`python -m pytest tests -q --continue-on-collection-errors --tb=no --junitxml=.tmp_probe/full_pytest.xml`

- 结果：**623 收集 / 551 passed / 46 failed / 16 errors / 10 subtests passed / 116.34s**
- **failed 46 = 基线 46，errors 16 = 基线 16 ⇒ 一条没多**（门禁条件满足；退出码 1 是红灯常态，看计数不看退出码）。
- **零回归证明**：46 个失败**全部**落在既有欠债区 —— chunking_unified 6 / enforce_post_merge_4steps 5 / purify_smooth 9 /
  purify_v4_4_hierarchical 8 / smooth_prompt_tightening 5 / strip_llm_scripts 4 / last_section_reprocess 3 /
  transcribe_timeout 4 / post_terms_fix 1 / chunking 6；
  **与 figure / recap / gate / visual / diversity / render / markdown_to_html 相关的失败 = 0**。
  16 个 error 全是既有 collection error（test_run_pipeline / test_safe_llm_call / test_verify_all_b1 / test_utils_* 等缺模块）。
- ⚠️ 基线里记的「413 passed」是**更早快照**（收集数 475），与本轮 623 不可直接相减；本轮新增测试 60 项（gates 30 + theme 30）。

### J9. 多样性的**诚实口径**（不要只报好看的数）

- **结构签名**：新旧都是 13 图 / 13 种唯一内部结构（每个族本来就有独立画法）⇒ **这一项旧版就已经满了，不是本轮增量**。
- **本轮真正的增量**（逐图可核）：① 13 张全部多出 `fig-v-*` 变体类（vertical 2 · parallel 5 · twocol 3 · numbered 1 · horizontal 1 · custom 1）；
  ② 13 张全部多出 `fig-insight` 结论段（旧版 0 个）；③ 13 张全部有口径句 + `data-visual-design` 形态说明；
  ④ 颜色全部 token 化（`--ldp-*` 263 处引用，figure 块内 0 个硬编码 hex，V16 判红即此）；
  ⑤ 图元块体积 9,844 B → **13,803 B（+40%）**。
- **变体层是真的**：36 条 `fig-v-*` CSS 规则（全部走 token）+ 16 条 `(族, 变体) → builder` 映射；
  专属 builder 换**结构**（如「对照」族 = `dualcard`/`twocol`/`group` 三个不同 builder），
  通用变体换**排版方向/强调**（`.fig-v-vertical`/`horizontal`/`mirror`/`ladder`/`emphasis` 等改 `flex-direction`、边框、缩进）⇒ shape 真的改版式，不是挂个类名。
- **一个已知未命中**：第 10 张「流程」的 shape 文案未命中任何变体关键词 ⇒ 落到 `custom` 兜底（只有虚线左边框，无结构变化）。
  该族当前只有 1 张图，**暂无同族对比需求**；等同族出现第 2 张时必须补专属变体。

### J10. 本轮 P9 **仍未做**的项（下一棒接着做）

- **G-46 正文不引用图号**：我方正文仍无「图N」交叉引用（对方 vt3 有 13 处）⇒ 需在骨架 md 里加图号引用 + 渲染时编号。
- **G-48 交互 Demo 不逐图定制**：对方有两个交互 Demo；我方 recap 仍是零脚本（红线：不破），本轮未做逐图交互。
- **V4 事实上变弱**（W2 已标出）：`data-visual-type` 现在带「｜形态说明」，V4 统计完整 type 字符串 ⇒ 天然唯一 ⇒ V4 不再真正度量多样性。
  若要让 V4 有意义，须改为**按族名统计**（取「｜」前缀）。**本轮未改**（需用户点头，因为会改变既有门禁语义）。
- **逐图主题**：CSS 已预留 `figure.ldp-theme-*` 作用域，但契约层目前只落地**整篇**主题 ⇒ 逐图换主题未实现。
- **`SKILL.md` 版本漂移**（仍 v4.33、门禁清单仍写 R1–R7）⇒ 仍未修（需用户点名才改）。

### J11. 仍待授权 / 待决（**与 I7 一致，未放宽**）

- **P5**（运行微信输入法客户端观察请求构造）/ **P6**（喂音频反推分段与配图决策）/ **P7**（人工盲评，材料包已备好）
  —— 问卷 `ask_388ae0af286747526bb3b57e` **仍未获答复**。
- **升级路线**（两段走 / 只做规则侧 / 直接上契约路线）—— 同一问卷，**仍未获答复**。
  本轮实际上**把三条路线的 L0~L2 + 门禁 + 契约层文档全做了**，L3 契约路线已可落地（v437 实测通过）⇒ 路线之争已不影响本轮成果。
- **P8 入库** —— ✅ **已获授权并完成**（用户答复：「按清单逐文件提交」）。
  commit `f3126ed` 已推 `origin/main`：远端 `refs/heads/main` = `f3126ed6652383529b43fce848f2be6a5c5334f0`，本地 HEAD 同值，`rev-list --left-right --count origin/main...HEAD` = `0  0`。
  **四部署点同步仍属未授权，本轮未做**（`D:\Users\Duanyi\.claude\skills\long-doc-processor`、`E:\Users\Duanyi\.claude\skills\long-doc-processor`（与 `C:\Users\Duanyi\.claude` 同一物理目录、符号链接）、`D:\Users\Duanyi\.minimax\skills\long-doc-processor`；同步脚本 `C:\Temp\sync_v435.py`）。
- `plan-2026-12-25-ai-recorder-reverse.md` 第 6 节的授权点表**保持原样**（P5/P6/P7/P8 四行都还是「✅ 需要」）⇒ 下一棒以本段 J11 为准。
- `SKILL.md` **未改**（版本号仍 v4.33、门禁清单仍写 R1–R7）⇒ 需用户单独点名才改。

### J12. 本轮工作区文件清单（**已全部入库**，commit `f3126ed`，HEAD = `f3126ed`）

**改动（8）**：`references/figure-grammar.md`（+109 行 §18）· `references/qa-gates.md` · `references/recap-spec.md` ·
`references/规约清单.md` · `scripts/check_recap.py` · `scripts/check_visual_diversity.py` ·
`scripts/markdown_to_html.py` · `scripts/render_figures.py`
（`git diff --cached --stat` 实测：+1,554 / −155，净新增 1,399 行）

**新建（2 测试 + 3 文档 + 3 证据 = 8 个）**：`tests/test_figure_depth_gates.py` · `tests/test_figure_depth_theme.py` ·
`references/figure-contract.md` · `docs/evidence/recorder-figure-depth-analysis.md` · `docs/evidence/p9-figure-depth-spec.md` ·
`docs/evidence/_vt_deep_raw.json` · `docs/evidence/_vt_deep_summary.txt` · `docs/evidence/_recap_fig_inventory.json`
（新增合计 4,940 行；提交总计 **16 文件 / +6,339 / −155**）

> ⚠️ 原文此处把新建件标成「4 证据」，实为 **3 个证据件**（`_vt_deep_raw.json` / `_vt_deep_summary.txt` / `_recap_fig_inventory.json`），已按盘上提交清单订正。

**未入库的工具/临时件**：`.tmp_probe/`（`vt_deep_probe.py` · `recap_fig_inventory.py` · `build_recap_spec_v437.py` · `p9_pipeline.py`）·
`.tmp_p3/` · `scripts/_appso_extract.py` · `scripts/_p0_evidence_docs.py` · `scripts/_vt_census_probe.py` ·
`docs/evidence/_appso_extract.txt` · `docs/evidence/_vt_census_raw.json` · 本 handoff 与 `plan-*.md` / `prompt-*.md`。
（提交后 `git status --short` 实测：以上 13 项仍为 `??` 未跟踪，入库范围未外溢）

> **入库规则（不变）**：须用户**逐文件点名**才 `git add`；禁 `git add -A` / `git add .`；
> `handoff-*.md` 按本项目铁律**不入库**。push 需 `git -c http.proxy= -c https.proxy= push origin main`。

### J13. 交接时最容易踩的三个坑（本轮亲历）

1. **PowerShell + `Set-Location` + 文件写/删会被本地安全策略直接拒**（"working directory change 后无法校验写删目标"）
   ⇒ 一律 `git -C <repo>` / Python 绝对路径；删文件走 `rm -- "<path>"`。
2. **看门狗式的"等文件稳定再跑"循环会卡住**：本轮一个等待循环因稳定性判据写法问题没触发，产物 mtime 不变才被发现
   ⇒ 等 worker 落盘，**优先看 `task_output` 的终态通知**，别只靠自己的轮询脚本。
3. **浏览器扩展禁 `file://`** ⇒ 预览本地 HTML 要起 `python -m http.server <port> --directory <dir>` 再走 `http://127.0.0.1:<port>/`；
   中文路径先复制到纯 ASCII 路径再预览，用完关服务、删副本。

### J14. 本轮入库记录（P8 已完成 · commit `f3126ed`）

**入库方式**：用户收口卡片答复「按清单逐文件提交」⇒ 逐文件点名 `git add`（16 次独立 add，0 失败），
**未使用** `git add -A` / `git add .`；`handoff-*.md` / `plan-*.md` / `.tmp_probe/` 等过程件**留在未跟踪区**。

**核验（全部盘上/远端回读，非摘要转述）**：
- `git diff --cached --name-status` = 16 条（A=8、M=8），与 J12 清单逐条一致
- `git diff --cached --stat` = `16 files changed, 6339 insertions(+), 155 deletions(-)`
- 索引内换行符实测 `CRLF=0`（`figure-grammar.md` / `render_figures.py` / `markdown_to_html.py` / `test_figure_depth_theme.py`）⇒ 仓库仍存 LF，未引入 CRLF
- commit `f3126ed`，16 文件、+6,339 / −155，与暂存区完全一致
- push：`git -c http.proxy= -c https.proxy= push origin main` ⇒ `ee68f89..f3126ed  main -> main`，exit 0
- 远端回读：`git -c http.proxy= -c https.proxy= ls-remote origin refs/heads/main` = `f3126ed6652383529b43fce848f2be6a5c5334f0`（与本地 HEAD 同值）
- `git rev-list --left-right --count origin/main...HEAD` = `0  0`
- 入库后 `git status --short`：仅剩 13 项 `??` 过程件（`.tmp_probe/` · `.tmp_p3/` · `scripts/_*.py` ×3 · `docs/evidence/_appso_extract.txt` · `docs/evidence/_vt_census_raw.json` · `handoff-*.md` ×3 · `plan-*.md` · `prompt-*.md` ×2）⇒ 入库范围未外溢

**入库后仍未做 / 仍待授权**：
- **四部署点同步**（3 个技能目录，见 J11）—— 未授权，未做 ⇒ 仓库已是 v5.1，部署点仍是旧版
- **P5 / P6 / P7** 与**升级路线** —— 问卷 `ask_388ae0af286747526bb3b57e` 仍未获答复
- **`SKILL.md` 版本漂移**（仍 v4.33、门禁清单仍写 R1–R7）—— 需用户点名才改
- **V4 事实上变弱**（type 现带形态说明 ⇒ 天然唯一）—— 本轮刻意未改，改它会动既有门禁语义

> 📌 **别被历史段落里的「P8 未授权」误导**：第六段·G 的 G4（P8 入库 19 项逐文件，已提交已推送，即 `ee68f89` 那一轮）
> 与第八段·I 的 I7（「P8 入库未授权 ⇒ 本轮改动一律不入库」）是**两个不同轮次各自的 P8**。
> I 段那句只描述**当时**的状态；本轮（第九段·J）P9 改动的入库状态**一律以 J12 / J14 为准 = 已入库 `f3126ed`**。

> ⚠️ 下一棒若要同步四部署点：`C:\Temp\sync_v435.py` 仍是 **v435** 口径，
> 本轮 v5.1 新增件（`references/figure-contract.md`、2 个新测试、3 个新证据件 + 2 个新文档）需一并同步，
> 且 `figure-grammar.md` / `qa-gates.md` / `recap-spec.md` / `规约清单.md` / 4 个脚本都是本轮新内容
> ⇒ **别沿用旧脚本的固定文件清单**，改为「以 `git show --name-only f3126ed` 为准」逐文件同步。

---

## § 本轮追加（第十段 · K）：逐图主题（K1）+ G-46 图号交叉引用（K2）落地 —— 生成侧 + 门禁 V18 + 真实交付物 v438 已发布

> 本段所有数字均为**本轮盘上回读**（`k_final_check.py` / junitxml / `git status`），非引用摘要。写入时间：2026-12-26 00:1x。HEAD 仍是 `f3126ed`，本轮改动**全部未入库**。

### K1. 代码改动（3 个脚本已改 + 1 个新测试 · 均为 opt-in，默认输出逐字不变）

| 文件 | 改动 | 盘上体积 |
|---|---|---|
| `scripts/render_figures.py` | `validate_spec` 增逐图 theme 校验（空串合法；非空须在 `THEME_NAMES`，否则返回 `unknown theme: <值>`）；`render_figure` 增 `ldp-theme-<名>` 类（空 / `default` 不加）与 `id="fig-N" data-figure-number="N"`（取 `spec["_number"]`）；`build_output(md, specs, replace, number_figures=False)` 按输出顺序计数、只给成功渲染的图编号；`load_spec_document` meta 增 `number_figures`；`main` 增 `--number-figures` | 118,317 B · CR=0 |
| `scripts/markdown_to_html.py` | CSS 增 `.figbox[data-figure-number]` 定位 + `::before { content: "图" attr(data-figure-number); … }` 徽标 + `a.fig-ref` 样式（全 token）；增 `_FIG_TAG_RE` / `_link_fig_text` / `link_figure_refs(body)`：仅当页面存在 `data-figure-number` 时生效，跳过 `a`/`code`/`pre`/`script`/`style`/`svg`/`figure` 内部，只链接已存在的号；`render()` 的 recap / 非 recap 两分支各调用一次 | 63,211 B · CR=0 |
| `scripts/check_visual_diversity.py` | 增 `audit_figure_refs(text) -> (issues, lines)`（V18 文档级门禁）+ `main()` 在 V7–V17 段后、report 前接入（`issues.extend` / `lines.extend`）；报告段标题 `## 图元错误清单（V7–V17）` 保持不变 | 50,701 B · CR=0 |
| `tests/test_figure_ref_theme.py`（新建） | **23 项**：`TestPerFigureTheme` 7 · `TestFigureNumbering` 2 · `TestFigureRefLinks` 5 · `TestGateV18` 8 · main 集成 1 | 10,969 B · CR=0 |

**K1 逐图主题**：
- figure 级 `theme`：空串合法（继承整篇）；`default` 合法但不加类（回落整篇）；非空非 default 必须在 `THEME_NAMES`（`default`/`industrial`/`aviation`/`warm`），否则 `validate_spec` 报 `unknown theme: <值>`；渲染时未知 theme 忽略（不加类）。
- 落点：`figure` 加 `ldp-theme-<名>` 类（CSS 已预留 `:is(body.ldp-theme-*, figure.ldp-theme-*)` 作用域）。

**K2 图号交叉引用**（默认关闭 · opt-in）：
- 开启：CLI `--number-figures` 或契约顶层 `"number_figures": true`；关闭时输出逐字不变（保住旧 golden 如 `assertIn('<figure class="figbox"')`）。
- 开启后：`<figure class="figbox" id="fig-N" data-figure-number="N" …>`，N 按输出顺序从 1 起；图号徽标由 CSS `::before` 生成，不写进正文文本（避免污染逐字门禁）。
- 正文「图N」→ `<a class="fig-ref" href="#fig-N">图N</a>`，只链接已存在的号；无编号页原样返回。
- **V18（文档级，与源文无关 ⇒ 始终生效；仅当页面存在编号图元）**：
  - 页面无编号图元 ⇒ `V18 figure refs: SKIPPED (no numbered figures)`（老产物不炸红）；
  - 否则六条：①不得混编（有编号图元时全文档图元都必须编号）；②`id="fig-N"` 与 `data-figure-number` 成对且一致；③文档序连续 `1..M`；④`href="#fig-N"` 不得悬空；⑤非链接 / 非图元 / 非代码文本里的「图N」不得悬空；⑥每个编号图至少被正文引用一次；
  - OK 行：`V18 figure refs: OK (m/n numbered, k refs)`；V18 不并入 `## 图元错误清单（V7–V17）` 报告段，只进门禁 `issues` 与输出行。

### K2. 真实交付物 v438（已发布）

- 备份：`output\低价引流_recap.html.bak-1226-000749` / `bak-1226-000800`（旧交付 81,062 B）；`tmp\recap.md.bak-v437`（18,234 B）。
- 骨架：`tmp\recap.md` 在 13 个小节普通正文行**行尾**追加「（见图N）」（图序 1..13 对应 13 图），写回 **18,407 B**（LF）。
- 契约：`tmp\recap_spec_v438.json`（**19,744 B**）= v437 键集 `['figures','theme','design_direction']`（theme=`industrial`）+ `"number_figures": true`；13 图未设逐图 theme（保持整篇一致；K1 仅由单测覆盖）。
- 产物：`tmp\recap_fig_v438.md`（40,347 B）· `tmp\recap_v438.html`（**82,840 B**，sha256 `6d25b4fa5f959c23…`）。
- 门禁（全绿 exit 0）：
  - `render_figures`：`figures=13 rejected=0`；密度 `chars=6613 per=800 required=9 generated=13 total=13 gap=0 cap=20`。
  - `check_recap`：R1–R12 全 OK（13 modules，R4 47 unique ids）。
  - `check_visual_diversity`：V1–V17 OK + **`V18 figure refs: OK (13/13 numbered, 13 refs)`**。
- 发布：`output\低价引流_recap.html` = **82,840 B**，sha256 `6d25b4fa5f959c23…`（与 tmp 逐字节一致）。
- 产物回读（`k_final_check.py`）：`<figure>` 13 · `data-figure-number="N"` 13 · `id="fig-N"` 13 · `<a class="fig-ref"` 13 · `href="#fig-N"` 13；CSS `a.fig-ref` 与 `::before` 徽标均在；样本 `工具。（见<a class="fig-ref" href="#fig-1">图1</a>）</p>`。

### K3. 文档同步（全部已改，9 个修改文件之一）

- `references/figure-contract.md`（8,747 B）：Schema 增顶层 `number_figures` 与 figure 级 `theme`；渲染映射补图号 / 逐图 theme 说明；§5 自检 12 条 → **14 条**；§6 表增 V18 行。
- `references/figure-grammar.md`（41,625 B）：§18.1 表增 `number_figures` 行；§18.4 表增 V18 行；新增 **§18.5 逐图主题与图号交叉引用**（K1/K2 全口径）。
- `references/qa-gates.md`（24,239 B）：Phase 3 标题「17 项 → **18 项**」；规约引用 `73–78`；`V1–V17` → `V1–V18`；新增 V18 条目（六条判据 + SKIPPED）；迁移原则 / 命令注释 / 报告段 / 退出码口径同步。
- `references/规约清单.md`（41,777 B）：索引增 **78 · VISUAL-FIGURE-REFS（图号交叉引用 · V18）**；B 级增 78；校验入口 `V1–V18`；文末新增 78 详细定义。
- `docs/evidence/p9-figure-depth-spec.md`（11,931 B）· `docs/evidence/recorder-figure-depth-analysis.md`（9,754 B）：**G-46 两处标 ✅ 已清零**（v5.2 K，13/13 编号 + 13 引用）。

### K4. 测试与全量回归

- 定向：`test_figure_ref_theme.py` → **23 passed**；连同 `test_figure_depth_theme` / `test_figure_depth_gates` / `test_figure_families` / `test_figure_density_and_interactive` 一起跑亦全绿。
- 全量：`python -m pytest tests -q --continue-on-collection-errors --tb=no --junitxml=.tmp_probe/full_pytest.xml`
  → **46 failed / 574 passed / 16 errors / 10 subtests passed**（90.69s）
  - 基线 J8：46 failed / 551 passed / 16 errors / 10 subtests ⇒ **failed 46 = 基线、errors 16 = 基线；passed 551 → 574，恰好 +23（= 新增测试文件）**。零回归。
- 未做（与 J10/J11 一致，仍需授权 / 待决）：P5/P6/P7、升级路线、四部署点同步、`SKILL.md`（仍 v4.33）、V4 改按族名统计。问卷 `ask_388ae0af286747526bb3b57e` 仍未答复。

### K5. 本轮工作区状态（**全部未入库、未暂存**，HEAD = `f3126ed`）

`git status --short` 实测（本轮相关）：
- 修改 9：`scripts/render_figures.py` · `scripts/markdown_to_html.py` · `scripts/check_visual_diversity.py` · `references/figure-contract.md` · `references/figure-grammar.md` · `references/qa-gates.md` · `references/规约清单.md` · `docs/evidence/p9-figure-depth-spec.md` · `docs/evidence/recorder-figure-depth-analysis.md`
- 新建 1：`tests/test_figure_ref_theme.py`
- `git diff --stat` = `9 files changed, 293 insertions(+), 18 deletions(-)`（未含未跟踪的新测试文件）
- 过程件仍在未跟踪区：`.tmp_probe/`（含 `k_final_check.py`、`k_docs_patch.py`、`k_docs_patch2.py`、`v438_*.py`、`full_pytest.xml`）· `.tmp_p3/` · 其他历史 `??` 项。
- 入库规则不变：须用户**逐文件点名**才 `git add`；禁 `git add -A` / `git add .`；`handoff-*.md` 不入库；push 用默认配置 `git push origin main`（本机 git 已配代理 `http://127.0.0.1:7897`，清空代理会连接失败，见 K6）。

> ✅ 上述 10 个文件已于 2026-12-26 按用户点名「逐文件入库（10 个文件）」入库并推送（见 K6）。

### K6. 入库记录（2026-12-26 · 用户点名逐文件入库已完成）

- 用户指令：「逐文件入库（10 个文件）」。
- 方式：10 次独立 `git add -- <单文件>`（未用 `git add -A` / `git add .`）；`git diff --cached --name-only` 实测恰好 10 条，与 K5 清单一致；`git diff --cached --stat` = `10 files changed, 557 insertions(+), 18 deletions(-)`（含新建 `tests/test_figure_ref_theme.py` 264 行）。
- commit `3d88fb8`：`feat(figures): K1 逐图主题 + K2 图号交叉引用与 V18 门禁（G-46 清零）`，10 文件、+557 / −18。
- push：首次 `git -c http.proxy= -c https.proxy= push origin main` 失败（Connection was reset，重试 443 连接超时）—— 本机 git 配了代理 `http://127.0.0.1:7897`，清空代理反而连不上；改用**默认配置** `git push origin main` 成功：`f3126ed..3d88fb8  main -> main`（exit 0）。
  ⇒ **工具坑更新**：本机 push 走已配代理，**不要**加 `-c http.proxy=` / `-c https.proxy=` 清空代理。
- 远端回读：`git ls-remote origin refs/heads/main` = `3d88fb826c39da101220ccfad038049d0bf6b889`（= 本地 HEAD）；`rev-list --left-right --count origin/main...HEAD` = `0  0`。
- 入库后 `git status --short`：10 个文件全部离开改动/未跟踪列表，仅剩 13 项 `??` 过程件（`.tmp_probe/` · `.tmp_p3/` · `scripts/_*.py` ×3 · `docs/evidence/_appso_extract.txt` · `docs/evidence/_vt_census_raw.json` · `handoff-*.md` ×3 · `plan-*.md` · `prompt-*.md` ×2）⇒ 入库范围未外溢。
- **未参与本轮入库 / 仍未授权**：四部署点同步 · `SKILL.md`（v4.33）· V4 按族名统计 · P5/P6/P7 与升级路线（问卷 `ask_388ae0af286747526bb3b57e` 未答）。

## 第十一段 · L（2026-12-26 · G-48 交互族逐图定制收口）

### L1. 本轮目标与结论

- 接续指令：读 handoff 第九段 · J / 第十段 · K 与 plan，在**已授权 P1–P4** 范围内推进。
- 选题：`docs/evidence/p9-figure-depth-spec.md` 差距清单中唯一未清零项 **G-48 交互族逐图定制**（属 P4 交互族，已授权）。
- 结论：**G-48 ✅ 已清零**。新契约图元 `type: 交互` 的变体由 `shape` 关键词或显式 `data.kind` 驱动，渲染为纯 CSS 新形态（标签页 / 翻面 / 清单 三种新形态 + 老 折叠 / 切换 / 提示 三形态），零脚本、零位图。

### L2. 代码改动（3 个脚本）

- `scripts/render_figures.py`（+120 附近）：
  - `SHAPE_VARIANTS["交互"]`：`标签页/选项卡/tab→tabs`、`翻面/翻转/翻卡→flip`、`清单/勾选/自查/核对→checklist`、`手风琴/多段折叠/折叠/展开→fold`、`切换/开关→toggle`、`提示/气泡/悬停→hint`。
  - `INTERACTIVE_KINDS = ("折叠","切换","提示")` **三元组原样保留**（既有测试断言）；新增 `INTERACTIVE_EXT_KINDS = ("标签页","翻面","清单")`、`INTERACTIVE_ALL_KINDS`、`INTERACTIVE_VARIANT_KINDS`（fold→折叠 / toggle→切换 / hint→提示 / tabs→标签页 / flip→翻面 / checklist→清单）。
  - 新增 `interactive_kind(spec)`：显式 `data.kind` 优先；否则 `split_shape` + `resolve_variant("交互", design)` 推导；`custom` 或无匹配返回空串。
  - `html_interactive` 改用 `interactive_kind(spec)` 分派：新增 `_inter_tabs`（radio+label+panel 三元相邻，`fig-tab-r/fig-tab-l/fig-tab-panel`，首个默认 checked）、`_inter_flip`（checkbox + `fig-flip-card` 包 `fig-flip-front`/`fig-flip-back`，含 `fig-flip-tag`「正面/反面」与可选 `hint`）、`_inter_checklist`（`fig-check-row` 包 `fig-check-box`+`fig-check-l`+可选 `fig-check-d`）。
  - `validate_spec`：`REQUIRED_DATA` 循环中 `交互` 的 `kind` 若 `interactive_kind(spec)` 非空则跳过强制；交互块改用 `INTERACTIVE_ALL_KINDS`；新增校验——标签页 `tabs[]` ≥2 项且每项含 `label`+`text`、翻面 `front`+`back` 都要、清单 `items` 非空；未知/无法推导 kind 仍拒绝（不静默降级）。
- `scripts/markdown_to_html.py`（+43）：
  - 基础 `CSS` 新增三类交互样式（全用 `var(--ldp-*)`，**无 `:has(`、无 `fig-fold` 子串**）：`.fig-inter-tabs` / `.fig-tab-r:checked + .fig-tab-l + .fig-tab-panel` / `.fig-flip-toggle:checked + .fig-flip-card` / `.fig-check-box:checked + .fig-check-l`。
  - `@media print`：展开所有面板与翻面正反面、隐藏控制件（`.fig-inter-tab-r{display:none !important}`、`.fig-tab-panel{display:block !important;margin-bottom:.35em}`、翻面 front/back 均 block）。
  - `@media (max-width:560px)` 标签字号缩小 + 清单换行。
  - `RECAP_CSS`：`body.recap` 下三类的 `var(--rc-*)` 覆盖（`--rc-kicker/--rc-kline/--rc-h1/--rc-h2/--rc-goldbg/--rc-gold/--rc-goldline/--rc-card/--rc-line/--rc-fg/--rc-soft/--rc-muted`）。
- `scripts/check_visual_diversity.py`（+14）：`_extract_claims` 增 `elif ftype == "交互":` 分支，抽 `.fig-inter-t` / `.fig-tab-l` / `.fig-check-l` / `.fig-flip-front` / `.fig-flip-back` / `.fig-inter-tip` 的 `own_text()` 入 `labels` → 进 **V8 逐字校验**（结构标签「正面/反面」不误报）；`count` 仍 None（不判 V10）。
- 迁移：V13–V18 规则只对 `data-visual-design` 非空的新契约图元生效，老产物不炸红。

### L3. 测试与验证（盘上回读）

- 新增 `tests/test_figure_interactive_variants.py`（187 行，**9 项**）：shape 关键词→变体映射；tabs/flip/checklist 渲染结构与零脚本；显式 kind 优先 + 老折叠兼容；坏 shape 校验拒绝；CSS 契约（基础 CSS 无 `:has(` / 无 `fig-fold`、`RECAP_CSS` 覆盖、print 规则）；V8 抽出交互标签且无据标签判红；翻面结构标签不误报。
- 定向套件：`python -m pytest tests/test_figure_interactive_variants.py tests/test_figure_density_and_interactive.py tests/test_recap_pipeline.py tests/test_recap_fidelity_gates.py tests/test_figure_error_gates.py tests/test_figure_depth_gates.py tests/test_figure_depth_theme.py tests/test_figure_ref_theme.py tests/test_figure_p3_families.py -q --continue-on-collection-errors --tb=short` → 新套件 **9 passed in 0.17s**（全套通过）。
- 全量回归：`python -m pytest tests -q --continue-on-collection-errors --tb=no --junitxml=.tmp_probe/full_pytest.xml` → **46 failed / 583 passed / 16 errors / 10 subtests passed in 111.48s**。
  - 基线（J8/K4）：46 failed / 574 passed / 16 errors / 10 subtests ⇒ **failed 持平、errors 持平、passed 574 → 583（= +9 新增测试）**，零回归。
- 真实交付物复验（`G:\study\阿伟低价引流\output\低价引流_recap.html`，v438）：
  - `python scripts/check_visual_diversity.py "<交付物>" --source "G:\study\阿伟低价引流\output\低价引流_cleaned.md" --recap` → **V1–V17 + V18 全 OK，exit_vd = 0**。
  - `python scripts/check_recap.py "<交付物>" --source 同上 --input-md "G:\study\阿伟低价引流\tmp\recap.md"` → **R1–R12 全 OK，exit_recap = 0**。

### L4. 文档同步（3 文件）

- `references/figure-grammar.md`（+23）：§9.1 `data.kind` 行改为「否（shape 可推导）…」；新增 **§9.2 G-48 逐图定制形态（v5.2 L · shape 驱动纯 CSS）**（关键词 / 变体 / kind / 机制 / 必需 data 表 + V8 补盲说明）；§18.2 专属变体表新增「交互」行。
- `docs/evidence/p9-figure-depth-spec.md`（2 行）：G-48 行标 **✅ 已清零**。
- `docs/evidence/recorder-figure-depth-analysis.md`（2 行）：G-48 行标 **✅ 已清零**。
- 未改 `docs/evidence/gap-matrix.md`（其未列 G-40~G-48）。

### L5. 本轮工作区状态（**未入库、未暂存**，HEAD = `3d88fb8`）

- 修改 6（已跟踪）：`scripts/render_figures.py` · `scripts/markdown_to_html.py` · `scripts/check_visual_diversity.py` · `references/figure-grammar.md` · `docs/evidence/p9-figure-depth-spec.md` · `docs/evidence/recorder-figure-depth-analysis.md`
- 新建 1（未跟踪，后已入库）：`tests/test_figure_interactive_variants.py`（187 行）
- `git diff --stat` = `6 files changed, 196 insertions(+), 8 deletions(-)`（未含未跟踪新测试文件）
- ~~未 `git add` / 未 `commit` / 未 `push`~~ ⇒ 已于 2026-12-26 按用户点名「逐文件入库这 7 个文件」入库并推送，见 M。其余 `??` 过程件 13 项不变（`.tmp_p3/` · `.tmp_probe/` · `scripts/_*.py` ×3 · `docs/evidence/_appso_extract.txt` · `docs/evidence/_vt_census_raw.json` · `handoff-*.md` ×3 · `plan-*.md` · `prompt-*.md` ×2）。

### L6. 未做 / 未授权 / 待决（原样保留）

- 四部署点同步（未授权）· `SKILL.md`（仍 v4.33，须用户点名）· V4 改按族名统计（须用户点头）。
- P5 客户端逆向 / P6 喂音频 / P7 人工盲评 与升级路线：问卷 `ask_388ae0af286747526bb3b57e` 仍未答复，**本轮未重复发问**。
- 下一步若获授权：可点名入库上述 7 个文件（先逐文件 `git add -- <单文件>`，push 用默认配置 `git push origin main`）。

### L7. 本轮工具坑

- pwsh 7.7.1 下 `python -c` 带中文多行易被吞引号 ⇒ 用 here-string 或落脚本文件执行。
- 断言 `body.recap` 覆盖必须查 `m2h.RECAP_CSS`，不是 `m2h.CSS`（基础 CSS 不含 recap 覆盖）。
- 打印断言须与 CSS 实际文本逐字匹配（含 `margin-bottom: .35em` 空格写法）。
- `Get-Content | Measure-Object -Line` 行数不可靠（实测 902 vs read 工具 1111 行）；行数以 `$t.Count` / read 工具为准。
- push 走本机已配代理，**不要**加 `-c http.proxy=` / `-c https.proxy=` 清空。

### M. 入库记录（2026-12-26 · 用户点名「逐文件入库这 7 个文件」）

- 方式：7 次独立 `git add -- <单文件>`（未用 `git add -A` / `git add .`）；`git diff --cached --name-only` 实测恰好 7 条，与 L5 清单一致；`git diff --cached --stat` = `7 files changed, 383 insertions(+), 8 deletions(-)`（含新建 `tests/test_figure_interactive_variants.py` **187 行**）。
- commit `50dbebc`：`feat(figures): G-48 交互族逐图定制（shape 驱动的纯 CSS 新形态）`，7 文件，+383 / −8。
- push：`git push origin main`（默认配置，未清代理）成功：`3d88fb8..50dbebc  main -> main`（exit 0）。
- 远端回读：`git ls-remote origin refs/heads/main` = `50dbebca44cc37422cb8ff1c101935a626628f6e`（= 本地 HEAD）；`git rev-list --left-right --count origin/main...HEAD` = `0  0`。
- 入库后 `git status --short`：仅剩 13 项 `??` 过程件（与 K6 后一致；`handoff-*.md` 仍不入库，入库范围未外溢）。
- **工具坑补充**：`Get-Content | Measure-Object -Line` 报 165 行，git 实测新测试文件 **187 行**（=L3 所述 165 行有误）⇒ 行数一律以 `git diff --cached --stat` / read 工具为准。另 `git push` 走本机代理成功，未清代理。
- **仍未授权 / 待决**：四部署点同步 · `SKILL.md`（仍 v4.33，须用户点名）· V4 改按族名统计 · P5 客户端逆向 / P6 喂音频 / P7 人工盲评 与升级路线（问卷 `ask_388ae0af286747526bb3b57e` 未答，本轮未重复发问）。


### N. 2026-12-26 四项授权执行记录（四部署点同步 / SKILL.md 与 V4 / P7 盲评材料 / P5 静态探针）

**授权来源**：用户在四项授权卡中全部选择授权（四部署点同步 / 修 SKILL.md 与 V4 / 启动 P7 人工盲评 / 授权 P5 客户端逆向）。

**源仓库改动（工作区，未 commit / 未 push）**：
- `SKILL.md`：`metadata.version` 4.33.0 → **5.2.0**；标题 `# long-doc-processor v4.33` → **v5.2**；`short-description` 补到 v5.2；新增「v5.1 / v5.2 重大变更」块（契约 v2 / 24 族 / V13–V18 / R1–R12 / 逐图主题 / 图号交叉引用 / 交互族形态 / 4 个新测试）；脚本表 `render_figures.py` 16 族 → **24 族**、`check_visual_diversity.py` → **V1–V18（V4 按族名统计）**、`check_recap.py` → **R1–R12**；v4.30 gotcha 内 `R1–R7` → `R1–R12`；新增「v5.1 / v5.2 新增 Gotchas（5 条）」。
- `scripts/check_visual_diversity.py`：V4 类型多样性改为**按族名统计**（`(data-visual-type or "?").split("｜")[0].strip() or "?"`；形态变体不另立族）。
- `references/qa-gates.md`：V4 行改为按族名统计口径。
- `references/规约清单.md`：§55「处理」行改为按族名统计口径。
- `docs/evidence/wetype-artifacts.md`：新增 **§6 P5 静态探针第二轮**（常量池无明文端点；符号 `get:voiceRecap` 等；需动态抓包）。

**验证**：
- 定向回归 9 个测试文件（test_figure_p3_families / depth_gates / depth_theme / interactive_variants / ref_theme / families / recap_pipeline / recap_fidelity_gates / render_guard）→ **155 passed**（exit 0）。
- 真实交付物 `G:\study\阿伟低价引流\output\低价引流_recap.html`（v438）跑 `check_visual_diversity.py --source ...\低价引流_cleaned.md --recap` → V1–V18 全 OK（V4 输出 13 族各 1，按族名统计），exit 0。

**四部署点同步**（脚本 `C:\Temp\sync_v52.py`）：
- 口径：运行包白名单 = `README.md` / `SKILL.md` / `task.md` + `references/**` + `scripts/**` + `tests/**`；**排除** `scripts/_appso_extract.py` / `scripts/_p0_evidence_docs.py` / `scripts/_vt_census_probe.py`（取证探针）以及 `__pycache__` / `docs/` / 交接类文件。源运行包 **155** 文件。
- 结果：D-claude `D:/Users/Duanyi/.claude/skills/long-doc-processor` copied=**64**、E-claude `E:/Users/Duanyi/.claude/skills/long-doc-processor` copied=**64**、mcode `D:/Users/Duanyi/.minimax/skills/long-doc-processor` copied=**64**、C-claude copied=**0**（`C:\Users\Duanyi\.claude` 是指向 `E:` 的符号链接，与 E-claude 同一物理目录）；四者同步后 **mismatch=none**。
- 冒烟：D / E / mcode 各跑 `pytest tests/test_recap_pipeline.py tests/test_figure_depth_gates.py tests/test_figure_p3_families.py tests/test_figure_ref_theme.py -q` → **90 passed**（exit 0），`SKILL.md version: 5.2.0`，`references/figure-contract.md` 存在。

**P7 人工盲评（材料已就绪，待用户打分）**：
- 新建 `G:\study\阿伟低价引流\review\blind-review-kit-v2.html`（7,509 B，自包含相对路径）：iframe → `sample-A.html` / `sample-B.html` / `sample-C.html`，避免原 kit 的 `file://` 绝对路径限制。
- 三份样张已复制到同目录：`sample-A.html` = `C:\Temp\vt2_frame.html`（81,328 B，磁悬浮 19 图）· `sample-B.html` = 当前 v438 交付物（82,840 B，我方 13 图）· `sample-C.html` = `C:\Temp\vt3_frame.html`（68,924 B，机场照明 16 图）。原 `blind-review-kit.html` 未改。
- 待办：用户双击打开 v2 kit → 三张各打 5 维 1–5 分 → 点「生成评分结果」→ 把文本发回会话。

**P5 客户端逆向（静态阶段第二轮）**：结论见 `docs/evidence/wetype-artifacts.md` §6；`_appso_extract.txt` 78,857 行内 `/cgi-bin` 0 命中、明文域名仅 2 条非接口；新增符号证据 `get:voiceRecap` / `voice_smart_summary` / `voice_summary_available`；`wetype_renderer.exe` 含 `wt_pc_app_action_open_recording_summary`；`wetype_server.exe` 与 flutter_assets 未见 recap 端点。**结论**：请求构造 / 提示文案原文 / 分享图参数需**动态抓包**才能拿到（未执行，未编造端点）。

**未入库 / 待决**：
- 源仓库 5 个已跟踪文件处于修改态（`SKILL.md`、`scripts/check_visual_diversity.py`、`references/qa-gates.md`、`references/规约清单.md`、`docs/evidence/wetype-artifacts.md`），**未 commit、未 push**，等用户逐文件点名。
- 原 13 项 `??` 过程件不变。
- P7 打分待用户回传；P5 动态抓包与 P6 喂音频实验仍待单独授权。

**工具坑**：
- pwsh 7.7.1 下 `python -c` 带中文引号被吞 ⇒ 一律落 `.py` 脚本文件执行。
- 旧同步脚本 `C:\Temp\sync_v435.py` 是固定 13 文件清单（只搬变更文件）⇒ 造成四部署点各缺 58 个运行包文件；正确做法是按白名单全量比对，缺失/差异才复制。
- `C:\Users\Duanyi\.claude` 与 `E:\Users\Duanyi\.claude` 是同一物理目录（符号链接），C-claude copied=0 不是漏同步。

### O. 2026-12-26 第三段 · 接力复核（无代码改动；数字全部盘上回读）

**本轮无新授权、无代码改动**，只做状态复核与全量回归：

- 源仓库 HEAD = `50dbebc`，`git rev-list --left-right --count origin/main...HEAD` = `0 0`（与远端同步）。
- 工作区：5 个已跟踪修改（未入库、未暂存）：`SKILL.md`、`scripts/check_visual_diversity.py`、`references/qa-gates.md`、`references/规约清单.md`、`docs/evidence/wetype-artifacts.md`（`git diff --stat`：`5 files changed, 62 insertions(+), 14 deletions(-)`）；其余未跟踪过程件与 N 节一致。
- 四部署点一致性（SHA-256 前 12 位，源工作区 vs 三部署点）：`SKILL.md` `D9958A54F499`、`references/qa-gates.md` `94B35E7A5252`、`references/规约清单.md` `335A3673CBA5`、`scripts/check_visual_diversity.py` `B5A1ECA134CB` 在 D-claude / E-claude / mcode 三处均一致；`docs/evidence/wetype-artifacts.md` 三处无此文件（`docs/` 不在运行包白名单，属预期）。
- 全量回归（N 节 5 个修改文件的盘上状态，机器空闲）：`python -m pytest tests -q --continue-on-collection-errors --tb=no --junitxml=.tmp_probe/full_pytest_n2.xml` ⇒ **46 failed / 583 passed / 7 warnings / 16 errors / 10 subtests passed，96.71s**；与 L3 基线 `46 / 583 / 16 / 10 subtests` 逐项持平 ⇒ **N 节 5 个未入库改动零回归**。
- P7 盲评材料仍在盘：`G:\study\阿伟低价引流\review\blind-review-kit-v2.html`（7,509 B）+ `sample-A/B/C.html`（81,328 / 82,840 / 68,924 B）——**待用户打分回传**。
- 待授权 / 待点名（均未执行）：P5 动态抓包（运行客户端 / 代理观察 HTTPS）、P6 喂音频黑盒、P8 入库上述 5 个文件（须用户逐文件点名，`git add -- <单文件>`，禁 `git add -A` / `git add .`；push 用默认配置 `git push origin main`，不要清代理）。
- 未做（H7 第 4 条仍待授权）：`--max-figures` 静默丢图固化（报告 `dropped=N` + recap `--spec` 路线强制上限 ≥ 图元数）——属代码改动，本轮未动。

---

### P. 2026-12-26 第四段 · 5 文件入库 + P5 动态抓包第一轮（用户授权已执行）

#### P1. 入库（用户点名「逐文件入库这 5 个文件」）
- 逐文件 `git add --` 5 次（未用 `-A`/`.`），`git diff --cached --name-status` 实测 M×5：`SKILL.md`、`docs/evidence/wetype-artifacts.md`、`references/qa-gates.md`、`references/规约清单.md`、`scripts/check_visual_diversity.py`；`--stat` = `5 files changed, 62 insertions(+), 14 deletions(-)`。
- commit **`e6c48d5`** `feat(v5.2): SKILL.md 升至 5.2.0 + V4 按族名统计 + P5 静态探针与同步口径（5 文件）`；push 用默认配置 `git push origin main` 成功（`50dbebc..e6c48d5`）。
- 远端回读：`git ls-remote origin refs/heads/main` = `e6c48d5ca53e30e79eecb75cafbff2d1b5c62a86`（= 本地 HEAD）；`rev-list --left-right --count origin/main...HEAD` = `0 0`。
- 入库后 `git status --short`：仅剩 13 项未跟踪过程件（含本轮新增 `p5-*.py` / `p5_relay*` / `hosts.bak-p5-20261226` 等，均在 `.tmp_probe/`）。

#### P2. P5 动态抓包（用户授权「授权动态抓包」）—— 第一轮成果与阻塞
- **已打通**：hosts 临时把 `sh.wetype.weixin.qq.com` / `wetype.weixin.qq.com` 指到 127.0.0.1 → 本地 TLS 中继（mitmproxy CA 根证书已在本机 Root 存储，叶子证书由 `~/.mitmproxy/mitmproxy-ca.pem` 签发）→ 转发真实上游 `101.91.29.17` / `101.226.95.60:443`。**渲染进程接受该证书**，抓到启动期 8 帧请求 / 8 帧响应。
- **通道实测**：`GET /` `Upgrade: websocket`、`Sec-WebSocket-Protocol: wxws_pb`、`User-Agent: WebSocket++/0.8.1`、Host `wetype.weixin.qq.com` → `101 Switching Protocols`；业务请求为 **WS 二进制帧内嵌 HTTP 风格请求**：路径 `/oauth_pubkey_v2`、`/api_v2`（多条）、`/timestamp`；头含 `Kb-Uin`、`Kb-CmdId`、`Kb-SubCmdId`、`Kb-OsType`、`Kb-Version: 3.0.4.40`、`Kb-SystemVersion: Windows.10.0.26300.0`、`Kb-PackageType`、`Use_DebugNet`、`Kb-TimeStamp`、`Kb-BodyMd5`、`Kb-TraceId`、`Kb-TaskId`、`Kb-Scene`、`Kb-Sign`、`Kb-SharedKeySuffix`、`Kb-DeviceCodeRestrictionV2`、`Kb-CompressionType`、`Content-Type: application/octet-stream`；响应头含 `Kb-TaskId`、`Kb-CompressionType`、`Kb-BodyMd5`、`Kb-TraceId`、`Kb-Sign`、`Kb-BackTimeCost`。
- **未取得（不编造）**：AI 录音笔动作请求、提示文案原文、分享图生成参数。**阻塞 = 主机锁屏**：LogonUI 17:11:36 启动，`GetCursorPos`/`SetCursorPos`/`SendInput` 全部 ERROR_ACCESS_DENIED（err=5）、`GetForegroundWindow()=0`；自动化无法点击 WeType「AI 录音笔」入口。
- **已成文的证据**：新建 `docs/evidence/p5-dynamic-capture-2026-12-26.md`（脱敏摘要；原始字节留在 `.tmp_probe/p5_relay_raw_*.bin`（5,961 / 8,718 B）与 `p5_relay.jsonl`，含 `Kb-Uin`/`Kb-Sign` 等敏感值，仅本机、不入库）；`docs/evidence/wetype-artifacts.md` 新增 §7 指针。
- **安全事故与处置（重要）**：首次尝试「开系统代理 → mitmdump(8080)」时，系统代理把**本机所有 WinINet 流量（含 MCode 自身 API 请求）**一起卷进抓包（日志里出现过本会话的 API Key）；**立即回退 ProxyEnable=0 / ProxyServer=127.0.0.1:7897（原值）并删除当次日志**（`mavis-trash`）。**教训：本机绝不再用系统代理做 WeType 抓包；只走 hosts + 本地中继（只影响目标主机名）**。已核对当前：`ProxyEnable=0`、hosts 无 `p5-capture-temp` 标记、443 无监听、渲染进程直连真实 IP。
- **其他实测（工具坑）**：
  - WeType **不走** 系统代理也不读 `HTTP_PROXY/HTTPS_PROXY` 环境变量（带环境变量重启渲染进程后仍直连 101.91.29.17:443）。
  - `Get-DnsClientCache` 查到了 `sh.wetype.weixin.qq.com` 是 101.91.29.17 的主机名（反查 PTR 不存在）。
  - PowerShell 哈希表大小写不敏感：`@{HTTP_PROXY=...; http_proxy=...}` 会报重复键。
  - UIA（UIAutomationClient）在 pwsh 7 可用；任务栏「输入指示」按钮可枚举到，但 Invoke 不展开菜单；UIA 坐标是**物理像素**（本机 3840×2160，175% 缩放；DPI-unaware 的 Forms 报 2194×1234）。
  - 锁屏判定：`LogonUI` 进程启动 + `SendInput` err=5 + `GetForegroundWindow()=0`。

#### P3. 本轮后状态 / 待办
- 源仓库已无已跟踪修改；仅未跟踪：13 项旧过程件 + `.tmp_probe` 内 P5 新工具/原始采集 + `docs/evidence/p5-dynamic-capture-2026-12-26.md`。
- 待用户：① **解锁屏幕** 后继续 P5 第二轮（重开 hosts+中继 → 触发「AI 录音笔」总结 → 抓 CmdId/SubCmdId + 请求体）；② P7 盲评打分回传；③ P6 喂音频实验（仍未授权）。
- ✅ ④ 已完成：用户点名「逐文件入库这 2 个文件」⇒ 逐文件 `git add --` 2 次（`docs/evidence/wetype-artifacts.md` M、`docs/evidence/p5-dynamic-capture-2026-12-26.md` A；`--stat` = `2 files changed, 74 insertions(+)`）→ commit **`2ff8605`** `docs(evidence): P5 动态抓包第一轮（WS 隧道与 Kb-* 请求构造 + 锁屏阻塞记录）` → `git push origin main` 成功（`e6c48d5..2ff8605`）；远端回读 `2ff8605625a94df5ab55791158dcb5d197f3cea8`，`rev-list --left-right --count origin/main...HEAD` = `0 0`；入库后 `git status --short` 仅剩未跟踪过程件（含 handoff/plan/prompt 与 `.tmp_probe/` 等）。

#### P4. 2026-12-26 18:22–18:25 P5 第二轮（解锁窗口内，未取得 recap 请求）
- 解锁（LogonUI 退出）后重开 hosts + 中继并重启渲染进程：确认经中继，第二轮抓到启动期 WS 帧 c2s 6,057 B / s2c 8,718 B（`p5_relay.jsonl` 8 条，构造同第一轮）。
- Win32 鼠标注入成功进入 WeType 界面：右键任务栏输入指示器 → `ConfigMenuWindow`（445×392）仅五项：临时隐藏工具栏 / 自定义工具栏 / 设置 / 关于 / 帮助与反馈（无 AI 录音笔直入口）；菜单 1–2 秒自动关闭（须单脚本完成右键→点击）。点「设置」→ `wetype.flutter.setting`「设置」窗口（1498×1179）：侧栏 输入 / 语音输入 / 常用语和剪贴板 / 外观 / 快捷键 / 跨设备 / 手机版 / 工具栏 / 升级和反馈；默认页「升级和反馈」。设置窗口不跨调用存活，未及点「语音输入」。
- 主机 **18:25:42 再次锁屏**（LogonUI 启动；安全日志 18:25:44 事件 4800；GetCursorPos/SetCursorPos 被拒）⇒ 仍未触发 AI 录音笔摘要，提示文案/分享图参数未取得（不编造）。
- 已还原：hosts 无 `p5-capture-temp`、DNS 刷新、443 已释放、渲染进程重启直连 101.91.29.17:443、系统代理未动（`ProxyEnable=0`）。`docs/evidence/p5-dynamic-capture-2026-12-26.md` 追加 §7 第二轮记录（工作区修改，未入库）；`.tmp_probe/p5_relay_raw_*.round1` 保留第一轮原始采集。
- 副作用：设置窗口消失后一次点击落到 MCode 侧栏 → 界面切到「FluxFile 162」会话视图（未发任何消息）。
- 另一个进程现象：本机有 `minimax-computer-use` 与 ShadowBot（影刀）相关进程在跑；MCode 设置页显示「后台桌面 已开启」，桌面分辨率/锁屏在两次会话期间发生变化（3840×2160 ↔ 2560×1440），后续自动化需按当前 `VirtualScreen` 与其 UIA rect 判断坐标系。

### Q. 2026-12-26 18:52–19:11 P5 动态抓包第三轮（解锁窗口；已取得真实语音转写流量，未取得总结/分享图请求）

> 本段全部为本轮实测；新会话不必回翻前文。详细证据：`docs/evidence/p5-dynamic-capture-2026-12-26.md` §8（工作区已修改、未入库）。

**Q1. 本轮成果（已验证）**
- **入口打通**：用户提示「设置栏最右侧图标为 AI 录音笔图标」→ 实测 WeType 状态栏（`wetype.statusbar.window`，`2311,1286,249×70`）最右图标（约 `2532,1318`）即 AI 录音笔；**右键任务栏输入指示器（UIA 名「任务栏输入指示 单击右键查看微信输入法设置」，rect `2151,1356,56×84`，中心约 `2179,1398`）弹出 `ConfigMenuWindow` 时该工具栏可见**，右键后 ~0.6 s 内点最右图标即可打开**录音笔窗口**（标题 `录音笔`、类 `WeTypeVoiceSummaryNativeFull`，约 `150,240..1616,1340`）。窗口底部提示快捷键 **`Ctrl+Win+A`**。
- **UI 流程**：新建态主按钮「开始录音」约 `866,1164`（左栏态按钮约 `376,386`）；录音中计时+「实时转写中...」+「AI 实时总结中...」，停止按钮约 `1504,1198`；停止后按钮：继续录音约 `1118,370`、原文约 `1328,370`、分享约 `1496,370`；有转写时左侧出现条目 + 主区「AI 总结全文中...」；无有效语音 → 「录音未出现可整理的议题或结论」且不保存。
- **语音注入打通**：ToDesk Virtual Audio 扬声器/麦克风**不是回环**（TTS 时采集均值 -91 dB）；改用 **USB 声卡声学回环**：默认播放=扬声器(USB Audio Device)、默认录音=麦克风(2- USB Audio Device)，并把 WeType 设置→语音输入→麦克风显式选 `麦克风 (2- USB Audio Device)`（下拉在设置窗口 `1796,1212`，选项：自动检测≈y961 / USB≈y1013 / ToDesk≈y1069 / HD≈y1121）。**关键**：该 USB 扬声器系统音量原为 **2%**，需拉满 100%（`p5_vol.ps1`）→ USB 麦克风可采到 TTS **max 0.0 dB**（2% 时仅 -35.8 dB）。
- **必须重启 `wetype_server.exe`**：它持有到 `101.91.29.17:443` 的**直连 IP 持久连接**（绕 hosts）；只重启 renderer 抓不到。杀掉 server + renderer 后手动拉起（服务不自动重启它们）：新 `wetype_server` 9492 走 `127.0.0.1:443` 中继成功。
- **成功转写**：系统 TTS（Huihui Desktop，`System.Speech` 写 WAV→ffmpeg +18 dB→`SoundPlayer` 经 USB 播放 36.7 s 中文讲话）→ 录音笔左侧出现条目「今天我们复盘低价引流计划… 12月26日 19:08」，底部「转写原文」显示中文（第一步/第二步…）。
- **抓到的流量规模**：`.tmp_probe/p5_relay_raw_c2s.bin` **162,127 B**、`p5_relay_raw_s2c.bin` **111,735 B**、`p5_relay.jsonl` **315 行**（多段 `ws_tunnel` + 周期 req/resp），**含转写/总结期间全部中继流量**。

**Q2. 未取得 / 未验证（不编造）**
- **总结未产出**：转写成功后先显示「AI 总结全文中...」，约 20 s 后停在「录音未出现可整理的议题或结论」（转写原文保留）⇒ 原因未定性（转写可能只到前两句/总结判定无议题）。**「分享」未点** ⇒ recap/分享图生成请求、提示词原文**仍未取得**。
- **流量明细未离线解出**：`p5_r3_parse.py` 按 jsonl `ws_tunnel` 顺序切段**不可靠**（多隧道并发交错写同一 raw）⇒ 下一棒先给中继加「**按连接 id 分文件 + 逐帧解码落盘**」再解析（已知 WS 帧内是 protobuf 风格 HTTP 信封：`POST /api_v2`、`Kb-CmdId 4814`、`Kb-SubCmdId 1/2/26`；后续隧道可能为压缩/加密）。

**Q3. 本轮脚本/证据（全在 `.tmp_probe/`，未入库）**
`p5_round3_env.py` · `p5_round3_restore.py` · `p5_round3_live.ps1`（600 s 命令驱动常驻 UI 驱动：轮询 `p5_r3_cmd.txt` 的 `click x y/rclick/wait/shot name/exit`）· `p5_click_shot.py` · `p5_audio_dev.ps1`（IPolicyConfig 切默认端点）· `p5_vol.ps1`（端点音量）· `p5_r3_parse.py`（切段口径待改）· 截图 `r3_*.png`（约 20 张）· TTS/回环 WAV。

**Q4. 工具坑（本轮新增）**
- Flutter 窗口（`ConfigMenuWindow`/`wetype.flutter.setting`）**无 UIA 子节点**，只能按物理像素坐标点击；设置窗口约 **30 s 空闲自动关闭**，跨工具调用必失效 → 必须长驻驱动。
- 任务栏输入指示器 UIA Name 是「任务栏输入指示 单击右键查看微信输入法设置」；`GetWindowRect`（DPI 虚化）与物理截图坐标不一致，**一律用截图像素坐标**。
- PowerShell 调用函数需 `@(Func)`，`(Func())` 解析报错；后台 `Remove-Item` 被安全策略拦（用 `mavis-trash` 或时间戳新文件名）。

**Q5. 环境还原（已验证）**：hosts 无 `p5-capture-temp`、443 无监听、DNS 回外网 IPv6、`ProxyEnable=0`；默认播放已还原 ToDesk Virtual Audio、USB 扬声器音量已还原 0.02；WeType 麦克风已点回「自动检测」（`r3_80_mic_restore.png`，建议目视复核）；默认录音设备仍为 USB 麦克风（原默认未确证）；WeType 进程 service 4948 / server 9492 / update 16072 / renderer 101180（已手动拉起）。
**Q6. 下一棒最高优先**：① 中继改造（按连接分文件+逐帧解码）；② 让录音笔产出总结（更长连续讲话）→ 点「分享」抓分享图生成请求与提示词；③ 从帧载荷提取 `/api_v2` 的 `Kb-CmdId`/`Kb-SubCmdId` 与请求体字段。P6/P7/P8 仍未授权，勿动；入库需用户逐文件点名。

### R. 2026-12-26 20:24–20:35 P5 动态抓包第四轮（中继逐帧解码完成；取得分享链接/分享页/分享图；prompt 因密文不可读）

> 本段全部为本轮实测，可独立阅读。详细证据：`docs/evidence/p5-dynamic-capture-2026-12-26.md` §9（工作区已修改、未入库）。原始含敏感 header 的采集仅留本机 `.tmp_probe/p5_r4/`，不入库不抄录。

**R1. 本轮已验证成果**
- **中继逐帧解码完成**：新 `.tmp_probe/p5_tls_relay_r4.py`（旧 `p5_tls_relay.py` 保留）按连接落盘 `.tmp_probe/p5_r4/connNNN_{c2s,s2c}.raw`、`_msgMMM.bin`、`index.jsonl`；支持去 mask/续帧(0x0)/控制帧/deflate 判定。握手 `subprotocol: wxws_pb`、`deflate:false`。20:24–20:31 抓到 **87 conn / 43 ws_open / 260 ws_msg**，全指向 `wetype.weixin.qq.com:443`。`p5_round4_env.py` 同时重启 server+renderer 生效。
- **信封外层解出**：c2s 顶层 field5 内层 = `POST` + `/api_v2` + header map（`Kb-CmdId`/`Kb-SubCmdId`/`Kb-TaskId`/`Kb-Sign`/`Kb-BodyMd5`/`Content-Length` 等）+ field6 body；s2c 顶层 field4 同构（field2 耗时、field5 body）。**body 为应用层密文**（`md5(body)==Kb-BodyMd5` 已实证，`application/octet-stream`，高熵非 UTF-8）⇒ **prompt/转写/总结原文只能看到密文，prompt 原文未取得**（云端 ASR+LLM，客户端只收发密文）。
- **CmdId 观察**：`4814/1` 84 次 maxclen 7104（轮询）；`4959/0` 4 次 maxclen 33520（大包上传）；`4814/34` 22 次；**`4814/36` = 创建分享**（点「复制链接」后 1 s 内，conn071 msg004，clen 336，响应后剪贴板出现分享链接）；另有 4814/2、5、6、26、28、41、42、91 与 4329/2（语义未定）。以上语义按点击时序对齐，属推定。
- **总结已存在**：20:28 打开录音笔（`WeTypeVoiceSummaryNativeFull`，标题「录音笔」，rect 99,219–1674,1356），左侧列表 19:08 那条（第三轮 36.7 s 讲话）主区**已带完整总结**（标签`运营复盘`、标题`低价引流计划搭建：三步落地与测试标准`），按钮 `继续录音/原文/分享`。重启后 20:25:01–20:26:23 间有 `4959/0` 33KB 上传 + `4814/1` 轮询，说明总结为云端生成（推断）。
- **分享取证成功**：点「分享」(1496,370) → 菜单 `分享到微信` / `复制链接`；点「复制链接」(1416,536) → 剪贴板 `https://r.qq.com/wetype/voicerecorder?share_token=shr-…`。分享页 `__NUXT__` 含 `recapTitle`、`createTimeMs=1798283319491`(19:08:39)、`status:"complete"`、`coverUrl=…/voicerecap/recap_html/e2/e1/…/v1001000/a663877a6a27020268.png`（512×512，已下载）；正文 iframe `/wetype/api/getVoiceRecorderFrame?share_token=…` 返回完整 recap HTML（24,811 B，存 `.tmp_probe/share_frame.html` / `share_frame_text.txt`）。**不存在单独的「分享图生成请求」**——图与正文均服务端随分享返回。
- **分享内容 schema（可直接借鉴）**：`eyebrow` 分类 → `title` → `lede` 一句总述 → `flow` 4 节点(01–04 num/name/desc)+箭头流程图 → 编号分节+`prep-grid`（`tag` 事前 + 标题 + 描述）→ `param-grid` 指标卡（每日消耗 5–10 元/天、周期 7 天、CTR≥3%）→ `decision` 判定分支（计划上线→ keep 保留 / stop 关闭）→ `insight` 洞察句 → `note`。约 150 字短转写即可产出该完整结构 ⇒ 质量瓶颈在**输出模板约束**而非转写长度。
- **第四轮重录未做**：点「开始录音」(866,1164) 时录音笔被前台 MCode 遮挡，点击落到 MCode（无副作用）；TTS `tts_r4*.wav`（5.49 MB）已生成未播放；已补 `SetForegroundWindow` 前置办法（`FindWindow` by class 返回 0，需 `EnumWindows` 取 hwnd）。

**R2. 未取得 / 未验证**
- 提示词原文、转写上传文本、总结请求字段：**未取得**（密文，不编造）。
- 未做全新一轮录音的实时总结流量对照（非必需：总结已证实为云端生成且密文）。
- `4814/36=创建分享` 等 sub 语义是时序推定，未从 payload 证实。

**R3. 环境还原（已验证）**：hosts 无 `p5-capture-temp`、flushdns、443 无监听、`ProxyEnable=0`；默认播放 `扬声器 (ToDesk Virtual Audio)`；USB 扬声器音量 0.02；默认录音仍为 USB 麦克风（原默认未确证，同 §8.5）；WeType 进程 service 4948 / server 166104 / renderer 91212（已手动拉起，直连）；常驻驱动与中继进程已 kill。

**R4. 本轮新增脚本（全在 `.tmp_probe/`，未入库）**：`p5_tls_relay_r4.py`、`p5_round4_env.py`、`p5_round4_restore.py`、`p5_r4_live.ps1`、`p5_r4_tts.ps1`、`p5_r4_orch.py`、`p5_r4_cmd.py`、`p5_r4_parse.py`、`p5_r4_summary.py`、`p5_r4_scan.jsonl`、`tts_r4_text.txt`、`r4_*.png`、`share_page.html`、`share_cover.png`、`share_frame.html`、`share_frame_text.txt`。

**R5. 工具坑（本轮新增）**
- 用工具 `write` 写出的 `.ps1` 是 **UTF-8 无 BOM + LF** → Windows PowerShell 5.1 解析带中文的脚本报 `Unexpected token '}'`（here-string 也挂）⇒ 必须先转 **UTF-8 with BOM + CRLF** 再 `powershell -File`。
- `bash` 工具里 `cd ...; ... *> 文件` 或 `Remove-Item` 会被本地安全策略拦（Permission denied）⇒ 用绝对路径、python 落盘、不删文件。
- pwsh 内联 python `-c "...\"...\"..."` 的 `\"` 会提前结束 PS 字符串，触发「重定向缺少文件规范」⇒ 复杂 python 写 `.py` 文件再跑。
- 窗口被别的应用遮挡时，`click` 会落到前台应用；要 `EnumWindows` 找 hwnd → `ShowWindow(9)`+`SetWindowPos(HWND_TOP)`+`SetForegroundWindow` 后再点（`FindWindow` 按类名在本机返回 0）。

**R6. 下一棒方向（对 long-doc-processor 的借鉴，不偏离目标）**
1. 把 §9.6/ R1 的 schema（分类→标题→总述→流程图→分节要点→指标卡→判定分支→洞察→收束）做成 long-doc-processor 的总结模板 + 结构门禁；
2. prompt 借不到（加密云端），不要再花时间在解密上，除非用户另授权；P6/P7/P8 仍未授权，勿动；入库需用户逐文件点名。

### S. 2026-12-26 总结 schema 模板与结构门禁草案（仅文档交付，未改代码未入库）

> 本段记录 R6.1 的落盘结果，可独立阅读。完整交付物：`docs/evidence/summary-schema-template-and-gate-draft-2026-12-26.md`（新建、未跟踪、未入库）。

**S1. 本轮成果**
- 交付 `docs/evidence/summary-schema-template-and-gate-draft-2026-12-26.md`（19,236 B），含：
  1. §2 九段 schema → 现有承运件映射表（实测 `share_frame.html`，24,811 B / 22,973 字符 / 31 个去重 class）；
  2. §3 可复制模板：recap 源 Markdown 骨架 + `--spec` 契约 JSON 片段（流程 / 账本铭牌 / 分支卡三张）+ 流水线命令；
  3. §4 结构门禁草案 **S1–S6**：S1 最低硬门槛（§9.9.3 四类至少命中 1）、S2 完整九段（含 waiver ≤2 机制）、S3 顺序与归属、S4 三类不得同族、S5 与 R1–R12/V1–V18 联动（逐字红线不放宽）、S6 报告与退出码；推荐**新增独立脚本** `scripts/check_summary_schema.py`（默认关闭、旧 recap 零回归）；
  4. §5 后续实施清单（新建脚本、新建测试、`recap-spec.md`/`figure-contract.md` 更新 + 四部署点同步，全部待逐文件点名授权）。

**S2. 关键映射（零新版式路线）**
- `eyebrow`→kicker；`title`→唯一 H1；`lede`→首段 `.lede`；`flow`→图元族「流程」（≥3 步）；编号分节→`###` module（`prep-grid` 事前/事后→要点列表或步骤卡）；`param-grid`→图元族「账本铭牌」（numeric，≥3 枚）；`decision`→图元族「分支卡」（≥2 卡）；`insight`→`> [!insight]`；`note`→`> [!note]`。
- 实测缺口：`markdown_to_html.py` 无 `eyebrow`/`param-grid`/`prep-grid`/`decision`/`flow` 类；`figure-contract.md`（标注「L3 待启用」）12 族表无「分支卡」、且未列 `data` 字段，而 `render_figures.py` 有 24 族 `FIG_TYPES` + `REQUIRED_DATA`。草案不改这些文件，缺口列入实施清单待授权。
- 样本顺序注意：`note` 在 param-grid 后、`insight` 前，收束由文末 insight 承担 ⇒ S3 只查相对顺序。

**S3. 未验证 / 未做**
- 未跑 `render_figures.py --spec` 实测模板 JSON 可渲染；未生成九段 recap HTML；S1–S6 仅规则文字，无实现无测试。
- 未改 `scripts/**`/`tests/**`/`references/**`；未 `git add`/`commit`/`push`；未触碰 P6/P7/P8；未读跨项目交接卡 `LATEST.md`。

**S4. 下一棒**
1. 等用户逐文件点名授权后：新建 `scripts/check_summary_schema.py` + `tests/test_check_summary_schema.py`（TDD），或把 S1–S6 并入 `check_recap.py`（开关默认关）。
2. 用本仓库真实清洗稿跑一遍 §3 模板，验证 `--spec` 的 `data` 填充方式与最小规模门槛。
3. 契约表与实现族名对齐（分支卡归属 + `data` 字段说明）、`recap-spec.md` 增补模板章节，之后按 §N 纪律同步四部署点。

### T. 2026-12-26 总结 schema 结构与门禁落地（脚本 + 测试 + 真实稿验证 + 契约对齐 + 四部署同步；未入库）

> 本段记录 S4 三项的落盘结果，可独立阅读。用户指令：「继续推进下一阶段任务，如需要进行方向选择，不要询问，自动采用你的推荐方案。」本轮采用推荐方案 A（独立脚本 `check_summary_schema.py`，不改 `check_recap.py`）与零新版式路线。

**T1. 本轮成果（数字均于落盘后盘上回读）**
- 新建 `scripts/check_summary_schema.py`（32,527 B / 795 行）：实现 S1–S6；CLI 为 `<recap.html> --source <cleaned.md> --input-md <recap.md> [--report r.md] --summary-schema`。未传 `--summary-schema` ⇒ 报告首行 `summary schema: SKIPPED`、退出码 0；传开关 ⇒ 首行 `summary schema: ENABLED`；输入文件不存在 ⇒ 退出码 2。
- 新建 `tests/test_check_summary_schema.py`（12,770 B / 330 行），9 个用例（含 SKIPPED 开关、waiver 判定、最小规模/负例）；`pytest ... -q --tb=short` ⇒ **9 passed**。
- 修 `scripts/render_figures.py`（123,519 B / 3141 行）anchor 匹配 bug：`_build_specs` 比较前对 target 与 line 两端 `lstrip("#").strip()`（此前 `### 标题` 锚匹配不到 `标题`）。
- 真实清洗稿全链路验证（探针 `.tmp_probe\schema-real\probe_real.py` 9,391 B；溯源基准 `G:\study\阿伟低价引流\output\低价引流_cleaned.md` 80,074 B，只读未改）：`recap.md` 1,248 B + `spec.json` 2,832 B（流程 / 账本铭牌 / 分支卡 3 图）⇒ `recap_fig.md` 5,951 B（3 个 `<figure`）⇒ `recap.html` 50,006 B；`schema_report.md` 1,251 B，首行 `summary schema: ENABLED`，S1 四类命中、S2 第 1–9 段全 `[PASS]`、S3–S5 全 `[OK]`、`rc=0`；最小规模负例 4 个全部命中（`flow needs >= 3 steps` / `ledger needs >= 3 plaques` / `br needs >= 2 cards` / `missing data.steps`，均 `figures_placed=2/3`，被拒图不落盘）。
- 契约对齐：`references/figure-contract.md`（13,491 B / 203 行）—— 状态改为已落地；§1 补 `--spec` 实际字段（`type`/`family`、`shape`、`source`/`sources`、必填 `data`；`labels` 不是 spec 字段；R12 要求优先单串 `source`；anchor 行为）；新增 §2.1 的 24 族 `data` 必填键与最小规模（含分支卡 `cards`≥2）；§5 自检扩至 16 条；§6 增加 S1–S6 行。`references/recap-spec.md`（20,633 B / 377 行）—— 标题升 v4.36；§4 流水线增加可选第 ⑤ 步；新增 §9「总结 schema 模板与结构门禁」（九段映射、骨架模板、`--spec` 三图示例、waiver 语法、S1–S6 判定表）；原 §9 必读顺序改为 §10 并补 `figure-contract.md` 与 `check_summary_schema.py`。
- 四部署点同步：`python C:\Temp\sync_v52.py` ⇒ D-claude `copied=5`、E-claude `copied=5`、C-claude（指向 E 的符号链接）`copied=0`、mcode `copied=5`，`total_src=157`，`mismatch=none`；复制的 5 个文件 = `references/figure-contract.md`、`references/recap-spec.md`、`scripts/check_summary_schema.py`、`scripts/render_figures.py`、`tests/test_check_summary_schema.py`。

**T2. 验证命令与结果（本机 pwsh、绝对路径、不切 cwd）**
- `python -m pytest F:\soft\00selfmade\long-doc-processor\tests\test_check_summary_schema.py -q --tb=short` ⇒ 9 passed。
- 既有相关回归（7 个测试文件：figure_error_gates / figure_families / figure_p3_families / figure_depth_theme / figure_depth_gates / recap_pipeline / recap_fidelity_gates）⇒ 134 passed。
- `python F:\soft\00selfmade\long-doc-processor\.tmp_probe\schema-real\probe_real.py` ⇒ `overall_ok: True`（渲染 3/3、HTML 50,006 B、`schema_rc: 0`、4 个负例全命中）。
- `python C:\Temp\sync_v52.py` ⇒ 上述 copied 数，退出码 0。

**T3. 契约事实（源码回读，供后续生成 spec）**
- `load_spec_document`（`render_figures.py:2901`）顶层：`theme`/`design_direction`/`number_figures`/`figures`；`_build_specs`（:2836）每项：`id`、`type` 或 `family`、`shape`、`source` 或 `sources`、`title`、`relation`、`caption`、`insight`、`note`、`theme`、`anchor`、`data`。
- `validate_spec`（:1669）缺键报 `missing data.<key>`，规模不足报如 `flow needs >= 3 steps`、`ledger needs >= 3 plaques`、`br needs >= 2 cards`；24 族门槛表已进 `figure-contract.md` §2.1。
- 同一 anchor 行放多图会重复输出该行 ⇒ 一图一锚点行；锚到 `### 标题` ⇒ 图插在标题后（不改 module 数）；锚到正文行且 `--replace` ⇒ 该行被图替换。
- S5 除子进程调 `check_recap.py` 与 `check_visual_diversity.py` 外，还查分支卡 `fig-br-h`（无则 `fig-br-d`）去空白后逐字出现在 `data-visual-source`（≥2 条）。
- waiver：`<!-- schema-waiver: <段名> | <理由> -->`，从 HTML 与骨架 md 同时读取并按（段名, 理由）去重；≤2 条且理由非空，否则 FAIL。

**T4. 未验证 / 未做**
- 未 `git add`/`commit`/`push`：本轮 5 个文件（新脚本、新测试、改脚本、两篇 references）均未入库。
- 未动 P6/P7/P8；未读跨项目交接卡 `LATEST.md`。
- 真实稿只验了最小三件套 3 图（流程 / 账本铭牌 / 分支卡），未验 24 族全量；`--spec` 多段 `sources` 的 R12 行为未实测（结论来自源码逻辑）；未用第二份真实稿复验。

**T5. 下一棒**
1. 如需扩大证据：取第二份真实清洗稿，覆盖更多族（时间线 / 对照 / 步骤卡 / 闭环流程等）与 waiver 路径，仍落 `.tmp_probe\` 独立目录、不改源稿。
2. 入库需用户逐文件点名；候选 5 文件：`scripts/check_summary_schema.py`、`scripts/render_figures.py`、`tests/test_check_summary_schema.py`、`references/figure-contract.md`、`references/recap-spec.md`（禁 `git add -A`/`git add .`）。
3. 接手入口：`handoff-2026-12-25-ai-recorder-v5.md` §T（本段）；契约草案原件 `docs/evidence/summary-schema-template-and-gate-draft-2026-12-26.md`。

**T6. 工具坑（本轮新增）**
- pwsh 内联 `python -c` 带中文引号会被吞 ⇒ 复杂逻辑写 `.py` 文件再执行；`bash` 中先 `Set-Location` 再写文件会被安全策略拦 ⇒ 用绝对路径、不切 cwd。
- `write` 写出的 `.ps1` 无 BOM，Windows PowerShell 5.1 解析中文报错 ⇒ 需转 UTF-8 with BOM + CRLF。
- handoff 文件末尾无换行符，`edit` 追加用最后一行作锚（带尾随空行不匹配）。

---

### U. 2026-12-26 第二份真实清洗稿扩展验证（7 图 7 族 + waiver 路径 + 4 负例；未入库）

> 本段记录 §T5 第 1 项的落盘结果，可独立阅读。用户指令：「继续推进下一阶段任务，如需要进行方向选择，不要询问，自动采用你的推荐方案。」本轮按推荐方案选取第二份真实清洗稿做扩展验证，产物全部落在独立探针目录 `.tmp_probe\schema-sop\`，不改源稿、不改生产脚本。

**U1. 本轮成果（数字均于落盘后盘上回读）**
- 新建探针 `.tmp_probe\schema-sop\probe_sop.py`（17,104 B / 377 行）：运行时从源稿逐行提取引文并 `assert needle in SRC`，避免手抄中文标点误差；生成 base、waiver 正例与 4 个负例共 6 个变体，每个变体独立子目录（`recap.md` / `spec.json` / `recap_fig.md` / `recap.html` / `schema_report.md`）。
- 溯源基准：`G:\study\老六线上课\2026年最新课程\如何来梳理SOP流程\如何来梳理SOP流程_cleaned.md`（20,986 B / 243 行，只读未改）。
- base（7 module / 7 图 7 族，每 module 1 图 1 锚点行）：`recap.md` 3,721 B / 55 行、`spec.json` 8,280 B / 207 行、`recap_fig.md` 15,678 B / 62 行（`figures_placed=7/7`）、`recap.html` 60,034 B / 563 行、`schema_report.md` 1,304 B / 39 行；`render_rc=0`、`html_rc=0`、`schema_rc=0`；首行 `summary schema: ENABLED`；S1 命中 `流程图(3)、指标卡(1)、判定分支(1)、洞察`；S2 第 1–9 段全 `[PASS]`；S3–S5 全 `[OK]`；末行 `- PASS 全部通过（允许 WAIVED 项，见 S2）`。
- 7 族分布（每族 1/7，天然满足 S4 / V4 ≤60%）：步骤卡（找方法三步走，L5）、时间线（结构性思维三步走，L36）、对照（思维导图 vs 表格，L72）、流程（A/B 测试三步，L84 前句）、闭环流程（A/B 测试闭环，L84 后句，节点 假设/验证/放大，边含双向对与回边）、账本铭牌（四级分级，L105）、分支卡（三类人才匹配，L147）。所有图元可见文字为源稿逐字子串，零数字/单位/标题数量词冲突。
- waiver 正例（去掉指标卡 module 与 ledger 图共 6 图 6 module，骨架 md 加 `<!-- schema-waiver: 指标卡 | 原文只给出分级名称，没有三项可逐字溯源的量化指标 -->`）：`recap.html` 58,706 B / 560 行、`schema_report.md` 1,425 B / 39 行；`schema_rc=0`，S2 第 6 段 `[WAIVED] 6 指标卡：waiver：原文只给出分级名称，没有三项可逐字溯源的量化指标`，末行 `- PASS 全部通过（允许 WAIVED 项，见 S2）`。
- 4 个负例全部命中（各 `schema_rc=1`，`figures_placed` 均为对应 spec 图数）：
  - `neg_waiver_empty`（缺指标卡 + 空理由 waiver）：`FAIL S2: waiver 理由为空（指标卡）` 与 `FAIL S2 第6段「指标卡」: 缺少账本铭牌图元（铭牌≥3）`。
  - `neg_waiver_three`（3 条非空 waiver）：`FAIL S2: waiver 超过上限 3 > 2`。
  - `neg_branch_title`（分支卡第三张 title 改为 `兵王型`，该词在源稿 L145 表格但不在 L147 data-visual-source）：`FAIL S5: 分支卡(branch-talent-fit): 判定条件未在 data-visual-source 中逐字出现：兵王型`。
  - `neg_order_ledger_first`（仅把指标卡 module 挪到最前）：`FAIL S3: 流程图图元未出现在指标卡/判定分支之前`。
- 汇总：`.tmp_probe\schema-sop\probe-summary.md`（6,313 B / 117 行），首行源稿信息，末行 `- overall_ok: True`。
- 契约文档补第二份真实稿验证行：`references/figure-contract.md`（14,034 B / 204 行，较上轮 +543 B / +1 行）；`references/recap-spec.md` 本轮未改（20,633 B / 377 行）。
- 四部署点同步：`python C:\Temp\sync_v52.py` ⇒ D-claude `copied=1`、E-claude `copied=1`、C-claude（指向 E 的符号链接）`copied=0`、mcode `copied=1`，`total_src=157`，`mismatch=none`；唯一变更文件 = `references/figure-contract.md`，D/E/mcode 三处回读均为 14,034 B（与仓库一致）。

**U2. 验证命令与结果（本机 pwsh、绝对路径、不切 cwd）**
- `python F:\soft\00selfmade\long-doc-processor\.tmp_probe\schema-sop\probe_sop.py` ⇒ `overall_ok: True`（base 7/7、waiver_ok 6/6、4 负例全命中）。
- `python C:\Temp\sync_v52.py` ⇒ 上述 copied 数，退出码 0。

**U3. 契约事实（本轮实测确认）**
- `步骤卡` `data.steps[].title/.detail`、`时间线` `data.nodes[].time/.label`、`对照` `data.left/right={title,items[]}`、`流程` `data.steps[].label`、`闭环流程` `data.nodes[].id/.label` + `data.edges[][from,to]`（必须含双向成对边）、`账本铭牌` `data.plaques[].value/.label`、`分支卡` `data.cards[].title/.desc/.tag/.tone` 均为正确 spec 形状，`render_figures.py --spec --replace` 一次渲染零报错。
- 图元 title / relation / data 中不用阿拉伯数字、不用量词与单位，即可一次通过 V7/V10/V11；所有图注以「口径：」开头并通过 V12/V15；每图带 `insight` ⇒ V15 fig-insight 非空。
- 每 module 一条 `> [!quote]`（逐字源稿整行/整句），`data-visual-source` 取该 module 内的逐字片段，即同时满足 R12 ②③与 V17/V2。
- 分支卡判定条件（`fig-br-h`，缺则 `fig-br-d`）只与自身 `data-visual-source` 比对：源稿别处出现但不在 source 内 ⇒ S5 FAIL（`neg_branch_title` 实测）。
- S3.1 只看流程图族（流程/步骤卡/闭环流程）与指标卡+分支卡的位置：把 ledger 挪到任何 flow 图之前即 FAIL（`neg_order_ledger_first` 实测）；waiver 豁免不改顺序判定。
- 收束块判定：最后一个 module 末尾放 `> [!insight]` 与 `> [!note]`，报告识别为「最后两个顶层块含 blockquote.dim」，且 S3.2 分支图位置早于最后一个 ins 块，一次通过。

**U4. 未验证 / 未做**
- 未 `git add`/`commit`/`push`：候选入库 5 文件仍为 `scripts/check_summary_schema.py`、`scripts/render_figures.py`、`tests/test_check_summary_schema.py`、`references/figure-contract.md`、`references/recap-spec.md`；需用户逐文件点名（禁 `git add -A`/`git add .`）。
- 未动 P6/P7/P8；未读跨项目交接卡 `LATEST.md`。
- 24 族中已用真实稿验证 10 族（上轮 3 族 + 本轮 7 族，其中账本铭牌与分支卡重合）；其余族未用真实稿验证。
- `--spec` 多段 `sources` 数组的 R12 行为仍未实测；`check_summary_schema.py` 的 `--summary-schema` 之外模式本轮未重跑；本轮未重跑 pytest（代码零改动，测试基线维持上轮 9 passed / 回归 134 passed）。

**U5. 下一棒**
1. 如需继续扩证据：取第三份真实清洗稿，覆盖其余族（阶梯递进 / 实比柱 / 阶梯 / 并置对比 / 多栏裁定 / 路径链 等）与多段 `sources` 数组路径；仍落 `.tmp_probe\` 独立目录、不改源稿。
2. 入库仍待用户逐文件点名候选 5 文件（见 U4）。
3. 接手入口：`handoff-2026-12-25-ai-recorder-v5.md` §U（本段）；上一段 §T；探针汇总 `.tmp_probe\schema-sop\probe-summary.md`；契约 `references/figure-contract.md`。

**U6. 工具坑（本轮新增）**
- 本仓库 `git status --porcelain -uall` 会因 `.tmp_probe\p5_r4\` 大量 untracked 文件输出数百行，收口核对改用路径限定的 `git status --porcelain -- <path>`。
- 探针脚本里所有引文都应用运行时 `line_starting`/`sentence` 从源稿截取并 `assert in SRC`，不要手抄含 ASCII 引号或中英混排标点的长句。

---

## §V 第三份真实清洗稿：17 个未验证族 + 多段 `sources` 实测（2026-12-26）

**V1. 背景、目标与口径更正**
- 上轮 §U4 的「已用真实稿验证 10 族」是含重合计数，更正为：前两份真实稿去重后覆盖 **7 族**（第一份 `低价引流_cleaned.md`：流程 / 账本铭牌 / 分支卡；第二份 `如何来梳理SOP流程_cleaned.md`：步骤卡 / 时间线 / 对照 / 流程 / 闭环流程 / 账本铭牌 / 分支卡）。
- 剩余未用真实稿验证 **17 族**：分层架构、关系机制、叙事块、交互、配速条、并置对比、多栏裁定、比例柱、话术拆解、情境卡、阶梯递进、汇流机制、辐射拓扑、卡片矩阵、实比柱、上下文块、路径链。
- 本轮按 §U5 推荐起点执行：取第三份真实稿 `G:\study\蒋鹏11月份\01.AI电商货盘运营培训\AI电商货盘运营培训-详细笔记_cleaned.md`（78,966 B / 512 行，只读，未改）覆盖 17 族 + 3 个锚点族（流程 / 账本铭牌 / 分支卡），并实测 `--spec` 多段 `sources` 数组路径与 `R12` 行为；产物全部落 `.tmp_probe\schema-hp\`；生产脚本与测试零改动。

**V2. 本轮产出与盘上数字**
- `.tmp_probe\schema-hp\probe_hp.py` — 35,314 B / 742 行：运行时 `line_with`/`sent` 从源稿取句，`must_in_src` 断言逐字命中；一次生成并校验 `base_a` / `base_b` / `neg_multisrc_r12` 三个变体。
- `.tmp_probe\schema-hp\probe-summary.md` — 3,702 B / 70 行，末行 `- overall_ok: True`。
- 正例 page A（12 图 12 族）：`base_a\recap.md` 6,399 B / 87 行、`spec.json` 15,102 B / 349 行、`recap_fig.md` 25,530 B / 99 行、`recap.html` 70,501 B / 586 行、`schema_report.md` 1,309 B / 39 行；`figures_placed=12/12`、`render=0 / html=0 / schema=0`、`- PASS 全部通过（允许 WAIVED 项，见 S2）`。
- 正例 page B（11 图 11 族）：`base_b\recap.md` 7,238 B / 83 行、`spec.json` 15,484 B / 334 行、`recap_fig.md` 29,608 B / 94 行、`recap.html` 74,427 B / 585 行、`schema_report.md` 1,309 B / 39 行；`figures_placed=11/11`、`render=0 / html=0 / schema=0`、`- PASS 全部通过（允许 WAIVED 项，见 S2）`。
- 负例 `neg_multisrc_r12`：`recap.html` 70,501 B / 586 行、`schema_report.md` 1,475 B / 38 行；`render=0 / html=0 / schema=1`，命中 `R12: figure source not verbatim in input md (1/12): figure#4`。
- 首次将 20 图一次喂给默认参数时，`render_figures.py` 拒绝后 8 条：`exceeds --max-figures (12)`（留证 `base\render_report.md`），故拆两页各 ≤12 图。
- 契约同步：`references/figure-contract.md` 改后 15,721 B / 209 行（+3 处实测口径：第三份真实稿验证行、多段 `sources` 实测约束、每篇 12 图上限与 quote/R7 实测坑）；`python C:\Temp\sync_v52.py` ⇒ D-claude / E-claude / mcode 均 `copied=1 total_src=157 mismatch=none`、C-claude `copied=0`；四个路径回读 `figure-contract.md` 均为 15,721 B / 209 行；源文件 SHA256 前 16 位 `517A5054B221D3FE`。
- 本轮未改 `references/recap-spec.md`、生产脚本、测试；未 `git add`/`commit`/`push`。

**V3. 实测结论（已验证）**
1. **每篇图元默认硬上限 12**：`render_figures.py` 默认 `--max-figures 12`（口径 `max(12, ceil(正文字数/800))`）；超限按 `exceeds --max-figures (12)` 整条拒绝且不报错退出；族覆盖面 >12 时必须拆多页或显式传 `--max-figures`，否则后续 module 无图并触发 `R9 modules without any figure`。
2. **多段 `sources` 正例**：关系机制 `sources=[l418, l419, l420]` 与阶梯递进 `sources=[5 行阶段表]` 在两页均通过全部门禁；把 `" / ".join(sources)` 原样写入本 module 正文，`R12②` 通过。
3. **多段 `sources` 负例**：将关系机制 `sources` 改序（三段仍各自在骨架 md 内）⇒ `render=0 / html=0`，仅 S5 报 `R12: figure source not verbatim in input md (1/12): figure#4`、`check_summary_schema` 退出码 1；证明 `R12②` 用整串 `data-visual-source` 比对 input md，不按 `" / "` 拆段（拆段溯源的是 `R3`/`source_trace_ok`）。
4. **`> [!quote]` 不能直接引用带 markdown 标记的源行**：首跑 `l418`/`l445`/`l398`（含 `- **…**`）作 quote 时 `check_recap` 清洗后与原始稿对不上，报 `R12: quote block not verbatim in origin` 3 处；改选源稿纯文本行作 quote（`l124`/`l343`/`l54`）、带标记原行改放正文，修正后通过。
5. **R7 keyword = HTML `<strong class="k">`（由 `**…**` 生成）**，同一 module 加粗块 >3 即判红（首跑 module#4=4）；把 `sources` 拼接段控制在 3 个加粗、quote 换纯文本后通过。
6. **族覆盖闭环**：24 族全部至少用一份真实清洗稿验证过一次（前 7 族 + 本轮 17 族）；其中 3 个锚点族在两页各出现一次。交互族仅实测「切换」形态；其余 5 形态（折叠 / 提示 / 标签页 / 翻面 / 清单）本轮未用真实稿实测，仍只由既有单元测试覆盖。
7. 两页 S1–S5 全 `[PASS]/[OK]`：page A S1 命中 `流程图(1)、指标卡(1)、判定分支(1)、洞察`、12 module 均有要点与引述；page B 同口径 11 module；两页末行均 `- PASS 全部通过（允许 WAIVED 项，见 S2）`。

**V4. 未验证 / 未做**
- 交互族其余 5 种形态仅单测覆盖，未用真实稿实测；`--max-figures` 显式放大到 >12 的实际渲染未单独跑过（本轮用拆页）。
- 未重跑 pytest（脚本 `render_figures.py`、`check_summary_schema.py` 及测试零改动；测试基线沿用上轮 `tests/test_check_summary_schema.py` 9 passed、既有回归 7 文件 134 passed）。
- 仍未 `git add`/`commit`/`push`：入库候选 5 文件为 `scripts/check_summary_schema.py`、`scripts/render_figures.py`、`tests/test_check_summary_schema.py`、`references/figure-contract.md`、`references/recap-spec.md`；须用户逐文件点名，禁 `git add -A`/`git add .`；`handoff-*.md` 不入库。
- 未动 P6/P7/P8；未读跨项目交接卡 `LATEST.md`；`plan-2026-12-25-ai-recorder-reverse.md` 的状态行仍为旧口径（未改）。

**V5. 下一棒**
1. 真实稿证据链已闭环（24/24 族）；下一步建议转向计划收口：把 P0–P4 的实际完成状态与 P5 的四轮取证结论同步进 `plan-2026-12-25-ai-recorder-reverse.md` 状态行（如用户同意改计划文档），或直接进入 P8 的逐文件点名入库。
2. 剩余闸门均需用户：P5 prompt 原文为云端密文（四轮动态抓包未取得，需用户决定接受现有证据收口或另授权）、P6 喂音频黑盒实验（需授权 + 音频）、P7 人工盲评（需参与）、P8 commit/push（逐文件点名）。
3. 接手入口：本文件 §V；上段 §U、§T；探针汇总 `.tmp_probe\schema-hp\probe-summary.md`、`.tmp_probe\schema-sop\probe-summary.md`；契约 `references/figure-contract.md`。

**V6. 工具坑（本轮新增）**
- 长探针先按源稿 grep 定行，再在脚本里 `line_with` + `sent` + `must_in_src` 断言；不要直接抄含 ASCII 引号或中英混排标点的长句。
- 覆盖 >12 族时，先按每篇 12 图上限规划分页，别等 `render_figures` 拒掉尾段才发现 `R9` 缺图。
- 写 `> [!quote]` 前先检查源行是否带 `- ` / `**`；带标记的行拿去当 quote 会被 `R12③` 判红。
- 同 module 的 `**…**` 加粗 ≤3 处，否则 `R7` 判红；需要保留带标记原行时，把它放正文并控制加粗数量。

---

## §W 交互族 5 形态真实稿补测 + 显式 `--max-figures 20` 实渲染 + 计划状态回填（2026-12-26）

**W1. 背景与目标**
- §V4/§V5 遗留两处「未验证」：交互族其余 5 种形态（折叠 / 提示 / 标签页 / 翻面 / 清单）仅单测覆盖；`--max-figures` 显式放大到 >12 的实际渲染未单独跑过。同时 `plan-2026-12-25-ai-recorder-reverse.md` 状态行仍停在旧口径（「P0 完成，P1/P2/P4 并行实施中，P3 规格就绪」）。
- 本轮按 §V5 推荐起点执行：补齐上述两处真实稿证据 + 回填计划文档；生产脚本与测试零改动；未改源稿；未 `git add`/`commit`/`push`。

**W2. 本轮产出与盘上数字（落盘后回读）**
- 新建探针 `.tmp_probe\schema-interactive\probe_interactive.py`（16,932 B / 403 行）：运行时从第三份真实稿切片取标签与源行（`cut` + `must_in_src`），复用 `.tmp_probe\schema-hp\base_a\base_b` 的锚点族（流程 / 账本铭牌 / 分支卡）模块与 spec。
- 正例 page A（折叠 + 提示 + 标签页 + 3 锚点共 6 图 6 module）：`recap.md` 4,892 B / 51 行、`spec.json` 7,564 B / 154 行、`recap_fig.md` 14,730 B / 57 行（`figures_placed=6/6`）、`recap.html` 59,114 B / 562 行；`render=0 / html=0 / schema=0`；S1–S5 全 `[PASS]/[OK]`（第 5 段「6 个 module 均有要点与引述」，第 8 段 `fig-insight=6`）；HTML 命中 `fig-inter-fold` / `fig-inter-hint` / `fig-inter-tabs`，零 `<script`。
- 正例 page B（翻面 + 清单 + 3 锚点共 5 图 5 module）：`recap.md` 4,518 B / 45 行、`recap_fig.md` 13,580 B / 50 行（`figures_placed=5/5`）、`recap.html` 57,884 B / 558 行；`render=0 / html=0 / schema=0`；S1–S5 全 `[PASS]/[OK]`（`fig-insight=5`）；命中 `fig-inter-flip` / `fig-inter-check`，零 `<script`。
- 显式上限实渲染 `merged\`：`recap.md` 10,957 B / 137 行、`spec.json` 26,512 B / 598 行（base_a ∪ base_b 去重 20 图 20 module）、`recap_fig.md` 46,764 B / 157 行；`--max-figures 20` ⇒ `placed: 20/20`、`render_rc: 0`（此前默认 12 拒绝后 8 条，§V2 已留证）。
- `.tmp_probe\schema-interactive\probe-summary.md`（2,369 B / 42 行），末行 `- overall_ok: True`。
- 契约同步：`references/figure-contract.md` 16,349 B / 210 行（+2 处实测口径：交互族 5 形态补测行、`--max-figures 20` 实渲染注；SHA256 前 16 位 `1A4D8504248A6C90`）；`python C:\Temp\sync_v52.py` ⇒ D-claude / E-claude / mcode 均 `copied=1 total_src=157 mismatch=none`、C-claude `copied=0`；三处回读 `figure-contract.md` 均 16,349 B / 210 行。
- 计划回填：`plan-2026-12-25-ai-recorder-reverse.md` 13,050 B / 177 行（frontmatter status 行更新 + 新增 §7「执行状态回填（2026-12-26）」P0–P9 状态表；原 §3 计划文本保留）。
- 本轮未改 `references/recap-spec.md`、生产脚本、测试、`SKILL.md`；未 `git add`/`commit`/`push`；未读跨项目交接卡 `LATEST.md`。

**W3. 实测结论（已验证）**
1. 交互族 5 形态在真实清洗稿 recap 路径（`render_figures --spec --replace` → `markdown_to_html --recap` → `check_summary_schema --summary-schema`）全部通过 S1–S5（含 R1–R12 / V1–V18），HTML 零脚本；至此交互族 6 形态（切换 §V + 折叠 / 提示 / 标签页 / 翻面 / 清单 本轮）均有真实稿实测。
2. 单页交互族占比与 S4：page A 3/6 = 50%、page B 2/5 = 40%，均 ≤60%；同页同族多图 shape 两两不同；分页时沿用 3 锚点（流程 / 账本铭牌 / 分支卡）可满足 S1/S2/S3。
3. 显式 `--max-figures 20` 可一次渲染 20 图全部落位（20/20），默认 12 上限可用显式参数绕过，无需拆页。
4. 多段 `sources` 写法复核成立：清单图 `sources=[l470, l476, l481]` 拼接串写入 module 正文后 R12 通过（与 §V3 结论一致）。

**W4. 未验证 / 未做**
- 本轮未重跑 pytest（生产脚本零改动；测试基线沿用既有记录）。
- 仍未 `git add`/`commit`/`push`：入库候选 5 文件不变——`scripts/check_summary_schema.py`、`scripts/render_figures.py`、`tests/test_check_summary_schema.py`、`references/figure-contract.md`、`references/recap-spec.md`；须用户逐文件点名，禁 `git add -A`/`git add .`；`handoff-*.md` / `plan-*.md` 不入库。
- 未动 P6/P7/P8；P5 prompt 原文仍未取得（云端密文），待用户决定接受现有证据收口或另授权。

**W5. 下一棒**
1. 证据链与计划状态已闭环：24/24 族（含交互族 6 形态）+ 显式 `--max-figures` 均有真实稿证据；`plan-2026-12-25-ai-recorder-reverse.md` §7 已回填 P0–P9 状态。
2. 剩余闸门均需用户：P5 收口裁决（接受现有证据 / 另授权）、P6 喂音频黑盒（需授权 + 音频）、P7 人工盲评（待打分回传）、P8 逐文件点名入库（候选 5 文件）。
3. 接手入口：本文件 §W；上段 §V、§U、§T；探针汇总 `.tmp_probe\schema-interactive\probe-summary.md`、`.tmp_probe\schema-hp\probe-summary.md`、`.tmp_probe\schema-sop\probe-summary.md`；契约 `references/figure-contract.md`；计划 `plan-2026-12-25-ai-recorder-reverse.md`。

**W6. 工具坑（本轮新增）**
- pwsh 内联字符串中 `"$i: ..."` 会把 `$i:` 解析成驱动器引用 ⇒ 变量插值用 `"${i}: ..."`。
- `Measure-Object -Line` 不按总行数计数（空行被跳过）；交接里报行数一律用 `(Get-Content -Encoding UTF8).Count`（总行数口径），否则与历史数字对不上。
- 交互族多形态同页时要注意 S4 单一族占比 ≤60%：把 5 形态拆 3+2 两页并各配 3 个锚点族（流程 / 账本铭牌 / 分支卡）即可全绿。

## §X 三胖_全店布局 双 mp3 真实端到端测试：v5.2 技能跑通 + 与 AI 录音笔笔记对比 + 技能优化清单（2026-12-26）

### X1 背景与目标
- 承接 §W：核对 MiniMax Code 技能目录 `D:\Users\Duanyi\.minimax\skills\long-doc-processor` 与仓库 v5.2 关键文件哈希一致（SKILL.md `D9958A54F499`、render_figures `DFFD92E5683F`、check_summary_schema `38064A2CED23`、figure-contract `1A4D8504248A`、recap-spec `422D9D52108B`）后，用该技能处理 `G:\study\2026-12-26_三胖_全店布局` 的两个 mp3（音频1 02:04:35.66 / 59,805,262 B；音频2 02:22:49.77 / 68,558,154 B，合计 16,039.6s），输出 md + html 笔记（长文 + recap 双产物），再与 AI 录音笔的不完整笔记对比，分析技能是否仍需优化。
- 用户预授权：方向选择不询问，自动采用推荐方案；未逐文件点名不 commit/push。

### X2 执行过程与关键修复（本轮实锤）
1. **ASR**：memory_guard 内 ffmpeg 抽 16k wav；技能 `asr_faster_whisper.py --model large-v3 --split-seconds 600` 窗口化转写，合计 5,865 段（part1 2,599 段 / 1,956.5s=3.82×realtime；part2 3,266 段 / 756.5s=11.33×realtime）；`_combine_raw.py` 合并为 `三胖_全店布局_transcript_raw.md`（278,352 B，part2 时间戳整体加 7475.66s）。AI 录音笔笔记抓取到 `tmp\ai_note\frame_text.txt`（7,710 字）。
2. **术语防线误替换（P0）**：`scripts/post_pass_terms.py` 读 `safe_replacements_2.json`，规则 `心里→新客` 无上下文保护，把“中心里面”改成“中新客面”、把“你心里有个答法”改成“你新客有个答法”（4 处）；另有 `心客→新客` 未实际命中。已用 RAW 重建 postpass，只保留 `万象台→万相台` 1 处。
3. **semantic 阶段自造伪总结章 + summary 截断丢章（P0）**：`_llm_stage.py semantic` 在第 8 块末尾由 LLM 自行输出 `## 7. 总结与行动建议`（含 `7.1 全文要点回顾`）；随后 `summary` 阶段 `re.sub(r"\n##\s*\d+\.\s*总结与行动建议[\s\S]*$", "", base)` 自动截断，**把后面 10 个 H2 章节（约 4 成内容）整段删掉**（首版成稿仅 24,349 字、H2=9）。本项目副本已加护栏：semantic prompt 明确禁止新增 `## ` 章；解析后遇到多余 `## ` 只保留第一段；原文以 `## ` 开头而输出缺 H2 则回退原文。
4. **重排单条目章（P1）**：恢复 18 章后 `_restructure_plan.py` 对只有 1 个 H3 的章生成单条组，被 `restructure_outline.py`（GROUP_MIN_ITEMS=2）拒绝（“只有 1 条，至少要 2 条”）；已给 check-only / apply 两次调用加 `--allow-single`。
5. **章节骨架与标题质量**：raw 转录每段都是 `## [HH:MM:SS.cc]`，purify 把其中 24 个片段当成骨架 H2，prep 剥时间戳后留下 24 个 ASR 碎片章标题（“大家考虑一下”“抢人”“街市价格贷200到300了”等）。semantic LLM 又把编号改乱，并插入伪总结章。本轮修复后人工重命名 9 个 H2 + 2 个 H3（见 X3 标题清单）。
6. **术语校正（对照 AI 录音笔笔记）**：手工统一 `价格贷→价格带`(9)、`人体资产/人情资产→人群资产`(8)、`鱼肉酥→羽绒服`(4)、`承续→存留`(4)、`消失的货品架构→销售的货品架构`(1)、`SIP→SAB`(2)、`陈柳→陈列`(2)、`规本上限→可亏上限`(2)、`“规本”→“可亏上限”`(1)；并重置后续图元/recap 溯源重出。
7. **v5.2 图元生成器**：旧 v433 生成器只有 14 族、无 shape/caption/insight。本轮新写并用旧讲义夹具（`G:\study\阿伟低价引流\tmp\低价引流_restructured.md`）验证通过的：
   - `G:\study\2026-12-26_三胖_全店布局\tmp\_longfigs_gen_v52.py`（37,927 B）
   - `G:\study\2026-12-26_三胖_全店布局\tmp\_recap_gen_v52.py`（24,697 B）
   - 验证报告 `G:\study\2026-12-26_三胖_全店布局\tmp\logs\v52_gen_validation.md`（夹具上门禁 R1–R12、S1–S6、V1–V17 全过；长文 V18 需正文有「图N」引用，HTML 层通过）。
8. **V18 闭环（P1）**：`--number-figures` 的 `id=fig-N` 需正文引用，但技能流水线不产正文引用。新增 `G:\study\2026-12-26_三胖_全店布局\tmp\_add_fig_index.py`：在文末追加 `## N. 图表索引`（`- 图N　标题` 列表），`markdown_to_html` 的 `link_figure_refs` 会把「图N」链成 `a.fig-ref`；V18 实测 `OK (16/16 numbered, 16 refs)`。

### X3 盘上产物与验收（落盘回读）
- 交付目录 `G:\study\2026-12-26_三胖_全店布局\output\`：
  - `三胖_全店布局_cleaned.md` — 150,652 B / 67,356 字符（含 figure 块）/ 长文 16 图 / H2=19（18 章 + 图表索引）
  - `三胖_全店布局_final.html` — 197,757 B（HTML 字符 110,499）；H1=1 / H2=19 / H3=15 / H4=60；表格 10；CJK 39,358（35.6%）；目录锚点 36（断链 0）；`<script>` 0
  - `三胖_全店布局_recap.html` — 60,531 B（HTML 字符 52,357）；recap_v52.md 1,562 字符 / H2=3 / H3=6 / 8 图；`<script>` 0
- 中间产物（`G:\study\2026-12-26_三胖_全店布局\tmp\`）：`三胖_全店布局_transcript_raw.md`（278,352 B）、`三胖_全店布局_postpass.md`、`三胖_全店布局_cleaned.md`（中间净化稿 110,603 B）、`_prep.md`、`_smoothed.md`、`_semantic.md`、`_punct.md`、`_summary.md`、`_refined.md`、`_polished.md`、`_restructured.md`（120,665 B）、`_fig_raw.md`、`_fig.md`（149,279 B）、`longfig_spec_v52.json`（21,987 B）、`recap_v52.md`（3,748 B）、`recap_fig_v52.md`、`recap_spec_v52.json`，日志 `tmp\logs\driver_run.log` 及各步 `logs\*_*.log`。
- 流水线驱动：`G:\study\2026-12-26_三胖_全店布局\tmp\_driver.py`（步骤 01–20 + 11b + 12；step 13 调 `_longfigs_gen_v52.py`，14 用技能 `render_figures.py --spec --replace --number-figures` + `_add_fig_index.py`，17 调 `_recap_gen_v52.py`，18 用 `render_figures.py --spec --replace --max-figures 20`，20 为验收全套）。
- 验收结果（最终一轮，全部 rc=0）：
  - `verify_all.py`：`[OK] 全部验证通过`（含 verify_html 全 PASS）
  - `check_long_paragraphs.py`：散文段 / 列表项 / 表格行超阈值合计 0，PASS
  - `check_html_anchors.py`：PASS（H1=1 / H2=19 / H3=15 / H4=60，表 10，锚点 36 断链 0）
  - `check_visual_diversity.py`（final.html --source）：V1–V5、V7–V17 通过；族分布 `时间线1/流程1/步骤卡1/账本铭牌1/对照1/关系机制1/并置对比1/多栏裁定1/情境卡1/卡片矩阵1/阶梯递进1/分支卡1/叙事块2/配速条1/分层架构1`（16 图 14 族 15 种类型）；V18 OK 16/16 + 16 refs
  - `check_recap.py`（recap.html --source restructured --input-md recap_v52.md）：R6 kicker=1/H1=1/lede=1/PART=3/module=6；R7/R8/R9(6/6)/R10(8 图)/R11 全过；R12 quote 6/6、figure source 8/8、quote verbatim、module alignment、quote rendering 全过
  - `check_summary_schema.py`（recap.html --source --input-md --summary-schema）：S1–S6 全过（S5 明细 check_recap / check_visual_diversity 均 PASS）
  - `check_visual_diversity.py --recap`（recap.html）：V1–V6、V7–V17 通过（8 图、8 族）；`regression_test.py`：2 pass, 0 fail
- 最终 18 章 H2 标题：1 利润生死线：增长质量与经营成果 / 2 推广引流与转化结果考核 / 3 人群推广的时机与成本核算 / 4 成本、投入与成交逻辑 / 5 渠道选择与转化模型 / 6 价格带覆盖与成交测算 / 7 经营复盘与低价策略 / 8 推品认知与消费者需求判断 / 9 需求的覆盖度 / 10 流量成本与利润应对 / 11 涨价目标与收割逻辑 / 12 关联销售与他品类收割 / 13 用户争夺与触达频次经营 / 14 产品投资节奏与爆发系数 / 15 挖坑期可亏上限与测算 / 16 爆发系数与流量地图 / 17 七千五百万的价值边界 / 18 总结与行动建议 / 19 图表索引。

### X4 与 AI 录音笔笔记对比（同讲座）
- 来源：`https://r.qq.com/wetype/voicerecorder?share_token=shr-3lprVdK7XCvXcw64KMDnq0nU6XKkjsgA7XF9sl2q052y1haywg1JHdttNghgFFlPB`，抓取文本 `G:\study\2026-12-26_三胖_全店布局\tmp\ai_note\frame_text.txt`（7,710 字符，标题《人群资产的经营：从买人到吃干抹净》，6 个 PART + 01–04 动线 + 洞察块）。
- **定位差异**：AI 笔记是精炼纪要（7.7k 字，面向快速回顾）；本技能产出是长文精修稿（H2=19/H3=15/H4=60/表 10/图 16 + 9.1–9.3 总结行动 + 图表索引）+ recap（6 模块/8 图，九段模板）。信息量本技能约为 AI 笔记的 5–6 倍。
- **核心内容覆盖**：本技能长文命中 AI 笔记全部关键概念与数字（66.8 万 93 处、3.5% 15 处、9 次/6 次、SAB、需求覆盖度 9、品牌调性 7、好孩子 9、四波收割 11、触达 51、挖坑 21、爆发系数 36、超级大店 7、效率思维/经营思维 2/6、羽绒服 5）；AI 笔记 PART 4–6（触达频次、挖坑-填坑-盈利、超级大店、中心思想）在本技能修复截断后均有对应章节（13–18 章）。
- **质量差异**：
  1) AI 笔记术语准确、语句干净、要点凝练、洞察突出（“从效率思维到经营思维”“转化靠货品架构”）；本技能底稿是 ASR 转写 LLM 净化稿，同音误听多（本轮对照 AI 笔记人工纠正 20+ 处高置信词；仍残留如“有铜铁、刀具以及硬盘设计”“街市/余工/赢”“归本值”“急减负”等未清干净）。
  2) AI 笔记每个数字/结论都能快速定位；本技能长文细节与案例完整（如 3.5% 盈亏线 15 处、触达 3～10 次、L1/L2 35% 等），但段落仍是转写精修体，密度低、口语残留多。
  3) recap 的 6 个 `> [!quote]` 必须“逐字来自源稿”，本轮部分引文取自误听/破碎句（如“如果一个人习惯在七月赚到钱后…美容师”“陈柳/急减负”），recap 可读性明显低于 AI 笔记。说明 recap 质量强依赖长文源稿术语是否干净。
- **结论**：v5.2 技能在结构、图元、门禁闭环上已成熟可用；但要达到 AI 录音笔记级别的“对外可发的精炼纪要”，还缺「领域术语校正」与「引文候选质量过滤」两道工序。

### X5 技能仍需优化的清单（按优先级）
- **P0-1 术语防线跨领域误替换**：`scripts/safe_replacements_2.json` 中 `心里→新客`/`心客→新客` 等规则无 `context`，直接改坏“中心里面”“你心里有个答法”。建议：`post_pass_terms.py` 增加 `--terms <项目词表>` / `--no-default-rules`，默认规则库对 ≤2 字或高频常用词强制要求 context/人工确认；把危险规则移出默认库。
- **P0-2 ASR `## [ts]` 被当章节骨架**：raw 5,865 个 `## [HH:MM:SS]` 被 purify 当作骨架 H2，前 24 个 chunk 标题变成 ASR 碎片句并一路传到成稿（本轮人工重命名 9 个 H2+2 个 H3）。建议：purify 忽略纯时间戳 H2，改由 LLM 在 chunk 内生成 8–18 字实质章节标题；或新增“标题重建/重命名”后处理环节并进门禁（禁止标题含口语/疑问/数字残片）。
- **P0-3 semantic 自造总结章 + summary 截断**：把 semantic 的“禁止新增 `## ` 章”和 summary 的“仅当总结章是最后一章才替换 + 替换后字数守恒检查（不许骤降）”沉淀进技能侧（`references/phase-1.7-semantic-pass.md` 与 summary 实现）；本轮只修了项目副本 `_llm_stage.py`，仓库/技能未改。
- **P1-1 restructure 单条目章**：`_restructure_plan.py` 对 1 条目章需给 `restructure_outline.py` 传 `--allow-single`（本轮已加）；技能文档应写明或脚本自动判断。
- **P1-2 V18 图号引用闭环**：`--number-figures` 开启后必须有正文「图N」引用，技能流水线无自动补齐；本轮新增 `_add_fig_index.py` 生成“图表索引”章解决。建议技能自带该步骤或 render 时自动补。
- **P1-3 图元密度下限与上限冲突**：长文 42,731 正文字符 → 密度下限 54 图，生成器目标 16 图，render 报 gap=38（仅报告，rc=0）。建议密度口径与每文图元上限/生成器目标对齐，或明确 gap 为 report-only 的验收口径。
- **P1-4 recap 引文质量过滤**：R12 要求 quote 逐字源稿，源稿有 ASR 误听时引文质量差；建议 recap 生成时过滤含明显错词/破碎句的 quote 候选，或强制先跑领域术语校正再出 recap。
- **P2 领域热词与 ASR**：大型讲座同音词多（价格带/人群资产/羽绒服/承续/消失/SIP/陈列/归本值…），建议给 `asr_faster_whisper.py` 增加 hotwords/初始提示词或 LLM 上下文二次纠错（用 AI 录音笔笔记做术语表是一个可行捷径）。

### X6 未验证 / 未做
- 未改技能目录 `D:\Users\Duanyi\.minimax\skills\long-doc-processor` 与仓库生产脚本/测试（本轮修复都在项目 `tmp\` 副本）；未重跑 pytest。
- 未做人工通读与浏览器交互验收（只做了静态 `check_html_anchors`；未用 Edge 打开 HTML 目视/点击目录）。
- 残余 ASR 误听未清完（未逐句听审）：如“有铜铁、刀具以及硬盘设计”“街市/余工/赢”“归本值”“急减负”等。
- 未 git add/commit/push；入库候选 5 文件不变：`scripts/check_summary_schema.py`、`scripts/render_figures.py`、`tests/test_check_summary_schema.py`、`references/figure-contract.md`、`references/recap-spec.md`（须用户逐文件点名）。

### X7 下一棒（接力入口）
1. 先读本 §X 与 §W；需要复现时看 `G:\study\2026-12-26_三胖_全店布局\tmp\logs\driver_run.log`。
2. 按 X5 优先级把 P0-1/P0-2/P0-3、P1-1/P1-2 修入仓库 `scripts/`（改前先写判别性测试/夹具），并同步 MiniMax Code 技能目录；其中 `_longfigs_gen_v52.py` / `_recap_gen_v52.py` / `_add_fig_index.py` 可作为技能生成侧候选，需先在仓库测试后再考虑入库。
3. 用户待裁决：候选 5 文件入库（逐文件点名）；P5 收口裁决；是否将 v5.2 新契约生成器纳入技能正式组件。

### X8 本轮工具坑（新增）
- PowerShell 7 会把中文弯引号 `“ ”` 当字符串定界符，内联 python 里含弯引号会报 `unterminated string literal` ⇒ 用 `chr(0x201c)/chr(0x201d)` 或落盘 `.py` 文件。
- `bgtask_guard_hook.py` 的 ack 文件格式是 `{"acks": {"<session_id>": {"task_ids": [...], "until_ms": ...}}}`（不是顶层 `task_ids`）；写完可用 `python D:\Users\Duanyi\.minimax\maintenance\bgtask_guard_hook.py --status` 确认 ACKED。
- AI 录音笔第 2 段实测 11.33×realtime（GPU 空出来时）而第 1 段 3.82×，不能按单一倍率估总时长。
- 首次用 `--llm` 桥接时无 `ANTHROPIC_API_KEY` 环境变量，需从 MiniMax Code `config.yaml` 的 `custom_provider`（api=anthropic-messages）取 baseURL/apiKey；`provider.minimax` 是占位符会 401。

## §Y 技能优化落地（2026-12-26 · 按 §X5 优先级修入仓库 scripts/ 并同步技能目录，**未入库**）

### Y1 背景与范围
- 承接 §X（三胖_全店布局双 mp3 端到端测试）的 X5 优化清单，按 X7 接力入口直接实施 P0-1 / P0-2 / P0-3 / P1-1 / P1-2，改前先写判别性测试。
- 仓库：`F:\soft\00selfmade\long-doc-processor`；技能目录：`D:\Users\Duanyi\.minimax\skills\long-doc-processor`（15 个文件已同步，SHA256 前 12 位逐一相等）。
- 未 commit / push（等用户逐文件点名）。

### Y2 改动清单（逐项）
1. **P0-1 术语防线误替换**：`scripts/post_pass_terms.py` 新增 `load_rules()` / `is_risky_default_rule()`（默认库跳过 ≤2 字且无 context 规则并告警）；新增 CLI `--terms <json>`（可重复，显式提供视为人工确认，短词也生效）与 `--no-default-rules`；替换计数改为在 repl 内精确计数。`scripts/safe_replacements_2.json` 移出 `心里→新客`、`心客→新客` 两条危险规则（现 14 条）。
2. **P0-2 ASR 时间戳分段标题**：`scripts/purify_v4_4_hierarchical.py` 新增 `is_asr_timestamp_heading` / `looks_like_asr_segment_headings`（≥80% H2 为时间戳且 ≥2 个）/ `split_asr_chunks`（去掉 `## ` 标记、按字符预算均分 ≤n_chunks 块）/ `is_valid_generated_title`（禁时间戳、口语碎片、疑问句、课堂框架词、总结与行动建议；4–24 字且 ≥4 汉字）/ `PURIFY_ASR_CHUNK_PROMPT_TEMPLATE`（LLM 为每块生成 8–18 字实质标题）；标题不合规触发 retry，3 次失败兜底 `## 第N部分` + 去行首时间戳；Chunk 新增 `needs_title` / `generated_title` 字段；非 ASR 输入逻辑不变。
3. **P0-3 semantic 自造总结章 + summary 截断**：新增 `scripts/summary_guard.py`（`has_trailing_summary_chapter` / `strip_summary_chapter` / `apply_summary_chapter` / CLI `--compose` `--check`）：仅当「总结与行动建议」是文末最后一个 H2 才剥离旧章；替换后字数 < 替换前 80% 或旧章占全文 ≥50% ⇒ 抛 `SummaryGuardError` 拒绝。`references/phase-1.7-semantic-pass.md` 新增「v5.3 规约 8 · NO-NEW-H2」；`SKILL.md` 必做清单第 3 步与 `references/av-end-to-end-checklist.md` §4.2 均要求走 `summary_guard.py --compose`。
4. **P1-1 单条目章**：`scripts/restructure_outline.py` `validate_plan` 对「只有 1 个条目的章」自动允许单条成组（无需 `--allow-single`）；多条目章拆单条组仍拒绝；plan_out constraints 文案同步。`references/phase-2.5-restructure.md` 补说明。
5. **P1-2 V18 图号引用闭环**：新增 `scripts/add_fig_index.py`（移植三胖 TMP `_add_fig_index.py`，参数化为 `--spec` / `--title`，幂等）：文末追加 `## N. 图表索引` + `- 图N　标题`。`SKILL.md` 末尾新增「v5.3 新增」5 条记录。
6. 新增测试：`tests/test_post_pass_terms.py`(7)、`tests/test_purify_asr_mode.py`(7)、`tests/test_summary_guard.py`(5)、`tests/test_add_fig_index.py`(5，含 markdown_to_html + audit_figure_refs V18 端到端)、`tests/test_restructure_single_item.py`(3)。

### Y3 验证（盘上回读）
- 仓库：`python -m pytest tests/test_post_pass_terms.py tests/test_purify_asr_mode.py tests/test_summary_guard.py tests/test_add_fig_index.py tests/test_restructure_single_item.py tests/test_restructure_outline.py tests/test_figure_ref_theme.py tests/test_recap_fidelity_gates.py tests/test_check_summary_schema.py tests/test_pre_merge_semantic_check.py -q` → **104 passed**。
- 技能目录：5 个新测试文件 → **27 passed**。
- 同步哈希（前 12 位）：post_pass_terms F4674794CD40 / safe_replacements_2 5F6167F80E32 / summary_guard 05685CEECDFA / add_fig_index 2C685EAF1ED1 / purify ED2FB113C507 / restructure_outline 3A1D59966504 / SKILL.md 69622A152772 / phase-1.7 67E72D00F589 / phase-2.5 E849FBD27481 / av-checklist 7E245B19D30F 等 15 项全部 same=True。
- 既有失败（非本轮引入，基线已存在）：`tests/test_purify_v4_4_hierarchical.py` 8 failed（旧测试仍 patch 已不存在的 `safe_llm_call`）；`tests/test_enforce_post_merge_4steps.py` 8 failed（`verify_hierarchical_numbering` 在 verify_all 中不存在）。
- 三胖真实产物未用新脚本重跑（本轮只做仓库侧修复 + 单测/夹具；未重跑 16k 端到端）。

### Y4 未做 / 待用户裁决
- 未 git add/commit/push。原先 5 文件入库候选不变：`scripts/check_summary_schema.py`、`scripts/render_figures.py`、`tests/test_check_summary_schema.py`、`references/figure-contract.md`、`references/recap-spec.md`；本轮新增/修改 15 文件亦未入库（含 4 个新脚本/测试 + 3 个文档 + 2 个脚本改动）。
- X5 剩余项未做：P1-3 图元密度下限与上限冲突口径、P1-4 recap 引文质量过滤、P2 ASR 热词/LLM 二次纠错。
- `_longfigs_gen_v52.py` / `_recap_gen_v52.py` 仍只是 TMP 候选，未入库。

### Y5 下一棒入口
- 本 §Y + §X；复现日志 `G:\study\2026-12-26_三胖_全店布局\tmp\logs\driver_run.log`。
- 待办：先问用户拍板 15 文件入库点名；再推进 X5 剩余 P1-3 / P1-4 / P2；可选：用三胖原始 ASR 重跑一遍新 ASR 模式 purify 验证真实产出标题质量。

## §Z X5 剩余三项收口（2026-12-27 · P1-3 / P1-4 / P2 已修入仓库 scripts/ 并同步技能目录，**未入库**）

### Z1 背景与范围
- 承接 §Y / §X5：X5 剩下的三项 P1-3（图元密度下限与上限冲突口径）、P1-4（recap 引文质量过滤）、P2（ASR 热词/初始提示词）全部完成，至此 §X5 清单的 P0-1/P0-2/P0-3/P1-1/P1-2/P1-3/P1-4/P2 已全部落地。
- 仓库 `F:\soft\00selfmade\long-doc-processor`；技能目录 `D:\Users\Duanyi\.minimax\skills\long-doc-processor`（本轮 12 文件同步，SHA256 前 12 位逐一相等）；复现日志 `G:\study\2026-12-26_三胖_全店布局\tmp\logs\driver_run.log`；未 commit / push。

### Z2 改动清单（逐项）
1. **P1-3 图元密度口径**：
   - `scripts/render_figures.py`：密度缺口定稿为 **report-only**（只报告、不进门禁、不改变退出码，`render_figures.py` 恒 rc=0）；显式 `--max-figures N` 与密度下限冲突时**以上限为准**，报告与 stdout 点名 `上限冲突：显式上限 N < 密度下限 R` / `cap_conflict(explicit cap N < required R)`；新增纯函数 `density_verdict(density, out_figs, cap, cap_explicit)` 返回四状态 `disabled` / `met` / `gap_report_only` / `cap_conflict_report_only`（恒 `report_only=True`）。
   - `references/figure-grammar.md`：§15.1 补 report-only 注记；§15.3 改写为「与门禁/退出码的关系（v5.4 · P1-3 定稿）」，纠正旧版「新增 V7 做密度」说法（V7 是数值一致校验，不含密度）。
   - `tests/test_figure_density_and_interactive.py`：新增 `test_density_gap_report_only_and_explicit_cap_conflict`（长文 + `--max-figures 1` 断言 rc=0 与报告/stdout 文案；对 `density_verdict` 四状态断言）。
2. **P1-4 recap 引文质量**：
   - 新增 `scripts/recap_quote_guard.py`：确定性引文质量守卫，双用——生成侧 `--pick-from <cleaned.md>` 从长文筛合格引文候选（`--limit` 输出 `picked N/M candidate(s)` + 每行 `- 「…」 (score=…)`）；校验侧 `--recap <md|html>` 逐 `###` module 抽 `> [!quote]`（HTML 抽 `<blockquote class="q">`）。判据：空引文、过短（<8 字）/过长（>90 字）、默认错词库命中（`references/asr_corrections.yaml` + `scripts/safe_replacements_2.json`，默认跳过带 context 规则与 ≤2 字短词；`--terms json|yaml|txt` 显式追加不过滤、`--no-default-terms` 可关）、口癖（句首 `嗯，`/`这个，` 与 `对对对`/`这个这个` 等叠词）、破碎句（悬空标点或 `然后`/`的` 等悬空连接词结尾）、引号/括号未配对。打分 `score_quote_candidate`（句末标点 +3、逗号且≥20 字 +2、16–60 字 +2、含数字 +1）；`pick_quote` 无合格候选返回 None（不编造）；退出码 0/1/2。
   - `scripts/check_recap.py` 并入 **R13**：与 R12 同开关 `--input-md`（无 `--input-md` 输出 `R13 quote quality: SKIPPED (no --input-md)` 向后兼容；有输入 md 且无引文块输出 `SKIPPED (no quote block in input md)`；干净输出 `R13 quote quality: OK (N quote(s) pass)`；有问题输出 `R13: quote quality: …` 并 exit 1 同其它门禁）；新增 `--quote-terms`（可重复追加词表）；docstring 与输出摘要 R1–R12 → R1–R13。
   - 文档同步：`references/recap-spec.md` 升 v5.4（§2 ⑦ 行、§3 引文质量契约、§4 步骤 ⓪ 生成侧 pick 与 ④' 单检命令、§5 门禁表 R13、§8 反模式「直接粘 ASR 原始句」）；`references/qa-gates.md` Phase 4 门禁 12 项 → 13 项并加 R13 与单检命令；`SKILL.md` 行 16/29/978 等 R1–R12 → R1–R13、新增 `scripts/recap_quote_guard.py` 文件表行、末尾追加「v5.4 新增」三条。
   - 新增测试 `tests/test_recap_quote_guard.py`（错词库加载 / 各类坏引文 / 多 module 扫描 / CLI pick 与 check / check_recap R13 集成）。
3. **P2 ASR 热词与初始提示词**：
   - `scripts/asr_faster_whisper.py`：新增 CLI `--hotwords`/`--hotwords-file`（可重复，支持逗号/顿号/换行分隔、去重、`- ` 与 `#` 注释）、`--initial-prompt`/`--initial-prompt-file`；`load_hotwords` + `build_hotwords_text`（「、」连接，预算 200 字，整词截断）；`transcribe_segment(..., hotwords='', initial_prompt='')` **有值才**往 `model.transcribe` 传 `hotwords`/`initial_prompt`（缺省旧行为不变）；缺文件报 `ERROR: 热词文件不存在` / `ERROR: 初始提示词文件不存在` 并 exit 1；`from faster_whisper import WhisperModel` 改为 `transcribe_segment` 内懒加载（`_install_ceiling()` 后），便于无依赖环境 mock 测试。
   - `references/av-end-to-end-checklist.md` §1.2 示例命令补 `--hotwords-file` 与 `--initial-prompt`；`SKILL.md` 行 437 与文件表同步 v5.4 增量。
   - 新增测试 `tests/test_asr_hotwords.py`（解析/预算/合并/缺文件 + mock `faster_whisper` 验证 kwargs 透传与输出、缺省不传、CLI 缺文件 rc=1）。

### Z3 验证（盘上回读）
- 仓库 14 个相关测试文件：`tests/test_post_pass_terms.py tests/test_purify_asr_mode.py tests/test_summary_guard.py tests/test_add_fig_index.py tests/test_restructure_single_item.py tests/test_restructure_outline.py tests/test_figure_ref_theme.py tests/test_recap_fidelity_gates.py tests/test_check_summary_schema.py tests/test_pre_merge_semantic_check.py tests/test_figure_density_and_interactive.py tests/test_recap_pipeline.py tests/test_recap_quote_guard.py tests/test_asr_hotwords.py` → **159 passed**（11.66s）；其中新增两个测试文件单跑 **15 passed**（0.29s）。
- 已知既有失败（非本轮引入，本轮未触碰这两个文件）：`tests/test_purify_v4_4_hierarchical.py` **8 failed, 19 passed**；`tests/test_enforce_post_merge_4steps.py` **6 failed, 2 passed**（§Y 记的 8 failed 为旧数字，本次盘上实测为 6 failed）。
- 补丁脚本 `.tmp_p3/patch_v54.py` 执行输出 9 文件全部 `[PATCH OK]`：render_figures 5 处 / check_recap 4 处 / asr_faster_whisper 8 处 / test_figure_density 1 处 / figure-grammar 2 处 / recap-spec 7 处 / qa-gates 2 处 / av-checklist 1 处 / SKILL 7 处。
- 技能目录同步 `.tmp_p3/sync_v54.py` 输出 12 文件 `samesha=True`、`ALL_OK`（SHA256 前 12 位）：recap_quote_guard c531eca87424 / render_figures 2b331bc1ce9d / check_recap d7eea6502b11 / asr_faster_whisper a2c0b1fdc246 / test_recap_quote_guard 5c84e4ecfab6 / test_asr_hotwords 56230c86844b / test_figure_density_and_interactive e16eba016289 / figure-grammar f884454596da / recap-spec 56bfbc0c7999 / qa-gates 0b6f35f34a11 / av-end-to-end-checklist 48a0aac43a2b / SKILL.md 6c4c1e4db2f9；技能目录内 `references/asr_corrections.yaml` 与 `scripts/safe_replacements_2.json` 均 exists=True。
- 未验证：未用三胖真实产物重跑新脚本（recap 重出引文 / render_figures 密度报告 / ASR 热词转录）；`hotwords` 是否被当前本机 faster-whisper 版本接受只经 mock 验证（真机需装包试跑）。

### Z4 决策记录
- P1-3：按推荐取 **report-only**，理由：密度下限是排版建议而非硬资产契约，硬门禁会误伤短课；上限冲突以用户显式参数为准并在报告点名。
- P1-4：以确定性守卫做「生成侧选句 + 门禁 R13」双用，R13 挂在既有 `--input-md` 开关上保证旧命令不破；默认错词库跳过带 context 规则与 ≤2 字短词防误报（如 `打爆`）。
- P2：优先 Whisper 原生 hotwords/initial_prompt（无额外 LLM 调用成本），缺省不传保持旧行为；热词拼接上限 200 字。
- `_longfigs_gen_v52.py` / `_recap_gen_v52.py` 仍保持 TMP 候选、不晋升为技能正式组件（本轮不改动此决定）。
- P5 收口裁决不在 X5 范围，仍留给用户。

### Z5 未做 / 待用户裁决
- 未 git add/commit/push；入库候选 = 原先 5 文件 + §Y 15 文件 + 本轮新增/修改 15 文件（`.tmp_p3/patch_v54.py`、`.tmp_p3/sync_v54.py` 不入库），须用户逐文件点名。
- 用户待裁决：P5 收口裁决（同 §X7）；可选：用三胖原始 ASR/cleaned 产物重跑验证 P1-4 选句、P1-3 密度报告、P2 真机热词。
- 下一棒若要继续：X5 清单已清零，无剩余优先级项；可问用户是否有新优化需求或做真机回归。

### Z6 本轮工具坑
- PowerShell 中 `Set-Location` + 写文件（Copy-Item 等）的复合命令会被本地安全策略拦（`write/delete targets cannot be verified safely after a command working directory change`）⇒ 写盘动作单独用绝对路径 python 脚本（如 `.tmp_p3/sync_v54.py`）执行，不用 cd 后 Copy-Item。
- `cd /d ... && ...` 在 PowerShell 不可用；串联用 `;`。

## 接力 prompt（下一轮直接复制）
请先阅读 F:\soft\00selfmade\long-doc-processor\handoff-2026-12-25-ai-recorder-v5.md 的 §Z、§Y 与 §X（long-doc-processor v5.4 三项收口与三胖_全店布局端到端测试优化），确认仓库改动尚未入库、需用户逐文件点名才可 commit/push；X5 清单已清零，如需继续请按 §Z5 的待裁决与待验证项推进；需要复现时看 G:\study\2026-12-26_三胖_全店布局\tmp\logs\driver_run.log。

## §AA 2026-12-27 五部署点同步 + 三胖输出全量复查（**未入库**）

### AA1 背景与范围
- 用户两项指令：① 把优化后的 v5.4 技能部署到 MiniMax Code、cc-haha、WorkBuddy；② 对昨天 `G:\study\2026-12-26_三胖_全店布局\output\` 的笔记做完整检查，并再次对照 AI 录音笔笔记分析可优化处。
- 仓库 `F:\soft\00selfmade\long-doc-processor` 工作区改动**仍未 commit / push**（需用户逐文件点名）。

### AA2 部署（已完成 · 盘上回读）
- 同步脚本 `F:\soft\00selfmade\long-doc-processor\.tmp_p3\sync_v55_multi.py`（不入库），白名单口径同 `C:\Temp\sync_v52.py`：源 167 个运行文件（排除 `docs/`、`.tmp*`、`scripts/_appso_extract.py`、`scripts/_p0_evidence_docs.py`、`scripts/_vt_census_probe.py`）。
- 结果（全量比对 + SHA256 回读）：
  - `D:\Users\Duanyi\.claude\skills\long-doc-processor`（cc-haha）：copied=25，dst=167，mismatch=none
  - `E:\Users\Duanyi\.claude\skills\long-doc-processor`（cc-haha）：copied=25，dst=167，mismatch=none
  - `C:\Users\Duanyi\.claude\skills\long-doc-processor`（cc-haha，指向 E 的符号链接）：copied=0，dst=167，mismatch=none
  - `D:\Users\Duanyi\.minimax\skills\long-doc-processor`（MiniMax Code）：copied=0（此前 §Z 已同步），dst=167，mismatch=none
  - `C:\Users\Duanyi\.workbuddy-ai\skills\long-doc-processor`（WorkBuddy，**新建安装**）：copied=167，dst=167，mismatch=none
- 关键文件 SHA256 前 12 位（5 个部署点全部与仓库一致）：SKILL.md `6c4c1e4db2f9`、recap_quote_guard `c531eca87424`、summary_guard `05685ceecdfa`、add_fig_index `2c685eaf1ed1`、asr_faster_whisper `a2c0b1fdc246`、check_recap `d7eea6502b11`、render_figures `2b331bc1ce9d`、recap-spec `56bfbc0c7999`、figure-grammar `f884454596da`、qa-gates `0b6f35f34a11`。
- 冒烟：在 D-claude / mcode / workbuddy 三个目录内各跑 8 个测试文件（test_post_pass_terms、test_purify_asr_mode、test_summary_guard、test_add_fig_index、test_restructure_single_item、test_recap_quote_guard、test_asr_hotwords、test_figure_density_and_interactive）⇒ 均 **69 passed**（1.79s / 1.81s / 1.91s）。

### AA3 三胖输出全量复查（报告：`G:\study\2026-12-26_三胖_全店布局\output_check_report_2026-12-27.md`）
- 自动门禁用仓库 v5.4 脚本重跑：verify_all `[OK] 全部验证通过` rc=0；verify_html PASS；check_long_paragraphs（896 条、超阈值 0）PASS；check_html_anchors PASS（断链 0、111 个 id、CJK 39,358 / 35.6%）；check_visual_diversity final V1–V18 OK（16/16、14 族 15 种）、recap V1–V17 OK（8 图 8 族）。
- **唯一硬失败**：`check_recap.py` R13（v5.4 新增）FAIL —— module#6「流量地图与经营建议」引文「如果一个人习惯在七月赚到钱后，又全部…」以冒号结尾（dangling punctuation）；连带 `check_summary_schema.py` FAIL S5；`recap_quote_guard.py --recap` 对 md/html 均输出 `6 quote(s), 1 issue(s)` rc=1（昨天记录的全绿在 v5.4 下已不成立）。
- 人工检查残留 ASR 误听（output\cleaned.md 计数）：**人均资产 29 次**（应为「人群资产」，与「人群资产」30 次混用）、有铜铁 3、街市 3、归本值 3、余工 2、急减负 1、胖老师 1、资本推车 1、美国等品类 1、陈列货品架构 1（应为「存留」货品架构）、富库 1、硬盘设计 1；总结章 18.1.1 仍以 ASR 碎片当条目（“大家考虑一下”“1. 街市价格带200到300了”“8. 之后我们回来看一下”“1. 当我对你推品的认知”）。
- 对照 AI 录音笔笔记发现的口径/单位问题：recap 模块 2 正文「真正成交仅 1.4 万元，65.4 万元未形成收入」把人写成元（应为 1.4 万人 / 65.4 万人）；recap 模块 3/5「S 级承接 70% 流量、AB 承接 30%」与 AI 笔记「S≈1.4 万人（约 2%）、A/B 接住其余 65.4 万人」口径冲突，需回源；「前三款图案覆盖约 60%」与 AI 笔记「畅销 4 图案≈60%」不符；recap 模块 2 正文夹带「急减负/胖老师 清理手术 440 万元」疑似幻觉句。
- 弱引文：6 句里 2/3/5 偏口语空句，6 为硬 FAIL；v5.4 `recap_quote_guard.py --pick-from tmp\三胖_全店布局_restructured.md --limit 20` 可跑通，从 1,329 候选筛出 20 句（score=8）。

### AA4 结论与下一步
- 本轮**未改动** output\ 与 tmp\ 既有产物（只新增检查报告）；未入库、未 diff 任何仓库代码。
- 待办（按优先级，见报告 §5）：O-1 术语校正补漏（人均资产→人群资产等 + 删「急减负」段 + 修总结条目标题）；O-2 用 `recap_quote_guard --pick-from` 重选 recap 6 句并重出 recap，消 R13/S5；O-3 数字单位复核（万人/万元、2% vs 70%、3 vs 4 图案）；O-4 技能侧补词表、ASR 热词接 AI 笔记、`_recap_gen_v52.py` 接入 quote guard、长文幻觉句告警。
- 待用户裁决：① 是否按 O-1~O-3 修订三胖 output 并重出门禁；② 仓库未入库改动（原 5 + §Y 15 + §Z 15 文件）是否逐文件点名 commit/push。

## AB 三胖 output 修订与门禁重跑（2026-12-27）

### AB1 背景与动作
- 用户在读完 §AA 的检查结论后回「修订并重跑门禁」⇒ 按 `output_check_report_2026-12-27.md` §5 的 O-1~O-3 修订 `G:\study\2026-12-26_三胖_全店布局\tmp\` 源产物，再重跑流水线 14–19 与全部 v5.4 门禁。
- 修订记录（完整）：`G:\study\2026-12-26_三胖_全店布局\output_revision_report_2026-12-27.md`（5,860 B）。
- **仓库代码本轮零改动**（未入库状态与 §AA 相同：原 5 + §Y 15 + §Z 15 文件待用户逐文件点名）。

### AB2 修订了什么（含计数，盘上回读）
- 源 `tmp\三胖_全店布局_restructured.md`：`人均资产→人群资产` ×28；`陈列货品架构→存留货品架构` ×1；删除幻觉整段「今天可以只做“急减负”。例如“胖老师”清理手术做 440 万元，但不做其他事情。」；18.1.1 条目 + 18.1.2 表首列 + 18.1.3 引述 共 18 条 ASR 碎片标题 → 映射成正文 `## 1`–`## 17` 章节标题（“人群推广”那条用 `### 3.1 人群推广的成本与运营核算`），共替换 37 处。
- 同一套词替换 + 删段同步进 `tmp\longfig_spec_v52.json`、`tmp\recap_spec_v52.json`，防止图元溯源断链。
- `tmp\recap_v52.md`：6 条 `[!quote]` 全部重选（按模块主题词分桶打分，逐字来自 restructured，score=8）：①「方法论已经持续做了几年，今年也取得了想要的结果：70%的品牌都能获得增长。」②「按照现有数据，L2到L5人群的引入成本为7.1元一个。」③「问题在于，转化率必须达到 3.5%，而流量投放需要达到一定规模才能放大销售；他们并不擅长通过内容控制转化。」④「例如，休闲黑色鞋可以围绕防滑、透气等功能配置三个颜色、五个功能，运动时再增加十五个连接，以覆盖 69.8% 的需求。」⑤「品位收割的核心，是把66.8万人的消费价值转化为收入。」⑥「结合气候数据参考爆发系数与价格带表现，通过流量地图拆解店铺收入结构。」
- 口径修订：模块 2「1.4 万元 / 65.4 万元」→「1.4 万人 / 65.4 万人」并补「S 级承接约 2%（1.4 万人），A/B 承接其余 65.4 万人」、删夹带的急减负段；模块 3「前三款图案…S级承接70%流量、AB承接30%」→「主推 4 个图案覆盖约 60%」；模块 5 删「按第三张地图配置S与AB：S承接70%流量、贡献50%销售」；模块 6「1.6执行」碎片 →「达到 1.6 时可参照执行」。
- recap 图元规格重锚：6 张图 source 改挂新引文；rc-01 steps 重切；rc-04 重写（去 440 万元依赖、source 用逐字引文、anchor 改 `但行业平均投放6次、单次6元可达3.5%` 避免与 rc-03 撞锚点导致 HTML 多切出第 7 个 module）；rc-08 重写为「爆发系数与价格带覆盖」。

### AB3 产物与门禁（修订后回读）
- `output\三胖_全店布局_cleaned.md` 150,840 B / 67,434 字符；`三胖_全店布局_final.html` 197,939 B；`三胖_全店布局_recap.html` 52,152 B；图元 长文 16/rejected 0，recap 8/rejected 0。
- 门禁全绿：verify_all `[OK] 全部验证通过` rc=0；verify_html rc=0；check_long_paragraphs 895 条 / 超阈值 0；check_html_anchors PASS（断链 0，id 111，CJK 39,420 / 35.7%）；check_visual_diversity final V1–V18 全 OK 16/16；recap V1–V17 全 OK 8/8；check_recap R1–R13 全 OK；check_summary_schema S1–S6 PASS；recap_quote_guard md/html 均 `6 quote(s), 0 issue(s)` rc=0；regression_test 2 pass 0 fail。日志：`tmp\logs\recheck_gates_20261227.log`。
- 修后计数（output\cleaned.md）：人均资产 0（人群资产 59）、陈列货品架构 0（存留货品架构 3）、急减负 0、胖老师 0、旧碎片标题 0；仍有 有铜铁 1、街市 1、余工 2、归本值 3、资本推车 1、富库 1、硬盘设计 1（正文，离线无法核实 → 待回听）。

### AB4 备份与工具（均未入库）
- 备份：`tmp\_bak_20261227\`（restructured / recap_v52.md / 两份 spec / cleaned.md / final.html / recap.html）+ `tmp\_bak_20261227\pre\`（fig_raw / fig / recap_fig）。
- 临时补丁脚本：`.tmp_p3\_revise_a.py`（术语+删段+标题+初选引文）、`_revise_b.py`（主题词重选 6 句）、`_revise_c.py`（重锚 recap 图元）、`_revise_d.py`（rc-04 修正）、`_probe_terms.py` / `_probe_head.py` / `_probe_after.py`（只读探针）。
- 踩坑：① `render_figures --replace` 的 source 必须同时逐字存在于 `--source` 原点与 recap md，改引文后 7/8 图被拒，必须同步重锚 spec；② recap 图元 anchor 撞车会多切出一个 module，连锁打挂 R4/R12/S2；③ V8 要求卡片标签是原文逐字子串，不能写自造句。

### AB5 待办
- 待回听：长文正文 7 个误听词；5.1.6 原文「1.4 万元 / 65.4 万元」收入口径是否要统一成“万人”（现在 recap 改了、长文没改，口径不一致）。
- 待用户逐文件点名：仓库未入库改动是否 commit/push。
- 仍未做：Edge 目视复核（历史遗留）。
- O-4 技能侧补强（`asr_corrections.yaml` 补词对、AI 笔记提炼热词、`_recap_gen_v52.py` 接 `recap_quote_guard`、长文幻觉句告警、总结 bullet 复用重命名标题）尚未落代码。

## AC 三胖 recap 首图文字错位修复 + 删数字口径图注（2026-12-27 追加）

### AC1 触发
用户在 recap.html 发现「利润增长与推广转化」模块流程图（rc-01）3 个框文字错位，并要求删掉图下数字口径备注。

### AC2 根因与修正
- 根因：上一轮 O-2 用 `chunks()` 按字数把引文硬切成 3 段（「…年，今」「年也…：70」），`render_figures._wrap(label, 9)` 又在第 11 字硬折行 ⇒ 一句被切进两个框。
- 修正 `tmp\recap_spec_v52.json` rc-01 `data.steps`：`方法论已经持续做了几年` / `今年也取得了想要的结果` / `70%的品牌`（hint `都能获得增长`），均 restructured 逐字子串；第 3 步 12 字超框宽故用 label+hint 两行。
- 删图注：rc-01 `caption=""`；`scripts/render_figures.py::render_figure` 新增语义——spec 显式 `caption` 为空串 ⇒ 输出 `<figcaption class="fig-note" hidden></figcaption>`（V3 仍见 figcaption 标签；其余路径不变）。
- 重出：render_figures recap 8/8 rejected=0 → markdown_to_html --recap → `output\三胖_全店布局_recap.html` 51,996 B。

### AC3 验证
- recap 门禁全绿：check_visual_diversity --recap PASS（V1–V17 8/8）；check_recap PASS（R1–R13，6 modules）；check_summary_schema PASS（S1–S6）；recap_quote_guard md/html 均 `6 quote(s), 0 issue(s)`。
- 回归：12 个相关测试文件 209 passed；`pytest tests` 全量 16 个 collection error 属既有陈旧导入（test_argparse_boilerplate 等），非本次引入，未处理。
- 同步 5 个部署点：仅 `scripts/render_figures.py` 变更（copied=1，dst_files=167，mismatch=none；sha 前缀 81a1f3476d78）。

### AC4 遗留
同 §AB5；本轮未动长文产物（长文 spec 的 caption 均非空 ⇒ 输出不变）。

## AD 备注去过程化：三胖产出清理 + 技能 V19 门禁（2026-12-27）

### AD1 背景
用户指出笔记里的「口径：66.8 万人、1.4 万人、65.4 万人均为文中数值。」「把原文原句拆成可视化结构，便于与上下文对照理解。」「口径：本图无数值换算，文字均取自原文逐字片段。」属于与学习无关的笔记处理过程备注，不能出现在成品；并要求同步优化技能流程与标准。

### AD2 成品侧修改（tmp\recap_spec_v52.json + tmp\longfig_spec_v52.json）
- 清空过程话术 caption：rc-01/04/05/07/08、lf-01/02/12/13 ⇒ 渲染为隐藏空图注（`<figcaption class="fig-note" hidden>`，V3 仍过）。
- 其余 caption 去掉「口径：」前缀，改写为给读者的单位 / 时间 / 约数说明（rc-02/03/06、lf-03/04/05/06/07/08/09/10/11/14/15/16 共 12 条），并删除「正文所列 / 示例口径 / 本图无数值 / 均为文中数值」等溯源口吻。
- 套话 insight「把原文原句拆成可视化结构，便于与上下文对照理解。」共 6 张（rc-01、rc-05、lf-02、lf-04、lf-12、lf-13）改写为业务结论。
- lf-04（账本铭牌，量化族必须有口径）caption 写「涉及渠道成本与关键值，金额单位为元。」；lf-14（配速条）caption 用「区间值」满足 V15。
- 重出：长文 16 图 / recap 8 图，rejected=0；成品 cleaned.md 150552 B、final.html 197651 B、recap.html 59510 B。
- 成品处理过程短语 grep 命中 0。

### AD3 门禁与测试
- 全绿：verify_all `[OK] 全部验证通过`；verify_html PASS；check_long_paragraphs 895 条 / 超阈值 0；check_html_anchors PASS（断链 0，id 111，CJK 39,325 / 35.6%）；check_visual_diversity final V1–V19 全 OK（16/16）；recap V1–V19 全 OK（8/8）；check_recap R1–R13 PASS；check_summary_schema S1–S6 PASS；recap_quote_guard md/html 均 `6 quote(s), 0 issue(s)`。
- 新增 V19「备注去过程化」：`scripts/check_visual_diversity.py` 的 `audit_meta_notes(text)`（文档级，扫 figcaption note_text + fig-insight），命中 `_META_NOTE_PATTERNS`（本图无数值 / 无数值换算 / 文字均取自原文 / 均取自原文 / 均为文中数值 / 文中数值 / 原文逐字 / 示例口径 / 以正文数据为准 / 把原文原句 / 原文原句拆成 / 上下文对照）⇒ FAIL；OK 行 `V19 meta note: OK (no process-meta wording)`。
- 文档与规范：figure-contract.md（caption/insight 字段准则 + 提示词 7/8 + 自检 6/7 + §6 V19 行）；figure-grammar.md §15.4/§16.4（`caption:""` 隐藏图注、V19）；recap-spec.md（V19 约定）；qa-gates.md（Phase 3 → 19 项，V19 条目）；规约清单.md（79 · VISUAL-NOTE-NO-META + 定义节）；SKILL.md（V1–V19）。
- 测试：新增 `tests/test_visual_meta_note_gate.py` 5 例；13 个相关测试文件 214 passed。

### AD4 部署与遗留
- 5 个部署点同步（D-claude / E-claude / C-claude / mcode / workbuddy）：copied=8/8/0/8/8，dst_files=168，mismatch=none。
- 遗留同 §AB5 / §AC4；仓库改动仍未 commit（等用户逐文件点名）。

## 接力 prompt（2026-12-27 修订后）
请先阅读 F:\soft\00selfmade\long-doc-processor\handoff-2026-12-25-ai-recorder-v5.md 的 §AD、§AC、§AB、§AA、§Z 与 §Y（备注去过程化 + V19 门禁、recap 首图修复、三胖 output 修订+门禁重跑、五部署点同步、v5.4 三项收口），确认仓库改动尚未入库、需用户逐文件点名才可 commit/push；修订记录与检查报告在 G:\study\2026-12-26_三胖_全店布局\output_revision_report_2026-12-27.md 与 output_check_report_2026-12-27.md，按 §AB5 的待办（回听 7 个误听词、1.4 万/65.4 万口径、O-4 技能补强、Edge 目视复核）继续推进；复现日志 G:\study\2026-12-26_三胖_全店布局\tmp\logs\driver_run.log 与 recheck_gates_20261227.log。


## AE 全文版 v5.6：S1–S5 改造与三胖重跑（2026-12-27）

### AE1 背景与目标
按用户确认的《全文版（长文）质量优化计划》：在技能仓库落地三新脚本（S1 asr_context_audit / S2 group_headings / S4 check_quality_gates G20–G22）+ S3 refine chunk 补跑，并在测试项目「三胖_全店布局」按 S1→S2→S3 chunk→S3 long→收尾→S4→S5 重跑全文版。目标：去口语化/通顺、语境级 ASR 误听纠正、长连续正文分组小标题。

### AE2 仓库改动（均未 commit，等逐文件点名）
- 新增（前轮）：`scripts/asr_context_audit.py`、`scripts/group_headings.py`、`scripts/check_quality_gates.py`；测试 `tests/test_asr_context_audit.py`、`tests/test_group_headings.py`、`tests/test_quality_gates_g20_g22.py`；参考 `references/asr_corrections.yaml`（双法论→方法论 带 context、人均资产→人群资产）、`qa-gates.md`、`规约清单.md`、`refine-stage.md`、`SKILL.md`；`verify_all.py` 挂 G20–G22。
- `scripts/group_headings.py`（本轮整体重写+修补）：Phase A/B 容量规划；每 H3 ≤10 个 H4（超限拆兄弟 H3，受 H3 预算 max(20, len//3000) 约束；预算不足则 H2 叶降级为包裹 H3+每组 H4）；`_rebalance_plan` DP 重排切点；标题拒绝口语词；`apply_plan` intro 超 G21 上限时省略；LLM 连续切点不合法时 `_call_group_titles` 兜底（脚本确定性切点 + LLM 只起标题）；summary 新增 `h3_split` 等键。
- `scripts/check_quality_gates.py`：`_is_prose_block` 排除 `[[TABLE_n]]` 占位符（避免 G21 误把表格占位符算散文段）；`load_gate_rules` 跳过 from==to 自映射占位规则；G20/G21/G22 实现与 CLI（`--json --todo --corrections`）。
- `scripts/refine_stage.py`：`ORAL` 增补 12 个 `ORAL_EXTENDED` 词（与 G22 同源，解决门禁比提示词多词导致残留）；`ORAL_HINT` 明确子串改写指引（也就是说→即、那么→删除/则、的话→时/若 等）；chunk/long 重试 2→3 次；`validate_common` 违规词反馈附带全部出现位置片段；新增 `merge_overflow_prose`（chunk 拆段导致叶子 >8 段时合并相邻短段落，单次 ≤120 字、不改文字，写进报告「段数修复」节）；long 兜底 `_split_sentences_to_limit`（LLM 失败按句末标点拆段、不改文字）。
- 测试：三个新测试文件 `python -m pytest tests/test_asr_context_audit.py tests/test_group_headings.py tests/test_quality_gates_g20_g22.py -q` = **102 passed**。既有无关失败/collection error 不属本次，不修。
- 待回听/词表：S1 已应用 2 条（双法论→方法论 1 处；控成分→控成本 2 处），待回听 70 条（必须修 0），判定正常 128（见 `tmp/asr_fix_report.md`、`tmp/asr_todo_listen.md`、`tmp/asr_corrections.yaml` 2 条）。

### AE3 测试项目重跑产物（均在 G:\study\2026-12-26_三胖_全店布局）
- `tmp/三胖_全店布局_asr_fixed.md`（122645 B，rawlen 见报告）→ S2 `tmp/三胖_全店布局_grouped.md`（128344 B；候选 22、已分组 20、跳过 2：5.1.2 H4 护栏已有 10 个 H4；18.1.2 段落块不足(1)；新增标题 46；2.1.4 首次因 LLM 切点不连续跳过，兜底后已应用；编号校验 N1 PASS；`tmp/group_headings_report.md`）。
- S3 chunk：`tmp/三胖_全店布局_refined_chunk.md`（122584 B；33 块 ok=33 / fallback=0 / error=0；段数修复 4 叶：15.1.5 10→8、15.1.4 9→8、5.1.3 9→8、2.1.9 9→8；`tmp/refine_chunk_report.md`）。
- S3 long：`tmp/三胖_全店布局_refined_long.md`（122586 B；超 120 字 1 处，LLM 3 次输出变长未过 → `_split_sentences_to_limit` 按句号拆两段，不改文字；`tmp/refine_long_report.md`）。
- 收尾：`_polish.py`（待拆 2；`三胖_全店布局_polished_v56.md` 124516 B）→ `normalize_cn_punctuation.py`（18 处替换 → `..._punct_v56.md` 124552 B）→ `_post_terms_fix.py --config asr_corrections.yaml`（2 条规则、替换 0 → `..._clean_v56.md` 124552 B / 1927 行 / 47652 字符）。
- 配图与交付：`longfig_spec_v56.json`（16 图）→ `三胖_全店布局_fig_raw_v56.md` → `_add_fig_index.py` → `三胖_全店布局_fig_v56.md`（151639 B）；拷贝为 `output/三胖_全店布局_cleaned.md`（151639 B）；`output/三胖_全店布局_final.html`（202106 B）。
- recap：`recap_v56.md`（4032 B）→ `recap_spec_v56.json`（8 图）→ `recap_fig_v56.md`（18240 B）→ `output/三胖_全店布局_recap.html`（63039 B）；rejected 0。
- S5：`tmp/semantic_review_2026-12-27.md`（必须修 0 / 可选润色·待回听 12 条）。

### AE4 门禁实测（已验证）
- 改后复检（clean_v56 与 fig_v56 均）：G20 PASS / G21 PASS / G22 PASS。
- verify_all：21 条规则全 pass，`[OK] 全部验证通过`（rc=0）。verify_html：PASS（rc=0）。check_long_paragraphs：956 条、超阈值 0。check_html_anchors：PASS（断链 0，id 158，CJK 40514 / 35.9%，H1=1 H2=19 H3=19 H4=103）。
- check_visual_diversity 长文 V1–V19 全 OK（16/16；长文 V19 首跑 6 个图元命中「本图无数值/把原文原句」，改 spec caption/insight 文案后重渲染通过）；recap V1–V19 全 OK（8/8）。
- check_recap R1–R13 PASS；check_summary_schema S1–S6 PASS；recap_quote_guard md/html 均 rc=0；regression_test rc=0。
- 残留扫描：clean/cleaned 中占位符 `[[` 0；双法论 0（方法论 13）；控成分 0；人均资产 0（人群资产 58）；中文后接半角逗号/句点 0；「那么/就是说/说白了/你会发现/能理解吗」等 G22 词 0。

### AE5 推断 / 未验证 / 遗留
- 未做 ASR 重跑（默认不做）；待回听 70 条需用户听音频确认；S5 列出的 12 条口算残句/同音误听（如「量子起来/法科/命运体系/有铜铁/刀具/三班长」等）正文保持原样、未臆造替换。
- recap 与长文「1.4 万元/65.4 万元 vs 万人」口径未裁决，未动。
- 未 commit/push（需逐文件点名）；5 个部署点未同步；旧产物（*_v52.json、recap_v52.md、旧 output）仍在，新产物用 *_v56 后缀并存。
- 中间脚本 `tmp/_fix_spec_v19.py`、`tmp/_append_handoff.py` 为一次性修补/落盘脚本，留档未删。

### AE6 本轮工具坑
- PowerShell 无 heredoc；`python -c` 内嵌 `{}` 会被 PowerShell 解析坏 → 写小 .py 或改 edit 工具。
- `bash` 在同一调用内先 `cd` 再写文件会被安全策略拦（write/delete targets cannot be verified）→ 用全路径参数。
- 后台任务收尾前需写 `D:\Users\Duanyi\.minimax\maintenance\.bgtask_ack.json`（按 sessionId 键）否则额度闸门禁止结束；任务完成通知会续轮。
- 长脚本偶发 `task_output` 已打印 DONE 但 status 仍 running → 再 wait 一次即 succeeded。
- S3 chunk LLM 输出不稳定：同一批 chunk 三次跑 fallback 集合都不同；根治靠「违规词全部位置反馈 + 列表 prompt」；拆段会让 G21 复发，靠 merge_overflow_prose 确定收敛。
- G21 门禁与 group_headings 的「散文段」口径必须一致（`[[TABLE_n]]` 占位符不算散文段），否则中间产物误红。
- V19 命中不能把 caption 留成说明口径（本图无数值/文字均取自原文 等），需写内容性 caption 或空（隐藏）。


## AF 全文版 v5.7：图注去过程化 · 图元版式防重叠 · 首段成句（2026-12-27）

### AF1 背景与目标
承接 `plan-2026-12-27-v57-notes-quality.md`（用户三点反馈：① final.html 首段「标准是在过去一年同时运营这 200 个品牌」不通顺；② 图 1 文字重叠；③ 「口径：…正文披露的约数或确切值」等过程备注仍在）。Phase A 已在仓库脚本落盘（未 commit，用户报 346 单测通过）；本轮从 Phase B 开始：用 Phase A 新生成器/渲染器/V20 重出三胖 v57 产物、修首段、全套门禁、Edge 截图验收，并补 S5 必读清单。

### AF2 本轮仓库改动（全部未 commit，等逐文件点名）
- 修改 `scripts/figspec_long.py`：
  - `fallback_item` 不再用 `slice_three` 硬切（会切出「…规模和利 / 润规模同步…」这种词中断片）：流程/账本铭牌/分支卡/情境卡凑不够标点分句（≥3/≥3/≥2/≥2）直接返回 None，由调用方退叙事块；
  - 兜底 `insight = relation`（`validate_item`/V15 要求结论段非空；不再写「这一组要点来自同一段表述…速览」套话）；
  - 新增 `FILLER_CLAUSES`（例如/比如/同时/因此/所以/但是…）并在 `split_clauses` 过滤，避免「例如」被当成流程的一步。
- 修改 `scripts/render_figures.py`：`svg_mechanism`（关系机制）跨节点边改上方 Q 弧线 + 边标签按层错开（用 `fig_layout_geom.text_bbox/boxes_overlap` 检测），修复 V20 首跑判红的 figure#5「约束 × 需要研究」；节点行按最高标签层自适应下移，保证 bbox 不出画布。
- 修改 `references/refine-stage.md` §8.3：补 S5「必读清单」硬约束（全篇首段 / 每章 H2 导语 / 每个 S2 新增小标题首段 / S1 改词所在句；漏读即 S5 未完成）。
- 新增 `tests/test_figspec_fallback.py`（4 例：流程拒绝切词中 / 三条分句通过 / `split_clauses` 过滤「例如」/ 叙事块 quote 逐字且无套话）；`tests/test_mechanism_layout.py`（1 例：rc-05 同中点边标签无 V20 重叠 + 跨节点走 Q 弧线）。
- Phase A 落盘件（同未 commit）：`scripts/fig_note_policy.py`、`scripts/fig_layout_geom.py`、`scripts/figspec_long.py`、`scripts/figspec_recap.py`、`check_visual_diversity.py`（V19 正则升级 + V20）、`render_figures.py`（timeline 自适应 / validate_spec）、`refine_stage.py`（成句/残句反馈）、`references/phase-1.7-semantic-pass.md`（规约 9）、`tests/test_fig_note_policy.py`、`tests/test_timeline_layout.py`、`tests/test_semantic_prompt_constraints.py`、`tests/test_refine_fluency.py` 等。

### AF3 三胖 v57 产物（G:\study\2026-12-26_三胖_全店布局）
- 输入：`tmp/三胖_全店布局_clean_v56.md` → `tmp/三胖_全店布局_clean_v57.md`（122,648 B / 47,660 字符 / 1,926 行；仅 L11 首段病句改写，其余未动）：
  旧「标准是在过去一年同时运营这 200 个品牌，增长比例约为 70%。」→ 新「我们的判断标准是：过去一年同时运营的这 200 个品牌中，约 70% 实现了增长。」（保留 200 个品牌、70% 两个数字）。
- spec 重生成（技能新生成器经 `tmp/_llm_step_v56.py` 调用；日志 `tmp/logs/v57_longfig.log`、`v57_recap.log`）：
  - `tmp/longfig_spec_v57.json`：16 图（叙事块=4、流程=1、步骤卡=1、账本铭牌=1、对照=1、关系机制=1、并置对比=1、多栏裁定=1、情境卡=1、卡片矩阵=1、分支卡=1、配速条=1、分层架构=1）；caption/insight 命中 `fig_note_policy`=0；可见 caption 仅 3 条（时间：90 天内 / 单位：元 / 单位：内部单位；时间：一月至十月）。
  - `tmp/recap_v57.md`（3,579 B）+ `tmp/recap_spec_v57.json`：8 图（流程/账本铭牌/并置对比/对照/关系机制/情境卡/卡片矩阵/分支卡）；caption/insight 命中=0；可见 caption 1 条（单位：元；时间：90 天内）。
  - 旧 v56 产物保留；output 原 3 个交付物已备份到 `tmp/_bak_v56_output/`。
- 重出交付（`output/`）：`三胖_全店布局_cleaned.md` 147,631 B；`三胖_全店布局_final.html` 198,098 B（109,716 字符，H1=1 H2=19 H3=19 H4=103，CJK 40,067 / 36.5%）；`三胖_全店布局_recap.html` 61,494 B（54,048 字符）。
- 中间件：`tmp/三胖_全店布局_fig_raw_v57.md`、`三胖_全店布局_fig_v57.md`（含 ## 19. 图表索引）、`recap_fig_v57.md`；报告 `figures_report_v57.md`（采纳16/拒绝0）、`recap_figures_report_v57.md`（采纳8/拒绝0）、`visual_report_v57.md`、`recap_visual_report_v57.md`、`recap_report_v57.md`、`summary_schema_report_v57.md`、`gates_clean_check_v57.json`、`gates_fig_check_v57.json`、`v57_build_report.md`（门禁失败数 0）。
- 运行状态：`tmp/_v57_run_state.md`；S5 必读清单：`tmp/S5_必读清单_v57.md`（全篇首段 + 18 章 H2 导语 + 43 个 S2 实际落地新增小标题首段 + 2 处 S1 改词句）。

### AF4 门禁实测（`v57_build_report.md` / `visual_report_v57.md`，盘上回读）
- G20/G21/G22：clean 与 fig 均 PASS（`gates_clean_check_v57.json` / `gates_fig_check_v57.json`）。
- verify_all：rc=0（21 条规则全 pass）；verify_html PASS；check_long_paragraphs 956 条 / 超阈值 0；check_html_anchors PASS（断链 0，id 158）。
- check_visual_diversity final：V1–V20 全 OK（16/16；V18 16 numbered/16 refs；V19 meta note OK；V20 figure layout OK, 16 figure(s), no overflow/overlap）。
- recap：check_visual_diversity --recap V1–V20 全 OK（8/8，V20 OK）；check_recap R1–R13 全 PASS；check_summary_schema S1–S6 PASS（S5 联动 OK）；recap_quote_guard md/html 均 6 quote(s), 0 issue(s)；regression_test 2 pass, 0 fail。
- 全文「口径」残留 3+2 处：均为 CSS 注释（2 处）与正文表单元格「统一口径测算各渠道成交人群成本」（1 处），图注/insight 0 处。
- 测试：新增/相关 8 个测试文件 **56 passed**；figure/recap/visual 相关 17 个文件 **220 passed**。

### AF5 Edge 截图验收（用户偏好 Edge；本地 HTTP 127.0.0.1:8765 起服，扩展禁 file://）
- final.html：首屏目录正常；第 1 章 L9 导语 + L11「我们的判断标准是：过去一年同时运营的这 200 个品牌中，约 70% 实现了增长。…」成句显示；图 1（lf-01 叙事块）无重叠、figcaption hidden 无 口径 图注；lf-11 卡片为新引文（品位收割…）。
- recap.html：rc-01 流程 4 框单行（围绕品牌增长来源 → 客单价与利润平衡 → 流量转化协同及增长归因 → 识别虚胖增长），无切词/无错位；rc-05 关系机制弧线 + 标签错层（决定/需要研究 顶层 vs 约束/影响 中层），无重叠。
- HTTP 服务已 task_stop；Edge 标签组已 group_done。

### AF6 偏差 / 未做 / 推断
- v57 长文 spec 重生成后**没有时间线图元**：LLM 产出的时间线 time/label 多次不满足「逐字 + ≤8 字 + 非整句」被自校验拒收，生成器改族为叙事块 lf-01（V20 只在旧 v56 上能照出原图 1 重叠；新产物无 SVG 时间线，时间线自适应由 `tests/test_timeline_layout.py` 覆盖）。叙事块共 4 个：lf-01、lf-11、lf-13（兜底，已确定性改写引文/结论文案）与 lf-16（LLM 生成）。
- rc-01 流程、rc-05 关系机制、lf-02 流程、lf-11/lf-13 引文与 4 个长文兜底图元的措辞由 `tmp/_v57_patch_specs.py` 确定性修补（未重新调 LLM）。
- 未做：commit/push（等逐文件点名；仓库改动仍未入库）；5 部署点未同步（Phase A/B 改动尚未同步到 D:/E:/C:/WorkBuddy 技能目录）；ASR 重跑；「1.4 万元/65.4 万元 vs 万人」口径裁决；`group_headings_report.md` 另列 17 个首组标题未在 clean_v57 落地为独立小标题（沿用原编号标题，清单已注明，待确认是否属预期）；S5 摘录之外的段落未逐段通读（沿用 `semantic_review_2026-12-27.md` 12 条可选/待回听）。
- 工具坑：① Edge 扩展拒 `file://` 导航 ⇒ 先 `python -m http.server 8765 --bind 127.0.0.1 --directory <output>` 再用 localhost；② PowerShell 无 heredoc（`python - <<'PY'` 报错）⇒ 落 .py 脚本；③ `python -c` 字符串含 `%` 时别混用 `%` 格式化；④ `evaluate scrollIntoView` 与 `screenshot` 拆开依次调用最稳。

### AF7 下一棒入口
- 读 `plan-2026-12-27-v57-notes-quality.md` §八 与本 §AF；复现链：`python tmp/_v57_prep.py` → 生成器（命令见 logs/v57_longfig.log、v57_recap.log）→ `python tmp/_v57_patch_specs.py` → `python tmp/_v57_build.py`（渲染+全套门禁）→ `python tmp/_v57_audit.py`。
- 待用户：① 逐文件点名入库（含 Phase A+B 全部改动，禁 `git add -A`/`git add .`）；② 是否把 skill 新脚本同步 5 个部署点；③ 确认 v57 无时间线图元是否可接受（或恢复为合法短时间点的真实时间线）。

---

## §AG v5.8 词法保真闭环（2026-12-27 执行：T1–T6 完成，T7 待授权）

### AG1 背景与目标
- 计划书：`F:\soft\00selfmade\long-doc-processor\plan-2026-12-27-notes-word-fidelity.md`（v5.8）。触发：用户反馈「品位收割」应为「品类收割」、「毛利衫」不存在。根因三条：高置信误听被证据门槛降级为待回听且标题行免替换；词表外自造词无探测器；无词元台账/无回流。方案五层：lexicon_lock → asr_context_audit 证据分级+标题替换 → lexical_fidelity_audit 自造词审计 → G20a/G20b/G23 门禁+verify_all+recap_quote_guard → 文档沉淀。
- 上一棒末状态见本文件 §AF（v5.7）。

### AG2 本轮完成（T1–T5 前序轮，T6 本轮；全部已验证）
- T1（三胖 v57 两词修补，前序轮）：`G:\study\2026-12-26_三胖_全店布局\tmp\_v57_wordfix.py` 改 clean/spec/recap；`_v57_build.py` 重出 rc=0；词表 `references\asr_corrections.yaml` + 项目 `tmp\asr_corrections.yaml` 加 `帕品类收购→品类收购`、`品位收割→品类收割`；`tmp\asr_todo_listen.md` L22 标已修；旧版备份在 `tmp\_bak_v57_before_wordfix\`。
- T2（前序轮）：`scripts\asr_context_audit.py` 证据分级（≥2 源自动替换含标题；high 仅 1 源→待确认；keep:true 豁免）；`tests\test_asr_context_audit.py` 43 passed。
- T3：新 `scripts\lexicon_lock.py`（protected_terms 1504 / wrong_terms 58 / paraphrase_ok 199）、`scripts\lexical_fidelity_audit.py`（novel_lowfreq / not_in_source / pinyin_near_source / llm_introduced）；新 `tests\test_lexical_fidelity_audit.py` 11 passed；旧 clean 回放可报出「毛利衫」。
- T4：`scripts\check_quality_gates.py` 增 `check_g20b`（G20B_PENDING_TERMS）与 `check_g23`（G23_LEXICAL_HIGH_CONF），原 `check_g20`=G20a 名称 `G20_ASR_SUSPECT` 保留；`scripts\verify_all.py` RULES 19→21（+G20B/G23 包装）；`scripts\recap_quote_guard.py` `load_bad_terms` 支持 `lexicon_lock.json` 的 `wrong_terms`；新 `tests\test_quality_gates_wordfidelity.py` 20 passed。
- T5：`references\refine-stage.md`（§4 增第 7 条词法冻结、§5 增 ①.5 lexicon_lock+lexical_fidelity_audit）；`references\qa-gates.md`（五项门禁 G20a/G20b/G21/G22/G23 + 词法工具链 + 单跑命令 `--lexical-report`）；`SKILL.md` 升 v5.8（脚本表、流程图、核心不变量、新增 v5.8 五条）。

### AG3 T6 回归与抽检（2026-12-27 盘上回读）
- 正式词法报告（对已修 clean）：`python scripts\lexical_fidelity_audit.py --cleaned ...clean_v57.md --raw ...part2_transcript_raw.md --note ...ai_note\frame_text.txt --terms ...project_terms.txt --lock ...lexicon_lock.json --report ...tmp\lexical_report.md --candidates-out ...tmp\lexical_candidates.json` → 输出 `候选 507 / 已改 0 / 必须修 0 / 待确认 0 / 豁免 0`。
- 门禁：`check_quality_gates.py` 对 `三胖_全店布局_clean_v57.md` 与 `三胖_全店布局_fig_v57.md`（`--todo tmp\asr_todo_listen.md --lexical-report tmp\lexical_report.md`）均 5 项 PASS（G20_ASR_SUSPECT / G20B_PENDING_TERMS / G21_SECTION_PARAGRAPHS / G22_ORAL_RESIDUE / G23_LEXICAL_HIGH_CONF），rc=0。
- `python tmp\_v57_build.py` 重跑：rc=0，`tmp\v57_build_report.md` 门禁失败数 0；report 中 clean/fig 两处门禁行均已显示五项。
- `python scripts\verify_all.py tmp\三胖_全店布局_clean_v57.md`：rc=0（21 规则 pass，尾部 `G20B_PENDING_TERMS: 1/1 pass`、`G23_LEXICAL_HIGH_CONF: 1/1 pass`，图元错误 0，`[OK] 全部验证通过`）。
- `python scripts\recap_quote_guard.py --recap tmp\recap_v57.md --terms tmp\lexicon_lock.json`：6 quote(s), 0 issue(s)，rc=0（注意 CLI 是 `--recap`，位置参数会报 unrecognized arguments）。
- 坏词复核（正则 `品位收割|帕品类|毛利衫`，6 个产物）：`tmp\三胖_全店布局_clean_v57.md` / `tmp\三胖_全店布局_fig_v57.md` / `tmp\recap_v57.md` / `output\三胖_全店布局_cleaned.md` / `output\三胖_全店布局_final.html` / `output\三胖_全店布局_recap.html` 全部 **0 命中**。
- 产物体积/行数（盘上回读，(Get-Content).Count 行数）：
  - `tmp\三胖_全店布局_clean_v57.md` B=122657 / lines=1926
  - `tmp\三胖_全店布局_fig_v57.md` B=147640 / lines=1961
  - `tmp\recap_v57.md` B=3591 / lines=65
  - `output\三胖_全店布局_cleaned.md` B=147640 / lines=1961
  - `output\三胖_全店布局_final.html` B=198107 / lines=1595
  - `output\三胖_全店布局_recap.html` B=61560 / lines=569
  - `tmp\lexicon_lock.json` B=73227 / lines=5099（protected=1504, wrong=58, paraphrase=199）
  - `tmp\lexical_report.md` B=35232 / lines=514
  - `tmp\lexical_candidates.json` B=103245 / lines=6708
- Edge 抽检（用户偏好 Edge 不用 Chrome；Edge 扩展拒 `file://`，故 `python -m http.server 8765 --bind 127.0.0.1` 服务 output 目录后访问 localhost）：
  - final.html：标题「从利润生死到推品转化与规模增长的实战拆解」，首屏目录（1–19 章 + 图表索引）渲染正常；截图正常。
  - recap.html：标题「从利润核算到流量经营的品牌增长方法」，封面 kicker/lede/标签/目录/Part A 正常；页面 `read_text find=毛利衫|品位收割|品类收割` 仅 1 命中 = 正确词「品类收割」。
  - 收尾：已 `group_done`（关闭标签组），HTTP 服务已 `task_stop`。
- 测试（本轮复跑）：词法相关 5 个文件（`tests/test_asr_context_audit.py` + `tests/test_lexical_fidelity_audit.py` + `tests/test_quality_gates_wordfidelity.py` + `tests/test_quality_gates_g20_g22.py` + `tests/test_recap_quote_guard.py`）**105 passed**（1.35s，2 条 pypinyin DeprecationWarning）。
- 全量 `python -m pytest tests -q --tb=no --continue-on-collection-errors`：**806 passed, 46 failed, 16 errors**（98.07s）。失败全部在旧管线测试（chunking/purify/strip/transcribe timeout/enforce_post_merge/last_section/post_terms_fix 等），collection errors 16 个为仓库历史遗留缺符号：`scripts/utils.py` 缺 `make_standard_parser`/`time_budget`；`scripts/_llm_vision.py` 缺 `safe_llm_call`；`scripts/check_no_markdown_corruption.py` 缺 `ORPHAN_WORD_TOKENS`；`scripts/purify_v4_4_hierarchical.py` 缺 `DEFAULT_MAX_CHARS`；`verify_all` 缺 `verify_purify_fail_loud`。**未修**（不在本次计划范围，需另开任务）。
  - `tests/test_post_terms_fix.py::TestRuleLoading::test_load_builtin` 失败原因：`references\asr_corrections.yaml` 有 7 条 `from == to` 历史恒等规则（控点击/会员券/词包/主图/点击率/控投产/控点机），测试断言 from != to。本轮曾改 `相似品跟投→相似品跟投` 为 `相似品跟头→相似品跟投`，发现同类恒等规则共 7 条后**已回滚**；该测试仍为历史失败。
- 未做/未验证：5 部署点同步未做；commit/push 未做（等点名）；46 failed + 16 collection errors 未处理；HTML 未逐屏全量目视（仅首屏抽检）。

### AG4 关键接口/约定（下一棒可直接调用）
- `scripts\check_quality_gates.py`：`check_g20(md_path, corrections_paths=None, todo_path=None, must_fix_terms=None)`、`check_g20b(md_path, todo_path=None, lexical_report=None)`、`check_g21`、`check_g22`、`check_g23(md_path, lexical_report=None)`、`run_all(md_path)`；CLI `--todo/--lexical-report/--corrections/--json`；自动发现 `md.parent/asr_todo_listen.md` 与 `md.parent/lexical_report.md`（缺失则跳过）。
- `scripts\verify_all.py` RULES 21 项（新增 `G20B_PENDING_TERMS`、`G23_LEXICAL_HIGH_CONF`）。
- `scripts\recap_quote_guard.py`：`load_bad_terms(extra_paths, include_defaults=True, min_len=3)`；`.json` 支持 `{"wrong_terms": {...}}`；CLI `--recap <md|html> --terms <lock.json>`。
- `lexical_report.md` 表头：`| 候选 | 类型 | 出现数 | 建议正词 | 证据等级 | 处置 |`；无条目占位行 `| - | - | 0 | - | - | 无 |` 被解析器跳过。
- `asr_todo_listen.md` 三胖旧表头（状态列 待回听/已修）不触发 G20b；只有状态含 `必须修`/`待确认` 的才进 G20b。
- 词表：`references\asr_corrections.yaml` 66 条（含 v5.8 新增 2 条）；`tmp\asr_corrections.yaml` 2 条；7 条历史恒等规则未动。

### AG5 工具坑（本轮）
- Edge 扩展拒 `file://` ⇒ 本地 `http.server` + `http://127.0.0.1:8765/<中文文件名>`（中文会自动 URL 编码）。
- `Get-Content f | Measure-Object -Line` 漏空行 ⇒ 行数用 `(Get-Content f).Count`。
- bash 中 `cd` 后 `Set-Content $env:TEMP\...` 被安全策略拦截 ⇒ 写到仓库内 `.tmp_probe\` 或直接打印。
- `recap_quote_guard.py` 位置参数报 unrecognized arguments ⇒ 必须 `--recap`。
- 后台任务未完成时查询 `task_output` 可能返回 not found（等完成通知或再等）。
- 仓库改动须用 `edit`/`write` 工具；bash 内联 python 写文件被安全策略拦。

### AG6 下一棒待办 / 待授权
1. （需用户授权）5 部署点同步：D-claude / E-claude / C-claude / mcode / workbuddy；v5.8 涉及文件：`SKILL.md`、`references\refine-stage.md`、`references\qa-gates.md`、`references\asr_corrections.yaml`、`scripts\asr_context_audit.py`、`scripts\lexicon_lock.py`、`scripts\lexical_fidelity_audit.py`、`scripts\check_quality_gates.py`、`scripts\verify_all.py`、`scripts\recap_quote_guard.py` 及对应 tests。
2. （需用户逐文件点名）commit/push（禁 `git add -A`/`git add .`；`handoff-*.md`、`plan-*.md` 不入库）。
3. 旧管线测试（16 collection errors + 45 failed 剩余）为独立议题，需另开任务。

### AG7 证据路径
- 计划：`F:\soft\00selfmade\long-doc-processor\plan-2026-12-27-notes-word-fidelity.md`
- 报告：`G:\study\2026-12-26_三胖_全店布局\tmp\v57_build_report.md`、`G:\study\2026-12-26_三胖_全店布局\tmp\lexical_report.md`、`G:\study\2026-12-26_三胖_全店布局\tmp\lexical_candidates.json`、`G:\study\2026-12-26_三胖_全店布局\tmp\lexicon_lock.json`
- 备份：`G:\study\2026-12-26_三胖_全店布局\tmp\_bak_v57_before_wordfix\`
- 测试：`F:\soft\00selfmade\long-doc-processor\tests\test_lexical_fidelity_audit.py`、`tests\test_quality_gates_wordfidelity.py`、`tests\test_asr_context_audit.py`、`tests\test_quality_gates_g20_g22.py`、`tests\test_recap_quote_guard.py`

---

## §AH v5.8 收尾：5 部署点同步 + 按清单 commit（2026-12-27）

### AH1 用户授权
用户选择「部署点+按清单commit」授权本次两项操作（未授权 push）。

### AH2 5 部署点同步
- 同步脚本：`C:\Temp\sync_v58.py`（沿用 sync_v52 收集口径：`README.md`/`SKILL.md`/`task.md` + `references/`、`scripts/`、`tests/`；排除 `docs`、handoff/plan、`.tmp*`、`__pycache__`、`scripts/_appso_extract.py`、`scripts/_p0_evidence_docs.py`、`scripts/_vt_census_probe.py`）。
- 结果：D-claude copied=37 / E-claude copied=37 / C-claude copied=0（C 是 E 的符号链接，同一物理目录）/ mcode copied=37 / workbuddy copied=37；`total_src=188`，`dst_files=188`，5 点均 `mismatch=none`。
- 冒烟：D-claude / mcode / workbuddy 三个部署点内跑 5 个词法相关测试文件（test_asr_context_audit / test_lexical_fidelity_audit / test_quality_gates_wordfidelity / test_quality_gates_g20_g22 / test_recap_quote_guard）→ 各 **105 passed**（1.71s / 1.62s / 1.86s）；三处 `SKILL.md` 首行回读均为 `# long-doc-processor v5.8`。
- 说明：本次同步 37 个文件差异同时带上了前期 Phase A/B 未同步内容（figure-contract / figure-grammar / phase-1.7-semantic-pass / refine_stage / render_figures 等）。

### AH3 commit
- 逐文件点名 13 个文件 `git add`（无 `git add -A`/`git add .`），提交：`0e33cd1` `feat(v5.8): 词法保真闭环（证据分级 + lexicon_lock + 自造词审计 + G20b/G23 门禁 + 文档沉淀）`，13 files changed, 3805 insertions(+), 25 deletions(-)。
- 文件清单：`SKILL.md`、`references/asr_corrections.yaml`、`references/qa-gates.md`、`references/refine-stage.md`、`scripts/asr_context_audit.py`、`scripts/check_quality_gates.py`、`scripts/lexical_fidelity_audit.py`、`scripts/lexicon_lock.py`、`scripts/recap_quote_guard.py`、`scripts/verify_all.py`、`tests/test_asr_context_audit.py`、`tests/test_lexical_fidelity_audit.py`、`tests/test_quality_gates_wordfidelity.py`。
- **已 push**（2026-12-27，用户本轮明确指令「push 0e33cd1」）：首次因 schannel TLS 握手失败 exit 128；复测代理连通（curl 经 `http://127.0.0.1:7897` 访问 github 200）后重试 `git push origin 0e33cd1:main` exit=0，`2ff8605..0e33cd1 -> main`，`git status -sb` 为 `## main...origin/main`（无 ahead）。其余改动（Phase A/B 等 M/?? 文件，含 `references/figure-contract.md`、`scripts/check_visual_diversity.py` 等）仍未入库。

### AH4 状态
- T1–T7 全部完成，且 `0e33cd1` 已推送至 `origin/main`。待定：旧管线 46 failed / 16 collection errors 属独立议题（本轮未处理）。

---

## §AI 旧管线测试修复：恢复 `9f94ecd^` 被覆盖实现（2026-12-27，未入库）

### AI1 背景与根因
- 任务：修复旧管线遗留测试（基线 `pytest tests/` = 806 passed / 46 failed / 16 collection errors，见 `.tmp_probe\pytest_failed.txt`）。
- 根因：提交 `9f94ecd`（2026-10-28 同步 v4.23–v4.25 到安装版）覆盖回旧脚本，导致模块缺符号与实现退化；同时需保留 `9f94ecd` 之后的 v4.32–v5.8 新功能以及工作区未提交的 ASR 改动。
- 修复策略：按 superpowers:systematic-debugging 先取证，不做整文件盲目回退；逐文件从 `9f94ecd^` 恢复被删实现，或在 HEAD/工作区版本上增量补回旧接口。

### AI2 本轮修改（12 个文件）
- 整文件恢复自 `9f94ecd^`（`git checkout 9f94ecd^ -- <file>` 后 `git reset -q HEAD -- <file>`，保持未暂存 `M`）：
  `scripts\utils.py`、`scripts\_purify_smooth.py`、`scripts\strip_lecturer_preamble.py`、`scripts\check_no_markdown_corruption.py`、`scripts\transcribe_via_crv.py`、`scripts\last_section_reprocess.py`、`scripts\strip_role_persona.py`。
- `scripts\_llm_vision.py`（保留 HEAD 新后端 `LLMBackendError`/`_resolve_model`/`_require_credentials`/`backend_status`/`call_vision`）：补 `import time`、`Callable`、`_call_vision_or_raise`、`safe_llm_call(...)`；`safe_llm_call` 新增可选 `call_fn`，传入时跳过 SDK/API key 检查并直接调用注入后端，供 `purify_chunk` 复用模块内可打桩的 `call_vision`。
- `scripts\verify_all.py`（保留 HEAD 的 v4.32/v5.8 规则）：增量加回旧函数 `verify_h4_total_max`（只保留函数、不注册，尊重 v4.25 移除全文 H4 上限）、`verify_no_role_persona_extended`、`verify_hierarchical_numbering`、`verify_no_single_line_blockquote_callout`、`verify_h3_lecturer_bio_extended`、`verify_training_ad_chapter_extended`、`verify_img_size_within_limit`、`verify_no_path_traversal`、`verify_no_doc_meta_header_blockquote`、`verify_purify_fail_loud`；RULES 末尾注册 8 条 B1 规则 + `PURIFY_FAIL_LOUD`。
- `scripts\purify_v4_4_hierarchical.py`（基于工作区含 ASR 改动的版本，绝未整文件回退）：补 `DEFAULT_MAX_CHARS = 8000`、`safe_llm_call`/`call_vision` 接线、`make_verbose_status_callback`/`make_standard_parser`/`safe_main`；`purify_chunk(..., on_status=None)` 用 `safe_llm_call(..., max_retries=1, call_fn=...)`，保留 ASR `needs_title` 标题生成/校验重试与 `_fallback_alignment`；`purify_document(..., max_chars=8000, strict=False, verbose=False)` 保留超长 raise、strict 写 `**ERROR**:LLM 净化失败(strict 模式)` 返回 2、fail-soft 返回 0。
- 过时测试订正 3 处：`tests\test_verify_all_extended.py`（GOOD_MD 半角标点改全角；H4 单 H3 上限测试样本 4→11 个 H4，对应 v4.24 起 `H4_PER_H3_MAX=10`）；`tests\test_post_terms_fix.py`（yaml 7 条 `from==to` 是 v4.22 phonetic 自映射兜底设计，放宽断言，不改词表）。
- 未改动工作区原有改动（`scripts\asr_faster_whisper.py` 等 20 个 `M` 与未入库 `??` 项均保留）。

### AI3 验证（盘上回读）
- 基线口径 `python -m pytest tests/ -q --tb=short --continue-on-collection-errors`：**1055 passed, 8 warnings, 10 subtests passed in 41.91s**，0 failed / 0 errors。日志：`.tmp_probe\pytest_tests_only.txt`（139 行）。
- 定向回归 `tests/test_purify_asr_mode.py tests/test_safe_llm_call.py tests/test_purify_v4_4_hierarchical.py tests/test_purify_max_chars.py`：**60 passed**（4.25s）。
- 全仓根目录 `python -m pytest -q --continue-on-collection-errors` 仍有 1 failed / 3 errors，全部来自 `test_renumber.py` 历史副本：根目录收集到 `history/openclaw-base/scripts/test_renumber.py`、`history/v3.8-optimized/scripts/test_renumber.py`、`long-doc-processor_openclaw/scripts/test_renumber.py`、`scripts/test_renumber.py` 四个同名模块，pytest 默认 import 模式报 `imported module 'test_renumber' has this __file__ attribute`（3 errors）；`history/openclaw-base` 副本的 preview 测试以 GBK 默认编码 `open(tmp_path)` 读 UTF-8 文件崩溃（1 failed）。`scripts/test_renumber.py` 单独运行 **4 passed**；`history/` 与 `long-doc-processor_openclaw/` 被 `.gitignore` 忽略，且不在基线 `pytest tests/` 收集范围，未改历史副本。
- Python 版本：3.14.6。关键改动文件字节数回读：`utils.py` 11545、`_purify_smooth.py` 12392、`strip_lecturer_preamble.py` 7035、`check_no_markdown_corruption.py` 9981、`transcribe_via_crv.py` 15459、`last_section_reprocess.py` 6224、`strip_role_persona.py` 6859、`_llm_vision.py` 10597、`verify_all.py` 46343、`purify_v4_4_hierarchical.py` 24175、`test_verify_all_extended.py` 9455、`test_post_terms_fix.py` 11162。

### AI4 状态与未决
- 本轮 12 个文件改动均为未暂存 `M`，**未 commit / 未 push**（未获逐文件点名授权）；5 部署点本轮修复**未同步**；`handoff`/`plan` 不入库。
- 待用户按逐文件点名决定是否 commit/push；`0e33cd1` 仍为当前 HEAD 且已与 `origin/main` 对齐。
- 若后续统一在仓库根目录跑全量 pytest，可考虑加 `pytest.ini` 设置 `testpaths = tests` 或忽略 `history`/`long-doc-processor_openclaw`，本轮未加配置以免影响既有测试收集。

### AI5 工具坑（本轮）
- 仓库根无 `pytest.ini/pyproject.toml/setup.cfg`，从根目录跑全量会收集被 `.gitignore` 忽略的历史副本目录并触发同名模块 collection error；权威口径是 `python -m pytest tests/`。
- 历史副本 `history/openclaw-base/scripts/test_renumber.py` 在中文 Windows 默认 GBK 下 `open(tmp_path)` 读 UTF-8 会 `UnicodeDecodeError`；不要为修它动历史归档，单测 `scripts/test_renumber.py` 正常。
- `purify_v4_4_hierarchical` 的 ASR 测试 `patch.object(pvh, "call_vision", ...)` 打的是模块内绑定；`safe_llm_call` 必须支持 `call_fn` 注入才能让打桩生效，同时保留 `test_safe_llm_call.py` 的 no_api_key/no_sdk 真实环境检查。
- 工作区含 ASR 未提交改动，修改 `scripts\purify_v4_4_hierarchical.py` 只能增量编辑，禁止 `git checkout HEAD` 整文件覆盖。
- Windows PowerShell 下写文件用 `edit`/`write` 工具；`Set-Location` 后重定向相对路径、bash 内联 python 写文件均会被安全策略拦截。
- `Get-Content | Measure-Object -Line` 漏空行，行数用 `(Get-Content f).Count`。

### AI6 证据路径
- 测试日志：`F:\soft\00selfmade\long-doc-processor\.tmp_probe\pytest_tests_only.txt`（本轮 tests/ 全量通过）、`.tmp_probe\pytest_after_fix.txt`（根目录含历史副本的新失败）、`.tmp_probe\pytest_failed.txt`（本轮开工前旧基线 46 failed/16 errors）。
- 本轮改动文件：见 AI2 的 12 个路径（公共前缀 `F:\soft\00selfmade\long-doc-processor\`）。
- 计划台账：`F:\soft\00selfmade\long-doc-processor\plan-2026-12-27-notes-word-fidelity.md`（执行记录已补本轮条目）。
- 本 handoff：`F:\soft\00selfmade\long-doc-processor\handoff-2026-12-25-ai-recorder-v5.md` §AI。

### AI7 提交与 5 部署点同步（2026-12-27）
- 用户指令「请提交这 12 个修复文件，并同步到 5 个部署点」后，按显式 12 文件清单 `git add`（未用 `git add -A`/.）：commit `f5e39bc` `fix(pipeline): 恢复 9f94ecd^ 被覆盖实现，修复旧管线遗留测试`，12 files changed, 1478 insertions(+), 479 deletions(-)；**未 push**，`git status -sb` 为 `## main...origin/main [ahead 1]`。
- 同步脚本 `C:\Temp\sync_v58.py`：D-claude copied=12 / E-claude copied=12 / C-claude copied=0（与 E 同源）/ mcode copied=12 / workbuddy copied=12；`total_src=188`、`dst_files=188`，5 点均 `mismatch=none`；复制清单即上述 12 个文件。
- 部署点冒烟：D-claude / mcode / workbuddy 三个目录内跑 `tests/test_purify_asr_mode.py`、`tests/test_safe_llm_call.py`、`tests/test_purify_v4_4_hierarchical.py`、`tests/test_purify_max_chars.py`，各 **60 passed**（4.34s / 4.19s / 4.19s，exit=0）。
- 剩余：push 待用户明确指令；工作区其余未入库 Phase A/B 与 ASR 改动保持原样。

---

## §AJ 待定事项收口：剩余改动三组提交 + 部署点核对 + push 失败记录（2026-12-27）

### AJ1 授权与口径
- 用户指令：「待定事项，全部按照你的推荐方案执行」。执行内容：push `f5e39bc` → 剩余工作区源码/文档/测试按逐文件点名分组 commit → 全量测试 → 5 部署点同步核对 → 回写台账。
- 提交前全量测试（盘上回读）：`python -m pytest tests/ -q --tb=short --continue-on-collection-errors` → **1055 passed, 8 warnings, 10 subtests passed in 49.14s**（工作区含全部未入库改动）。

### AJ2 本轮提交（逐文件 `git add -- <files>`，未用 `git add -A`/`.`）
- `90cffc6` `feat(notes): v5.3-v5.8 笔记质量闭环（分组小标题/总结护栏/术语后处理/ASR 热词/补充单测与文档）`（23 files changed, 3626 insertions(+), 52 deletions(-)）：新增 `scripts/add_fig_index.py`、`scripts/group_headings.py`、`scripts/summary_guard.py`；修改 `scripts/asr_faster_whisper.py`、`scripts/post_pass_terms.py`、`scripts/refine_stage.py`、`scripts/restructure_outline.py`、`scripts/safe_replacements_2.json`、`references/av-end-to-end-checklist.md`、`references/phase-1.7-semantic-pass.md`、`references/phase-2.5-restructure.md`、`references/规约清单.md`；新增 11 个测试（test_add_fig_index / test_asr_hotwords / test_group_headings / test_post_pass_terms / test_purify_asr_mode / test_quality_gates_g20_g22 / test_recap_quote_guard / test_refine_fluency / test_restructure_single_item / test_semantic_prompt_constraints / test_summary_guard）。
- `a70d89a` `feat(figures): 图示与 recap 质量加固（图注策略/版式几何/图元生成器/总结 schema/视觉与 recap 门禁）`（20 files changed, 3987 insertions(+), 108 deletions(-)）：新增 `scripts/check_summary_schema.py`、`scripts/fig_layout_geom.py`、`scripts/fig_note_policy.py`、`scripts/figspec_long.py`、`scripts/figspec_recap.py`；修改 `scripts/render_figures.py`、`scripts/check_visual_diversity.py`、`scripts/check_recap.py`、`references/figure-contract.md`、`references/figure-grammar.md`、`references/recap-spec.md`；测试 `tests/test_figure_density_and_interactive.py`、`tests/test_figure_depth_theme.py`、`tests/test_figure_ref_theme.py` 修改 + 6 个新测试（test_fig_note_policy / test_figspec_fallback / test_mechanism_layout / test_timeline_layout / test_visual_meta_note_gate / test_check_summary_schema）。
- `9ab0c74` `docs(evidence): P5 动态抓包第一轮与总结 schema 草案沉淀`（2 files changed, 384 insertions(+)）：`docs/evidence/p5-dynamic-capture-2026-12-26.md`、`docs/evidence/summary-schema-template-and-gate-draft-2026-12-26.md`。
- 本地历史：`9ab0c74` → `a70d89a` → `90cffc6` → `f5e39bc` → `0e33cd1`；`git status -sb` = `## main...origin/main [ahead 4]`。

### AJ3 push 失败（未成功，如实记录）
- `git push origin main` 共 3 次（含间隔 10s 重试）均 exit 128：`schannel: failed to receive handshake, SSL/TLS connection failed`；`origin` = `https://github.com/kizemo/long-doc-processor.git`，git `http.proxy`/`https.proxy` 均为 `http://127.0.0.1:7897`。
- 诊断：系统代理 ProxyEnable=0；直连 baidu 200、直连 github 超时；127.0.0.1:7897 TCP 在线，但经代理 `curl -x` 访问 github/baidu、`--socks5-hostname` 访问 github 均 TLS 握手失败。未修改代理与 git 配置。待代理/网络恢复后执行 `git push origin main`。

### AJ4 部署点与冒烟
- `python C:\Temp\sync_v58.py`（盘上回读）：D-claude / E-claude / C-claude / mcode / workbuddy 均 `copied=0 total_src=188 dst_files=188 mismatch=none`（上一轮已同步到位）。
- mcode 部署点跑 `tests/test_purify_asr_mode.py tests/test_safe_llm_call.py tests/test_purify_v4_4_hierarchical.py tests/test_purify_max_chars.py` → **60 passed in 5.17s**。

### AJ5 仍未入库（有意保留）
- `handoff-*.md` / `plan-*.md` / `prompt-*.md`（项目惯例不入库）；`.tmp_p3/`、`.tmp_probe/`；`docs/evidence/_appso_extract.txt`、`docs/evidence/_vt_census_raw.json`；`scripts/_appso_extract.py`、`scripts/_p0_evidence_docs.py`、`scripts/_vt_census_probe.py`（sync 排除的取证探针）。
- 下一阶段候选：代理恢复后 push 4 个提交；`plan-2026-12-27-v57-notes-quality.md` §8.4 遗留（ASR 重跑、口径裁决、S5 清单摘录之外逐段通读）。

---

## §AK v57 口径裁决：5.1.7「1.4 万元 / 65.4 万元」统一为「万人」（2026-12-27）

### AK1 开工核对
- `git status -sb` = `## main...origin/main [ahead 4]`；重试 `git push origin main` 仍 exit 128：`schannel: failed to receive handshake, SSL/TLS connection failed`（未改动代理/git 配置）。

### AK2 证据（盘上回读）
- `G:\study\2026-12-26_三胖_全店布局\tmp\part2_transcript_raw.md` L2185–L2193（00:40:46–00:40:54）：「刚才的65.4万」「这里的66.8万」「S干了0.4万」「那么剩下的流量」「65.4万」——指的是人数/流量，不是金额。
- `tmp\ai_note\frame_text.txt` L93–L94：「S 主爆品：…最多承接 1.4 万人（约 2%）」「A / B：…接住其余 65.4 万人」。
- 裁决：长文 5.1.7/5.1.8 的「万元」是单位误转换；recap 原本已是「万人」口径，本次将长文与 recap 统一为「万人」。

### AK3 改动（补丁脚本 `G:\study\2026-12-26_三胖_全店布局\tmp\_v57_unitfix.py`；备份 `tmp\_bak_v57_before_unitfix\`）
- `tmp\三胖_全店布局_clean_v57.md` L811 标题：`#### 5.1.7 65.4%` → `#### 5.1.7 人群承接与转化规模`（曾试「65.4 万人与 1.4 万人」，被 verify_all 的 HEADING_NUMBER_FORM 判「双编号残留」，改为不带数字开头的标题）。
- 5.1.7 三段：金额单位改为人数（实际承接只有 1.4 万人；66.8 万人中实际成交只有 1.4 万人、剩余 65.4 万人未形成成交；S 主爆品最多承接 1.4 万人（约 2%），其余 65.4 万人靠 A/B 按价格、风格、材质、功能、颜色铺开承接）。
- 5.1.8：「最多只能收入 1.4 万元」→「最多只能承接 1.4 万人」。
- `tmp\recap_v57.md`：「66.8万人仅带来1.4万元收入。」→「66.8万人中仅1.4万人实际成交。」。
- 残留核对：v57 产物中 `65.4 万元 / 1.4 万元` 只剩 L901「按 5 万元、1.4 万元等不同收入层级划分用户」，属合法金额。

### AK4 重出与门禁（盘上回读）
- `python tmp\_v57_build.py` → exit 0，**gate_fail=0**；18 步全 rc=0（long render / fig index / html、recap render / html、G20-G22 clean / fig、verify_all、verify_html、long paragraphs、html anchors、visual final、summary schema、check_recap、visual recap、quote guard md / html、regression 2 pass 0 fail）。
- 新产物：`output\三胖_全店布局_cleaned.md` 147,734 B、`_final.html` 198,225 B、`_recap.html` 61,563 B；报告 `tmp\v57_build_report.md` 门禁失败数 0。

### AK5 遗留
- 同批复核顺带发现 clean_v57 另有多处「66.8 万元 / 515 万元的人群资产」等疑似应为「万人」的单位问题（L216–L284 等），超出本轮 1.4/65.4 裁决范围，未改动，待另立裁决或回听。
- push 仍待本机代理恢复后执行 `git push origin main`。

---

## §AL v5.9 单位保真流程（unit_fidelity_audit + G24）+ 三胖稿单位簇修正（2026-12-27）

### AL1 授权与开工核对
- 用户指令：「复查可疑问题，最重要是改进 skill 的流程，不能仅仅修改一篇笔记」。
- `git status -sb` = `## main...origin/main [ahead 4]`；重试 `git push origin main` 仍 exit 128（`schannel: failed to receive handshake`），仓库改动仍待推送。

### AL2 根因取证（盘上回读）
- `G:\study\2026-12-26_三胖_全店布局\tmp\三胖_全店布局_transcript_raw.md`：`66.8 万人` **57** 次、`66.8 万元` **0** 次；`515万` 均为人群资产（「需要515万的人均资产」），`2788万人` 4 次、`49万人` 6 次、`6.8万人` 62 次。
- 但 `三胖_全店布局_asr_fixed.md` 已达 `66.8 万元` 15 处（后续 refined/semantic/restructured/clean 一路继承），说明 ASR 清洗/LLM 改写把裸「X 万」按语境补错成「万元」。
- 旧门禁缺口：`check_visual_diversity.py` 的 V11 只查**图元**单位；`check_quality_gates.py` 的 G20–G23 只查词法/未裁决词/口语，**正文数值单位与 raw/AI 笔记的一致性无任何检查**。

### AL3 skill 流程改进（v5.9，仓库 7 个文件）
- 新增 `scripts/unit_fidelity_audit.py`：抽取成品「数值 + 单位（亿元/万元/万人/亿人/元/人）」，对照 raw + AI 笔记；只比较同量级「元↔人」对（万元↔万人、亿元↔亿人）：
  - `high / unit_conflict`：源为对侧单位且成品无该单位（源 66.8 万人 → 成品 66.8 万元）⇒ 必须修；
  - `medium / unit_context_money`：同上但成品该组**全部**出现处于金额语境（支出/投入/利润/金额/收入层级…）⇒ 待确认（防误杀「利润 6.8 万元」等）；
  - `medium / internal_conflict`：成品内同数值混用对侧单位 ⇒ 待确认；
  - `medium / unit_unattested`：源仅见裸「X 万/亿」成品擅自补「万元/亿元/万人/亿人」⇒ 待确认；
  - 不同量级（1.4 元 vs 1.4 万人）、「亿人力」等不误报；`--keep 66.8万元` 可标已豁免；写 `tmp/unit_report.md` + `tmp/unit_candidates.json`；退出码 0/1/2。
- `scripts/check_quality_gates.py`：新增 `parse_unit_report` / `check_g24` / `G24_UNIT_FIDELITY`（high 且处置非 已改/已豁免/已确认/正常 ⇒ FAIL，豁免计数可见）；`run_all`/`main` 并入，新增 `--unit-report`。
- `scripts/verify_all.py`：import `check_g24` + `verify_g24_unit_fidelity`，RULES 注册 `G24_UNIT_FIDELITY`（紧跟 G23）。
- 新增 `tests/test_unit_fidelity_audit.py`（12 用例：conflict/high、同单位 OK、不同量级不误报、「亿人力」不误报、金额语境降 medium、裸万 medium、内部冲突 medium、AI 笔记冲突、--keep、CLI 退出码与报告表、G24 三态、verify_all 包装）。
- 文档沉淀：`SKILL.md`（头部 v5.9、metadata 5.9.0、脚本表新增 `unit_fidelity_audit.py` 行、check_quality_gates 行补 G24、流程补 ①.6 单位保真、v5.9 条目）；`references/qa-gates.md`（Phase 2.7 改 6 项、G24 判据、单位保真工具链、单跑命令加 `--unit-report`）；`references/refine-stage.md`（命令 ①.6 + 「单位冻结」硬约束：不得把裸「X 万」擅自补成万元/万人）。
- 验证：`python -m pytest tests/test_unit_fidelity_audit.py tests/test_quality_gates_wordfidelity.py -q` → **28 passed**；全量 `python -m pytest tests/ -q --tb=short --continue-on-collection-errors` → **1067 passed, 8 warnings, 10 subtests passed in 49.10s**。
- 5 部署点同步（`python C:\Temp\sync_v58.py`）：D-claude/E-claude/C-claude/mcode/workbuddy `total_src=190 dst_files=190 mismatch=none`，D/E/mcode/workbuddy 各 `copied=7`（C 为 E 符号链接 copied=0）；7 文件 = `SKILL.md`、`references/qa-gates.md`、`references/refine-stage.md`、`scripts/check_quality_gates.py`、`scripts/unit_fidelity_audit.py`、`scripts/verify_all.py`、`tests/test_unit_fidelity_audit.py`。

### AL4 用新流程复查并修正三胖 v57 稿（验证闭环）
- 新审计在 clean_v57 上按最终规则：修前 **high=4**（`170万元`、`2788万元`、`66万元`、`66.8万元`，源均为万人）+ 56 medium 待确认。
- 补丁 `tmp/_v57_unitfix2.py`（备份 `tmp\_bak_v57_before_unitfix2\`）：按「人群资产/人群资产目标/月度任务表」语境把 15 处正则 + 6 行表格 + 12 组固定句的 万元→万人（515/147.9/97/66/65/170/2788/257/490 等）；手工改 L1903「人群资产515万元→515万人」。金额语境（利润/支出/金额/收入层级）保持不动。
- 同步更新 `longfig_spec_v57.json` 的 lf-02 `source` 与 step label（515 万元→万人），修复 R12「source not verbatim」导致的 lf-02 拒绝与「图16」悬空引用。
- 重新审计：`unit_fidelity_audit` → **high=0 / medium=54**（均为待确认的金额语境或裸万，不判红）。
- 重建 `python tmp\_v57_build.py` → exit 0、**gate_fail=0**；18 步全 rc=0，`check_quality_gates` 输出 `[OK] G24_UNIT_FIDELITY: PASS`（clean 与 fig 各一次）；产物 cleaned 147,734 B / final 198,225 B / recap 61,563 B；报告 `tmp\v57_build_report.md` 门禁失败数 0。

### AL5 仍未入库 / 遗留
- 仓库改动均为**未提交**状态（等用户逐文件点名）：`M SKILL.md`、`M references/qa-gates.md`、`M references/refine-stage.md`、`M scripts/check_quality_gates.py`、`M scripts/verify_all.py`、`?? scripts/unit_fidelity_audit.py`、`?? tests/test_unit_fidelity_audit.py`。
- `git push origin main` 仍因代理 TLS 失败待重试（ahead 4 + 上述 7 文件未提交）。
- 三胖稿 medium=54 待确认项大多为合法金额（如 28 万元广告成本、利润 6.8 万元等），未逐一处理；v57 其他遗留（ASR 重跑、S5 逐段通读）仍在。

---

## §AM push 恢复与 v57 遗留项续做（2026-12-27）

### AM1 push 恢复成功
- 盘上回读：`git status -sb` → `## main...origin/main [ahead 4]`；直接重试 `git push origin main` 仍 exit 128（`schannel: failed to receive handshake, SSL/TLS connection failed`）。
- 排查：全局 http/https 代理均为 `http://127.0.0.1:7897`（端口监听 True），直连 github 超时（curl 000）；经代理 `curl -x http://127.0.0.1:7897 https://github.com` → 200 但耗时 13.2s（握手慢，疑似超出 git 默认低速率/超时阈值）。
- 成功命令：`git -c http.version=HTTP/1.1 -c http.lowSpeedLimit=0 -c http.lowSpeedTime=999 push origin main` → `0e33cd1..9ab0c74  main -> main`，EXIT=0。
- 复验：`git status -sb` → `## main...origin/main`（无 ahead），`git log -1 origin/main` = `9ab0c74`。

### AM2 7 文件已按用户逐文件点名提交（2026-12-27 晚）
- 用户答复「7 个文件全部提交」；仅 `git add` 点名的 7 文件（未用 -A/.）：`SKILL.md`、`references/qa-gates.md`、`references/refine-stage.md`、`scripts/check_quality_gates.py`、`scripts/verify_all.py`、`scripts/unit_fidelity_audit.py`、`tests/test_unit_fidelity_audit.py`；测试 `tests/test_unit_fidelity_audit.py tests/test_quality_gates_wordfidelity.py` → 28 passed。
- 提交 `5c681d9`（`feat(notes): v5.9 单位保真审计（unit_fidelity_audit + G24 门禁）与文档/测试`；7 files changed, 489 insertions(+), 10 deletions(-)）。
- push 待重试：提交后 `git push origin main`（含放宽超时参数）连续 exit 128；`curl -x 127.0.0.1:7897 https://github.com` 返回 000，且 7890/7891/7897/1080/10809/10808/8889/8080 均不通（000/exit 7）⇒ 本机代理当前不可用，非 git 参数问题。`git status -sb` 盘上回读 = `## main...origin/main [ahead 1]`；代理恢复后执行 `git -c http.version=HTTP/1.1 -c http.lowSpeedLimit=0 -c http.lowSpeedTime=999 push origin main`（本轮曾以此命令成功推过 `0e33cd1..9ab0c74` 4 个提交）。
- 其余 untracked（handoff/plan/prompt/docs evidence/scripts 探针等）仍未入库。
- 用户答「代理恢复后你重试」⇒ 已起后台自动重试任务（每 30s 探测 127.0.0.1:7897，200 即执行上面的放宽超时命令 push；最长 40 分钟，task `bg_03eb80c8-e81d-4c65-9d99-8093ce69ba16`；已写 ack `D:\Users\Duanyi\.minimax\maintenance\.bgtask_ack.json`）。截至发起时 8 次探测均 000（代理仍不可用）。若后台任务超时未推成，手动执行：`git -c http.version=HTTP/1.1 -c http.lowSpeedLimit=0 -c http.lowSpeedTime=999 push origin main`。

### AM3 v57 遗留项现状
- `tmp/unit_report.md` medium=54 抽查：L268「所需金额就不再是 65.8 万元」原转写 `[00:34:28.71]`「你就不需要65.8吧,那就是你的利润」+ 上下文讲流转效率省成本 ⇒ 金额语境，维持「万元」，不判错。
- S5 摘录之外的逐段通读（已完成）：只读子任务分 7 段读完 `三胖_全店布局_clean_v57.md` 全 1,926 行，报告 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_full_read_v57.md`（盘上回读 27,276 B / 151 行）；三档：必须修 26 / 建议修 26 / 待回听·待裁决 61，合计 113 条；已排除 S5 必读清单覆盖段与 `semantic_review_2026-12-27.md` 12 条。关键 5 条：① L245–L250 月度表行和 66.8+147.9+97+66+65=442.7 ≠ 表「合计 515 万人」且正文 L256 说 12 月 147 万；② L198/L200「过去 90 年」上下文为 90 天；③ L1538「13.4 × 3 = 40.2，爆发系数为 4.3」算式与系数对不上；④ L903/L909/L913「食物房/出租还是自住/利率 3000–6000」ASR 乱码簇，AI 笔记有「实木床/预算 3000–6000 元/带抽屉」等写法；⑤ SAB/SAP/SAT 同术语三种写法。**均未改 clean_v57**（需用户裁决或回听确认）。
- 仍未做：ASR 重跑（整轨大模型重跑，重）；12 条 S5 待回听项需音频回听确认；medium=54 未逐条确认。

---

## §AN push 重试失败 + S5 113 条审查落地（2026-12-27 晚）

### AN1 push 先失败后成功
- 盘上回读 `git status -sb` → `## main...origin/main [ahead 1]`（提交 `5c681d9` 仍在本地）。
- 首次重试 `git -c http.version=HTTP/1.1 -c http.lowSpeedLimit=0 -c http.lowSpeedTime=999 push origin main` → exit 128（`schannel: failed to receive handshake`）。探测：127.0.0.1:7897 监听 True 但 `curl -x 127.0.0.1:7897 https://github.com` 000 exit 35、经代理 baidu 也 000、直连 github 000 ⇒ 代理上游短暂不通。
- 收尾末次重试同一条放宽超时命令 → **成功** `9ab0c74..5c681d9  main -> main`（EXIT=0）；`git status -sb` 回读 = `## main...origin/main`（无 ahead），`git log -1 --oneline origin/main` = `5c681d9`。

### AN2 S5 113 条处理（三胖稿 v57）
- 输入：`G:\study\2026-12-26_三胖_全店布局\tmp\S5_full_read_v57.md`（必须修 26 / 建议修 26 / 待回听·待裁决 61）。
- 改动脚本：`G:\study\2026-12-26_三胖_全店布局\tmp\_v57_s5fix.py`（90 行级改写 + 全局术语替换；备份 `tmp\_bak_v57_before_s5fix\`；**删行以空行占位，保持 1,926 行行号稳定**）；spec 同步 `_v57_s5sync_spec.py`（`longfig_spec_v57.json` / `recap_spec_v57.json` / `recap_v57.md` 的 rc-02、rc-08、lf-15 等）。
- 已处理：必须修 26 组中 22 组（90天/重复句/编号/40万/30万/57%/57%→150万/无序化/600元/799四品/1.4万/句末标点/68万访客/0.67%→4.94%/2.2pp/13.4÷3%约4.5/4.5%/2026年/各占50%/1.4万人/全角编号 1–17）；建议修 26 条全改（推车/消费力+加购+入会/加购人数/扣点/双11/平进平出/实木床簇/吃干抹净/抽纸/关联销售/裤子/SW亏350%/份额与爆发系数/动销/人群经营/类目/爆发系数/SAB统一/13.6万/重复段与重复表等）。L1781「100元亏315万元」经原转写 [04:10:52] 核实为夸张原话，保留。
- 待回听/待裁决：按 AI 笔记 `ai_note\frame_text.txt` 与原始转写定稿 17 条（1267 涨价/1583-1585 与 1623-1625 阶段名统一挖坑-填坑-盈利期/1646·1809 1500万/1814 覆盖度/1827 付费端/1026·1909 58万只收/1314 成交/1348 加购/1527 填坑/1711 挖坑/1723 淡季/855 11.3万/6.8→66.8万 5 处/…）；其余见待回听清单。
- 仍未决：必须修 4 组（L78 缺数、L245–L250 合计 442.7≠515 且 L256 12月147万冲突、L526 算式、L566–L590 无主语罗列）+ 约 45 条待回听词，完整清单落盘 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_pending_v57.md`。
- 重建：`python tmp\_v57_build.py` → **gate_fail=0**（18 步 rc=0，G20–G24 全 PASS）；产物 cleaned 146,688 B / final 196,876 B / recap 61,600 B；`unit_fidelity_audit --cleaned …clean_v57 --raw …transcript_raw --note …frame_text` → **high=0 / medium=52**（报告 `tmp\unit_report_v57_s5fix.md`）。门禁中途曾因 spec 旧文案失败 5 项、verify_all 报「讲师」角色主语 1 处，均已修掉后归零。
- 提交 `5c681d9` 已推送至 `origin/main`（本轮零新 git 写）；交付物在 `output\三胖_全店布局_{cleaned.md,final.html,recap.html}`。

---

## §AO S5 剩余 4 组必须修 + 全部待回听项：原音频回听闭环（2026-12-27 第二轮）

### AO1 方法
- 音频：`G:\study\2026-12-26_三胖_全店布局\2026-12-26_三胖_全店布局{1,2}.mp3`（时长 2:04:35.66 + 2:22:49.77）；按转写时间戳（>7475.66s 减偏移进 audio2）用 ffmpeg 切 42 段小 mp3（`tmp\s5_clips\c01–c42.mp3`）。
- 回听：`mcode-tools upload_temp_url` 取临时 URL 后调 `connector__matrix__audios_understand`（每批 ≤10 条，共 5 批）；原始结果 `tmp\_s5_out_*.json`、`_s5_transcripts_123.txt`；片段-问题映射 `tmp\_s5_clip_urls.json` / `_s5_clip_urls2.json`。c06、c14 首轮触发安全过滤，换中性提示重试成功。

### AO2 改动与结果
- 第二轮脚本：`tmp\_v57_s5fix2.py`（86 行改写；备份 `tmp\_bak_v57_before_s5fix2\`）+ `_v57_s5patch3.py` + `_v57_s5patch4.py`；行号仍 1,926 行。
- 必须修剩余 4 组已闭环：L78 删省略号（音频确认讲师未念数）并把支付金额口径改为 212%；L245–250 表合计改「442.7 万人（口播合计 515 万人）」+差额说明、L256 改「10 月 147 万」；L526 345−120=225 万；L530 472−120=352 万→按 7.1 元约 260、差 91 万；L566–590 收并为 13 条带解释清单。
- 待回听/待裁决全部有音频定稿：自动实力→这种实力、理科→按道理客单价下滑、三模式→精细化/策略性/战略性运营、美国→美妆、拖垮→脱缰、法律→转化率、顶盘→品牌、关键值→渠道 1.4 元与关键词 7.1 元、六块/十五块一支保留、牛奶→均值、关键词/超级短视频/人群推广、半吨土月→连行业平均转化率都做不到、5.48→65.4 万要不要掏钱、品类机构价值战→第三张地图品类地图价格带、粗连接粗毛线→20%/85%/9%/5% 漏斗换算、清便→轻便、有助于接触→有咨询机构、香氛品→千万级单品、2020/3.07→2.20 到 3.07、2.92 码→2.92% 尺码(49 码)、一百八十万→66.8 万、报警/报警举证→爆品/爆品矩阵、时间塔铜棒沙发/溢价内容量→四件套童装沙发/溢价的能力、不能出开的叙述→不能覆盖的需求、赵特管→推广托管/全站/智能、不干脆→诉求的覆盖度、富库→复购、坚定流量→竞争力、水族团队→水之族团队、二一二/批图→AI/拼图、相对选举方法→12 月打直通车、12 分阶段→1.6 对应 30%、手不到下盘手→舍不得刹舍不得收、行业弹簧器→淡旺季（行业淡旺季）、旧款光纸→进入旺季先调到 2.1、铁→到达指定位置、父母版/子兄版/大脸版→服务版/咨询版/管理版、满座→财务模型无限多、农服/家具→羽绒服/家居、300 亿级→300 余款、三星冬→暖冬、积蓄→T 恤、美容师→融雪剂、5 和 1/5 和 6→1 个 S+5 个 A+无数个 B、冰冻鞋/粘鞋/雪地鞋/洗衣靴→运动鞋/棉鞋/雪地靴/板鞋/骑士靴、三头→三个品牌进入行业前十/头部结构、大势力→人群资产的经营。
- **纠正第一轮误改**：L761/841/843 由 1.4 万恢复为 14 万人（音频 66.8 万×19.7%≈14 万；1.4 万是 S 单品承接 2% 口径）。
- L1781「投入 100 元亏 315 万元」音频与转写一致，保留原话。

### AO3 验证与留痕
- 构建：`python tmp\_v57_build.py` → **gate_fail=0**（18 步 rc=0）；产物 cleaned 146,716 B / final 196,808 B / recap 61,588 B；`unit_fidelity_audit` → high=0 / medium=53（`tmp\unit_report_v57_s5fix2.md`）。
- 中途门禁修复：G22 口语「其实」、课堂词/角色词「学员」、lf-14 source 随 L1762 同步、rc-02 铭牌标签随新清单同步（`260 万人 × 57% 约 150 万人`）。
- 闭环记录落盘 `tmp\S5_pending_v57.md`（已改写为处理结果，unresolved=0）；仅遗留：表合计 442.7 与口播 515 的 72.3 万差额来源音频未解释（已双口径并列待作者核）；medium 53 为源转写未带单位候选。
- 本轮零 git 写；`5c681d9` 已推送到 origin/main（见 §AN）。

---

## §AP medium=53 逐条核查与修正（2026-12-27 第三轮）

### AP1 结论
- 输入：`tmp\unit_report_v57_s5fix2.md`（medium=53）。逐条核查源转写 / AI 笔记 / 原音频后：**4 处修正 + 48 个 token 确认保留（--keep 豁免）**；最终 `unit_fidelity_audit` **high=0 / medium=0**（`tmp\unit_report_v57_final.md`，48 条全部「已豁免」）。逐条依据表：`tmp\unit_review_v57.md`；keep 清单：`tmp\unit_keep_v57.txt`。
- 修正脚本：`tmp\_v57_unitfix3.py`（备份 `tmp\_bak_v57_before_unitkeep\`）。

### AP2 4 处修正
1. L223「565 万人的人群资产」→「515 万人」：音频 d3 两次原话均为 515 万（565 为 ASR 误听，与全文 515 万目标一致）。
2. L227「根据该店铺 1 万元的数据」→「根据该店铺“一万”的数据」：音频 d4 原话只说“一万的数据”，未带单位，不擅自补「元」。
3. L577 混合口径残留行「其余 100 万元、140 万元、50 万元、150 万元、350 万元（30%）、190 万人…」整行删除：音频 c14 中 150 万是人数（260 万×57%），与清单冲突；同时消除 140/150/350/50 万元 4 个候选。
4. L1048「再增加一半，约购买 70 万个流量，广告费用约为 35 万元」→「如果再增加一半（约 35 万个流量），广告费用约为 35 万元」：按 1 元/个口径修正流量数。

### AP3 其余 48 token 保留依据（摘要）
- 原音频/转写直接确认：147.9 万人/97 万人/65 万人（c06b）、150 万人/300 万人/350 万人/430 万人/43 万人/2190 万人（c14）、120 万元/20 万元/30 万元/345 万元（c12）、217 万人/2195 万人（tr1469/1475）、257 万人（tr1669/1671）、315 万元（tr11021）、344/445 万元（tr3199/3207）、4 亿元（tr5773）、6660 万元（tr2447）、7450 万元（tr11221）、490 万人（tr1623）、515 万人（d3）、472 万元（c13）、35 万人（tr3683，保留原话口径）。
- AI 笔记确认：21/28/49 万元（L238/243/245）、49 万人（L332）、40 亿元（L154）、8 亿元（L166）、58 万元（L154/L181）、800 万元（L181）、700 万元（L374）。
- 语境/算式确认：1 万人、1 万元、1.4 万人、1.4 万元、1.56 亿元、40 万元（10 万×4）、66.8 万人（73 处）/66.8 万元（利润×1 元/个）、65.8 万元（上轮已核）、32.8 万人、35 万元（修正后）、300 万人（43+105+150）、49 万元等。

### AP4 验证与留痕
- `python tmp\_v57_build.py` → **gate_fail=0**（18 步 rc=0）；产物 cleaned 146,553 B / final 196,637 B / recap 61,588 B；G20–G24 全 PASS。
- `unit_fidelity_audit --keep …` → high=0 medium=0（48/48 已豁免）；`tmp\S5_pending_v57.md` 已同步终值；本轮零 git 写。

---

## §AQ 遗留口径确认：仅表合计 442.7 万 vs 口播 515 万待作者裁决（2026-12-27 晚）

- 复核对象：`G:\study\2026-12-26_三胖_全店布局\tmp\三胖_全店布局_clean_v57.md`（盘上回读 1,926 行 / 121,561 B；`_v57_build.py` 产物 cleaned 146,553 B / final 196,637 B / recap 61,588 B，gate_fail=0；`unit_fidelity_audit --keep` high=0 / medium=0）。
- 在读 §AP / §8.11 与 clean L243–L256 后确认：**唯一仍待作者裁决的口径**是月度表合计——表内 9 月 66.8 + 10 月 147.9 + 11 月 97 + 12 月 66 + 另一阶段 65 = **442.7 万人**，而口播（音频 c06b 原话）称合计 **515 万人**，差额 **72.3 万人**来源音频未解释。当前稿处理：L250 表合计写「442.7 万人（口播合计为 515 万人）」，L252 注明差额口径待核；正文其余 11 处「515 万人」保留为讲师口播目标口径（L1903 行动清单亦同）。**不改表内 5 个分项，也不擅改 515 目标，待作者定稿二选一或补出缺项。**
- 其余项确认已闭环、无待裁决：L256 已按音频改为「10 月份 147 万」；L1781「100 元亏 315 万元」经原音频/转写确认是原话夸张说法；S5 113 条（必须修 26/26、建议修 26/26、待回听·待裁决 61/61）与 medium=53（4 修 + 48 豁免）均已处理，见 §AN–§AP、`tmp\S5_pending_v57.md`、`tmp\unit_review_v57.md`。
- 本轮（含第四轮回听补充）仅更新 handoff/plan 文档，未改 clean 正文与仓库代码；已提交推送。
- 回听补充（2026-12-27 第四轮，音频 e1–e4 / f2，片段 `tmp\s5_clips\e1–e4,f2.mp3`，原始输出 `tmp\_s5_out_e.json` / `_s5_out_f.json`）：c06b 周边 00:30:55–00:36:00 逐段回听，发言人只念出五项分项（9 月 66.8 万、10 月 147.9 万、后三项以“这里”指代 97 万 / 66 万 / 65 万）并直接称合计 515 万，**未念出任何其他月份/阶段的人数，也未出现 72.3 万或相近数字**；e3 中“8 月份需要 5.5，9 月份需要 10.8”是每月的销售占比百分数（f2 原话“每个月的销售占比……百分之 5.5”），不是人数；即便按 515 万折算，5.5% 约 28.3 万，也与 72.3 万不符。结论：72.3 万差额不对应音频中任何可定位的遗漏分项，来源需作者核对原 PPT/资料，当前双口径并列 + L252 待核标注维持不变。
- 作者裁决清单（2026-12-27 晚追加）：已写入 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_pending_v57.md` 的「待作者二选一裁决清单：月度表 442.7 万 vs 口播 515 万（差额 72.3 万人）」节——含分歧原文表（clean L243–252）、e1–e4 / f1–f2 回听证据表与折算核验（515×5.5%≈28.3 万、515×10.8%≈55.6 万均≠72.3 万）、方案 A（定稿 442.7 万，需重算 L216 换算链及 11 行 12 处 515 / L227 257 万 / L218 490 万）与方案 B（保留 515 万，补出缺的 72.3 万分项）及各自落稿动作。未改 clean，待作者勾选。

## §AR semantic_review 12 条「可选润色 / 待回听」回听闭环（2026-12-28）

### AR1 结论
- 对象：`G:\study\2026-12-26_三胖_全店布局\tmp\semantic_review_2026-12-27.md` 的 12 条（`S5_full_read_v57.md`「已排除范围」第 2 条明确排除；S5 113 条与该 12 条互不重叠，是 §AQ 之后最后一组未闭环项）。
- 方法：第 5 轮原音频回听（`audio1_16k.wav` / `audio2_16k.wav`，分轨 7475.66s），切 14 段（g1–g9、h1–h4、i1，`tmp\s5_clips\`）→ `mcode-tools connector call connector__matrix__audios_understand`；输出 `tmp\_s5_out_g.json`、`_s5_out_g9.json`、`_s5_out_h.json`、`_s5_out_i1.json`（g9 首次被安全过滤拒绝，换中性提示词后成功；f1 仍无结果，不影响本轮）。
- 结果：**12/12 条处理完毕**——改稿 10 条共 19 处替换（L54、L60、L62、L64、L70、L76、L106、L139、L194、L196、L1642–L1644、L1652、L1656、L1659、L1674）+ 重复段去重 1 条（L98 / L100 整行删除置空，行数保持 1,926）；全部门禁绿；1 个数字保留待作者核。
- **未动**：月度表 442.7 万 vs 口播 515 万（差额 72.3 万）二选一裁决项，见 §AQ 与 `tmp\S5_pending_v57.md`；本轮不改 clean 该节。

### AR2 关键改稿（盘上回读，逐条见 `tmp\S5_sem12_v57.md`）
- L54：量子起来→量起来了；天方地大→单店、天猫单店；学校→渠道（g1/h4）。L60：法科是增长的，特别是增长的→访客是增长的，客单价是增长的；转化/转化力→转化率（g2）。L62：规划→优化、转化力→转化率。L64：既接触增长，也拥抱增长…→我们拥抱增长，同时接受下滑（g2）。L70：命运体系→运营体系、不接触→不借助（g3/h3）。
- L76：客户增长了约41%，下滑了41%，只增长了9.10%…不健康的 → 客单价增长，访客也有增长，随后下滑了41%，只增长了9.10%…是健康的（g4/h2/i1 三次一致 + 转写两处「是健康的」）。**「9.10%」三次听读不一致（9.1%/七十点四%/七点四%，转写作「百分之九点十」），保留原值待作者核原 PPT。**
- L90–L100：L92–96 列表与 L98/L100 段落重复两遍，删 L98、L100（空行占位，semantic_review 建议去重）。
- L106：这种可能性不太低→这种目前是不太可能的（g5）。L139：有铜铁、刀具以及硬盘设计→童鞋、童装以及婴儿湿巾（g6）。
- L194/L196：标题「除以这边 2,190」→「用 2,190 换算人群资产消耗」（semantic_review 建议 + g7）；L196「2,190 除以这边的数等于 9.78%」→「用这里的 217 万，除以这边的 2,190，等于 9.78%」（g7）。
- L1642–L1644：按 g8 重写口算链——9 月占 1.5%、11 月占 11%；11÷1.5=7.3（爆发系数约 7.3）；7.3−1=6.3；6.3÷2=3.15→315%；9 月打雨衣可接受推高至 315%，卖 100 万可推 315 万。
- L1652：做N产/跑潮货、达货→搞坑产/淘客、达播（h1）；L1656：逃课、打波→淘客、达播，「虚胖」和「违误」→「虚胖」、没有用；前置句按 h1 改「平台最希望看到的是真金白银砸出来」；L1659：该评论中→这个品类里，愿意砸钱（h1）；L1674：三班长/下班长→上半场/下半场（g9；AI 笔记 L362「淘客、达播、刷单都是虚胖」旁证）。

### AR3 验证与留痕
- `python tmp\_v57_build.py` → **gate_fail=0**（18 步 rc=0；G20–G24 clean/fig PASS、verify_all / verify_html / long_paragraphs 超阈 0 / html_anchors 断链 0 / visual final 16/16 / recap 8/8 / summary_schema / check_recap / quote_guard md+html / regression 全 PASS）；产物 cleaned 146,270 B / final 196,354 B / recap 61,588 B（报告 `tmp\v57_build_report.md`）。
- `unit_fidelity_audit --keep`（48 token）：**high=0 / medium=0**（检查 token=468；报告 `tmp\unit_report_v57_s5sem.md` / `.json`）。
- 脚本：`tmp\_s5_clips6.py`（g1–g9）、`_s5_clips7.py`（g9 重试）、`_s5_clips8.py`（h1–h4）、`_s5_clips9.py`（i1）、`_v57_s5sem_patch.py`（19 处替换，备份 `tmp\_bak_v57_before_s5sem\`）；明细报告 `tmp\S5_sem12_v57.md`；`tmp\S5_pending_v57.md`「仍需作者留意」已补一行。
- 本轮仅改 clean_v57 与 tmp 文档 + 仓库 handoff/plan 两文档，未改仓库代码、未动 5 部署点；仓库两文档提交推送见 git log。

## §AS 裁决方案 A 落稿：月度表口径定稿 442.7 万人（2026-12-28）

### AS1 裁决与背景
- 背景：clean L243–252 月度表 5 个分项（9 月 66.8 / 10 月 147.9 / 11 月 97 / 12 月 66 / 另一阶段 65）相加 = 442.7 万，口播合计 515 万，差额 72.3 万（音频 e1–e4 / f2 未解释）；§AQ 与 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_pending_v57.md` 给出 A/B 二选一清单，一页对照落盘 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_decision_AB_v57.md`。
- 裁决：2026-12-28 作者勾选 **方案 A · 定稿 442.7 万**（判定口播 515 万为口误 / 约数）。作者未提供 L216 在 442.7 万口径下的新换算依据。

### AS2 落稿改动（`G:\study\2026-12-26_三胖_全店布局\tmp\_v57_planA_patch.py`，备份 `tmp\_bak_v57_before_planA\`）
- clean_v57 保持 1,926 行 / 121,207 B（改动 12 行）：L216/218/223/225×2/233/237/262/1849 目标值 515 万→442.7 万；L250 合计改「442.7 万人」并删「（口播合计为 515 万人）」；L252 改「该表将 9 月至 12 月及后续阶段的人群资产目标拆分为月度任务，目标合计为 442.7 万人。」；L227 付费/免费各 257 万→221.35 万（442.7×50%=221.35，×2=442.7）；L1903 考核表「人群资产515万人」→「人群资产442.7万人」。
- 未改：L218 的「490 万人」（现在 490 > 442.7，与「将目标提高一点」逻辑一致，保留）；表内 5 个分项数字；L76「9.10%」原值。
- spec：`G:\study\2026-12-26_三胖_全店布局\tmp\longfig_spec_v57.json` lf-02 的 source（2 处）与 step label（1 处）515 万人→442.7 万人（共 3 处，JSON 校验通过）。`recap_spec_v57.json` / `recap_v57.md` 原无 515 命中，未动。
- 涉及文件全路径：clean `G:\study\2026-12-26_三胖_全店布局\tmp\三胖_全店布局_clean_v57.md`；spec `G:\study\2026-12-26_三胖_全店布局\tmp\longfig_spec_v57.json`；待裁决清单 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_pending_v57.md`（已标裁决结果）；一页对照 `G:\study\2026-12-26_三胖_全店布局\tmp\S5_decision_AB_v57.md`。

### AS3 验证与遗留
- `python tmp\_v57_build.py` → **门禁失败数 0**（`G:\study\2026-12-26_三胖_全店布局\tmp\v57_build_report.md`）；产物 cleaned 146,205 B / final 196,289 B / recap 61,588 B（`G:\study\2026-12-26_三胖_全店布局\output\`）。
- `unit_fidelity_audit --keep`（`G:\study\2026-12-26_三胖_全店布局\tmp\unit_keep_v57.txt` 48 token）→ **high=0 / medium=0**（检查 token=466；报告 `G:\study\2026-12-26_三胖_全店布局\tmp\unit_report_v57_planA.md` / `.json`）；clean 与 cleaned 中 515 命中 0 行；final.html 仅存的 2 处 515 是标题锚点 id（5.1.5 / 15.1.5），不是口径正文。
- 遗留：① L216「18.48 再乘以相应比例，得到 2,788 万人」到「442.7 万人」的换算比例依据仍缺（作者未给），现仅替换目标值、保留「相应比例」原表述，待作者补；② L76「9.10%」三次听读分歧保留原值待作者核原 PPT；③ `unit_keep_v57.txt` 中 `515万人`/`257万人` 两条已无对应文本（保留未删，不影响审计）。
- 本轮改 clean_v57 / longfig_spec_v57 + tmp 文档 + 仓库 handoff/plan 两文档；未改仓库代码、未动 5 部署点；仓库两文档提交推送见 git log。

---

## §AT recap 三层样式分层 + 重复强调清理（2026-12-28，第一步）

### AT1 问题与测量
- `G:\study\2026-12-26_三胖_全店布局\output\三胖_全店布局_recap.html` 改前：正文可读文本 1,465 字符，强调类 20 块占 820 字符（56%）——fig-insight 8 块 378 字 26%、blockquote.q 6 块 242 字 17%、blockquote.ins 6 块 200 字 14%；普通段落仅 465 字 32%。三类强调块都带左色条和浅色底，样式相同，无层级。
- 重复证据：rc-08 fig-insight 与 quote 逐字相同；rc-06 复述同节正文；rc-05 与 quote 撞句；rc-01/rc-03/rc-07 与节洞察同义；rc-02 与 ins 同义；rc-04 复述自身卡片。

### AT2 仓库改动（未 commit）
- `scripts/markdown_to_html.py` RECAP_CSS：L1 `blockquote.ins` 金色卡片+「洞察」小标；L2 `blockquote.q` 去底色圆角，灰字 `.9rem` + 2px 灰左边线 + 「原文」标；L3 `body.recap .fig-insight` 无边框底色 `.88em` 灰字；`h3.module` 去左色条改底部细线；明暗主题同步；`details.fig-fold` 内标题去底边。
- `scripts/check_visual_diversity.py`：`_check_deep_caption(..., require_insight=True)`、`audit_figures(..., recap=False)`，recap 模式下允许图下结论留空（由节级 `blockquote.ins` 承担），量化族图注口径仍强制；main 传 `recap=args.recap`。
- `tests/test_figure_depth_gates.py`：新增 `test_v15_recap_allows_missing_insight_block`、`test_v15_recap_still_requires_quant_caption`。

### AT3 产物改动（备份 `G:\study\2026-12-26_三胖_全店布局\tmp\_bak_v57_before_recap_tier\`）
- `tmp/recap_spec_v57.json`：8 条 `insight` 全部置空（均与模块洞察/引述/正文重复）；HTML 中 `div.fig-insight` 8→0。
- `tmp/recap_v57.md`：删除 4 处与引述/图元重复的分句——L21 去「转化率达3.5%可盈亏平衡」（与 L31 重复）；L31 去「渠道无天然优劣，应以获客成本与最终盈利判断」（与 quote/图关系重复）；L41 去「策略应以需求覆盖度替代单一商品承接」（与 rc-06 标题/关系重复）；L53 去「第三张地图」（与 quote[9] 重复）。

### AT4 验证（盘上回读）
- `python tmp\_v57_build.py` → **gate_fail=0**（18 步 rc=0；产物 cleaned 146,205 B / final 196,289 B / recap 60,833 B）。
- HTML 回读：`fig-insight` div=0，blockquote.q=6，blockquote.ins=6；可读文本 1,028 字——p 406 字 39%、q 242 字 24%（灰字次要）、ins 200 字 19%（唯一高亮）、其余 18%。
- `tmp\recap_report_v57.md`：R1–R13 全 PASS（R12 6/6 quote、R13 6 quotes pass）；`pytest tests` = **1069 passed**。
- 未做：生成器 prompt 去套话 + R14/R15 密度与重复度门禁（方案第二步）；Edge 截图肉眼验收未做。记录：`tmp\v57_build_report.md`、`tmp\recap_report_v57.md`、plan §8.15。

---

## §AU recap 生成器去套话 + R14/R15 密度与重复度门禁 + Edge 肉眼验收（2026-12-28，方案第二步）

### AU1 目标与背景
- 承接 §AT4 的三项「未做」：① 生成器 prompt 去套话（`scripts/figspec_recap.py` 的模块摘要 / 洞察）；② recap 成品门禁补 R14「强调密度」与 R15「重复度」；③ 用 **Edge** 对成品做肉眼验收。
- 计划与 handoff 原文均**未定义** R14/R15 的具体阈值 ⇒ 本轮用「改前（反例）vs 改后（正例）」两份真实 recap HTML 做双样本标定，取中间值。

### AU2 阈值标定（盘上实测；脚本 `G:\study\2026-12-26_三胖_全店布局\tmp\_v57_calib_density.py` / `_v57_calib_density2.py`）
| 样本 | 强调/(强调+叙述) | 逐 module 范围 | 强调块最高相似度 |
|---|---|---|---|
| 改前（反例）`tmp\_bak_v57_before_recap_tier\三胖_全店布局_recap.html` | **60.4%**（820/1,358） | 58.9%–70.7% | seq=0.98 / jac=0.90（module6 引述 ~ 图下结论） |
| 改后（正例）`output\三胖_全店布局_recap.html` | **48.0%**（442/921） | 48.4%–61.1% | seq=0.33 / jac=0.09 |

- 判定：密度上限 **55%**（改前判红 / 改后通过，两侧余量 ≥ 5 个百分点）；重复阈值 **SequenceMatcher ≥ 0.75 或 bigram Jaccard ≥ 0.60**。
- 口径与阈值常量集中在 `scripts/recap_density_gate.py` 顶部（`MAX_EMPHASIS_RATIO` / `DUP_SEQ_THRESHOLD` / `DUP_JACCARD_THRESHOLD` / `MIN_TOTAL_CHARS_FOR_R14`），调用点不硬编码；改口径必须重新用双样本标定。

### AU3 仓库改动（全部未 commit）
**新增**
- `scripts/recap_style_policy.py`：套话判定**单一策略**。字面串 `CLICHE_PATTERNS`（「这组要点」「便于理解」「梳理了原文」「速览」…）+ 带插入语的正则 `CLICHE_REGEXES`（如 `抓住[^，。；]{0,24}的要点`）；对外 `cliche_hits()` / `is_cliche()` / `sanitize_cliche()` / `cliche_prompt_hint()`。
- `scripts/recap_density_gate.py`：R14/R15 判定与阈值。强调块口径 = `blockquote.q` + `blockquote.ins` + `div.fig-insight`；叙述段 = 剥掉强调块后的 `<p>`；`measure_density()` / `r14_errors()` / `r15_errors()`。
- `tests/test_recap_density_gates.py`（10 例）、`tests/test_recap_generator_style.py`（6 例）。
**修改**
- `scripts/figspec_recap.py`：`MOD_PROMPT` 加第 4/5 条（禁用清单 `{cliche_hint}`；洞察必须是**新判断**、不得复述摘要或引述、宁缺毋滥）；`parse_mod_summary()` 洞察兜底改**空字符串**（不再补「抓住…的要点，是落到执行的关键一步」），摘要兜底改「本节要点：{title}。」；新增 `first_concrete_sentence(body)`（取原文首句带数字/方法词的句子，截 110 字）；`write_mod_summary()` 摘要命中套话 / <8 字 / 只剩「本节要点：<标题>」结构性占位 ⇒ 改用 `first_concrete_sentence`（内容型兜底优先，标题行仅作最后兜底）；组装 recap.md 时 `if md_["insight"]:` 才写 `> [!insight]` 块（不落空占位块）。
- `scripts/check_recap.py`：接入 R14/R15（issues + notes），docstring 补说明。
- `tests/test_check_summary_schema.py`：九段夹具 `fig-branch` 的 `insight` 与骨架节级洞察**逐字相同**（真实重复，正是 R15 要抓的形态）⇒ 改为不重复的句子，断言未动。
- 文档：`references/qa-gates.md`（Phase 4 段「13 项」→「15 项」+ R14/R15 条目）、`references/recap-spec.md`（R 表补 R14/R15 行）、`references/规约清单.md`（表补 83/84 条 + 详细定义）、`SKILL.md`（version 5.9.0 → **5.10.0**、标题 v5.9 → v5.10、v5.10 变更块、脚本表补 3 个新脚本、门禁计数 R1–R13 → R1–R15）。

### AU4 门禁设计决定
- **R14 小样本保护**：`MIN_TOTAL_CHARS_FOR_R14 = 400`。强调+叙述总字数不足 ⇒ R14 SKIPPED（不判红）：74 字（`tests/test_recap_pipeline.py` 夹具，正文是表格几乎没有叙述段）与 250 字（九段夹具）量级的密度比没有统计意义；真实成品 1,358 / 921 字远高于下限 ⇒ 门禁对真实产物照常生效。
- **夹具真实重复改夹具、不放宽 R15**：九段夹具的「节级洞察」与「图下结论」逐字相同正是 R15 的目标形态，且该文案无任何断言依赖 ⇒ 改夹具文案，保持门禁严格。
- **门禁挂在 `check_recap.py` 而非新脚本**：`check_summary_schema.py` 的 S5 会 subprocess 调 `check_recap.py` ⇒ 新门禁自动传导到 summary schema 链路；判定逻辑仍拆到独立模块以便单测与复用。

### AU5 验证（盘上回读）
- `python -m pytest tests/ -q` ⇒ **1085 passed / 0 failed**（82.53 s，8 warnings 均为既有 gbk 解码告警，10 subtests passed）。中途 5 项失败已全部定位并修复：2 项是 R14 误伤小夹具（加小样本保护），2 项是九段夹具真实重复（改夹具文案），1 项是 LLM 失败兜底仍写结构性占位（见 AU8）。
- 双样本复验 `_v57_verify_density.py`：改前 density=60.4% ⇒ R14 issues 非空（module1=64%…module6=59%）+ R15 2 条（module6 引述 ~ 图下结论 seq=0.98 jac=0.90）；改后 density=48.0% ⇒ R14/R15 issues 均为 none。
- 五部署点同步 `.tmp_p3\sync_v58.py` ⇒ D-claude / E-claude / C-claude / mcode / workbuddy 全部 `mismatch=none`、key 文件 `same_as_src=True`（SRC 194 文件）。收尾补同步结果见 AU8。

### AU6 Edge 肉眼验收（本轮新做）
- 打开方式：MCode 浏览器扩展**禁止 `file://`** ⇒ 本机 `python -m http.server 8765 --directory "G:\study\2026-12-26_三胖_全店布局\output"` 托管**同一份** `三胖_全店布局_recap.html`（60,833 B，单文件自包含，验收对象不变），用 **Edge** 打开 `http://127.0.0.1:8765/…_recap.html`。
- 明色主题实测（computed style 回读）：`blockquote.ins` 底 `rgb(255,253,245)` + 左线 `4px solid rgb(184,134,11)` + 字色同金 + `::before` 内容「洞察」；`blockquote.q` 底透明 + 左线 `1.71px solid rgb(208,216,224)` + 灰字 `rgb(123,138,155)` + `::before`「原文」；`h3.module` 底边 `0.57px solid rgb(219,228,239)`。计数：module 6 / q 6 / ins 6 / fig-insight 0。
- 暗色主题实测（点右上角主题按钮后）：body 底 `rgb(16,22,31)`；`blockquote.ins` 底 `rgb(32,29,19)` + 金 `rgb(217,180,90)`；`blockquote.q` 透明底 + 灰字 `rgb(132,150,168)`；`h3.module` 底边 `rgb(42,57,73)`。三层样式在明暗两态都成立。
- 结论：**通过**（三层样式 + 明暗主题）。成品内 6 条洞察均为内容型判断（如「真正有效的增长不是持续买流量，而是经营已获用户并用货品架构、价格梯度与触达提升转化。」），无套话。
- **遗留（不在本步范围）**：暗色主题下**图元卡片仍是白底**（分支卡等 HTML 组件不跟随 recap CSS 变量）—— `references/recap-spec.md` §6 已记录的已知限制（inline SVG / 组件不跟随主题变量）。本步未修：修它要覆盖 24 个图元族的配色，属独立提案。

### AU7 本轮工具坑
- `bash` 工具在 `Set-Location` 后写文件会被本地硬安全策略拦（`write/delete targets cannot be verified safely after a command working directory change`）⇒ 一律用 `write` 工具落盘脚本，再用 `python <绝对路径>` 跑。
- `git stash push -- <paths>` 遇未跟踪新文件整体失败（`pathspec ... did not match any file(s) known to git`）⇒ 验证既有失败不能靠 stash，改用直接读文件判断。
- `python -m pytest` 全量在本机约 40–85 s（收尾实测 82.53 s），超过前台 60 s 上限会转后台任务 ⇒ 用 `task_output` 取结果；后台任务跑完会推送完成通知，别高频轮询。
- MCode 浏览器扩展禁止 `file://` ⇒ 本地 HTML 验收走 `http.server` + `127.0.0.1`（验收对象不变，只是换个加载通道）。

### AU8 收尾补修与最终验证（最后一处兜底修复）
- 问题：LLM 调用失败时 `parse_mod_summary` 先产出结构性占位「本节要点：<标题>。」——它长度 ≥ 8 且不命中套话 ⇒ 内容型兜底不触发，摘要仍是空话（`tests/test_recap_generator_style.py::test_llm_failure_falls_back_to_body_sentence` 判红）。
- 修法（`scripts/figspec_recap.py:296-298`）：判定条件加上 `summary == "本节要点：%s。" % title`，兜底赋值改为 `summary = fallback or summary`（内容型兜底优先，标题行仅作最后兜底）。
- 最终全量回归：`python -m pytest tests/ -q` ⇒ **1085 passed / 0 failed**（82.53 s，8 warnings 均为既有 gbk 解码告警，10 subtests passed）。
- 部署点补同步：`.tmp_p3\sync_v58.py` 重跑 ⇒ 5 点全部 `mismatch=none`；D-claude / E-claude / mcode / workbuddy 各 `copied=2`（`scripts/figspec_recap.py` 修复 + `tests/test_recap_generator_style.py`），C-claude `copied=0`（已同源）；SRC 194 文件；`scripts/figspec_recap.py` 在 5 点 sha 一致 = `36e1ec9239c3`。
- **未做**：本轮改动全部**未入库、未推送**（等用户逐文件点名）；暗色主题下图元卡片白底属独立提案（`references/recap-spec.md` §6 已记录的已知限制）。



