---
topic: 对标微信输入法 AI 录音笔 · 图示表达力 v5.0 路线
date: 2026-12-25
status: 已确认执行；P0–P4 与 P9（图示表达力 v5.1/v5.2）已落地；P5 动态抓包四轮收口（prompt 原文为云端密文，未取得）；P6 待授权、P7 待用户打分、P8 入库待逐文件点名（2026-12-26 回填）
author: 主会话（grilling 14 问收口）
---

# 计划 · 逆向 AI 录音笔 → 图示表达力 v5.0

## 0. 一句话目标

把 long-doc-processor 的图示产出，从「有图」提升到「像微信输入法 AI 录音笔 recap 那样的密度与观感」，
并在此过程中把**图元说错话**的漏洞补死。

## 1. 背景与已知事实（本轮已核，非推断）

| 事实 | 证据 |
|---|---|
| 现状：16 族图元枚举，15 个有 builder | `scripts/render_figures.py:33-51`（FIG_TYPES）/ `:528-543`（BUILDERS） |
| 「交互」族无 builder，`BUILDERS[ftype]` 直接索引 ⇒ 传该族即 KeyError | 同上；文件头 `:12` 自认「P3 前置留空」 |
| 长文 15 图元 / recap 13 图元；对照样本 4 页 **58 figure / 27 inline SVG** | `handoff-2026-12-18-v434-rerender.md:80-82` |
| 门禁**完全不约束密度**：V4/R2 只管单一类型 ≤60%，R7 是密度上限，0 图元时 `check_visual_diversity.py:85-88` 直接判 OK | `scripts/check_visual_diversity.py:10-15,90-152`；`scripts/check_recap.py:15-24,98-224` |
| 门禁**完全不检查图元内容是否忠于原文**（数值抄错 / 关系画错 / 引用挂错人全都能过） | 同上，V1–V6 逐条核对 |
| 4 份取证样本齐全，且是**服务端渲染的自包含 HTML/CSS、零 JS** | `C:\Temp\vt1..vt4_frame.html`（50,906 / 81,328 / 68,924 / 58,576 B）、`vt_census.txt`、`fetch_vt.py` |
| 抓取手法：`/wetype/api/getVoiceRecorderFrame?share_token=…` + Referer | `optimization-plan-v4.28-2026-12-15.md:3-11` |
| 用户提供的安装包 `F:/soft/03system/wetype_installer_official_p_72.exe` 是 **NSIS 下载器壳**（2.86 MB，含 23 处 download），不含本体 | 本轮实测：文件头 MZ、NSIS 特征 2 处、wetype 168 处、download 23 处 |
| **客户端真身已安装**：`C:\Program Files\Tencent\WeType\3.0.4.40\`（`wetype_renderer.exe` / `wetype_server.exe` / `wetype_service.exe` / `wetype_installer.exe` + `wetype_tip_{arm,arm64,arm64ec,x64}.dll`），另有 `WetypeCore_3.0.4.40\` | 本轮实测目录扫描 |
| REA CLI **6.8.0 可用**（`C:\Users\Duanyi\AppData\Roaming\npm\rea.ps1`），但**未注册 MCP**（`tool_search` 0 命中，`.minimax\mcp.json` / `.claude.json` / `.claude\settings.json` 均无）⇒ 活体工具（`capture_browser_scenario` / `list_browser_targets`）本会话不可直调 | 本轮实测 |
| REA 技能文档**无任何「第三方/商业软件」限制条款**，只有「在用户请求范围内」的通用要求 | `reverse-engineer-anything/SKILL.md:91,443-447` |
| 技能 LLM 步骤**只能用 `MiniMax-M3`**（`M3.1-Flash` 是强制 thinking 模型，`_llm_vision.call_vision` 会抛 AttributeError） | `handoff-2026-12-18-v434-rerender.md:135-136` |
| 测试基线：413 passed + 46 failed + 16 errors（failed/errors 为既存债） | `handoff-2026-12-18-v434-rerender.md:139` |

## 2. 已拍板的决策（grilling Q1–Q14）

| # | 决策 | 用户选择 |
|---|---|---|
| Q1 | 逆向深度 | **A+B+C**：产物侧 + 流程侧 + 客户端深挖，三路并行 |
| Q2 | 验收标准 | **D**：密度（A）+ 版式丰富度（B）做可自动化门禁，观感对齐（C）做人工盲评 |
| Q3 | 改造范围 | **B**：recap 与长文**都改** |
| Q4 | 取证素材 | **C**：先静态（现有样本 + 新抓成品），需要喂音频时再单独申请授权 |
| Q5/Q9 | 交互族 | **B+C**：补纯 CSS builder，并修掉 KeyError 崩溃 |
| Q6 | 提取物使用 | **C**：提取到什么用什么 |
| Q7 | 长文红线 | **C**：允许 LLM 显式构图（走 `--spec`），**图元门禁与正文门禁分离**，优化图元门禁以避免图元错误 |
| Q8 | 密度口径 | **B**：recap 每 module ≥1 图元；长文按字数定下限 |
| Q10 | REA MCP | **C**：先用 CLI 探路，真需要活体取证时再注册（注册需重启客户端） |
| Q11 | 门禁分离口径 | **B+C**：解耦但**保留跨门禁溯源**；新增一组显式的「图元错误清单」规则 |
| Q12 | 长文密度 N | **A**：每 **800 字** ≥1 图元，写成可调参数，默认 800 |
| Q13 | 公开仓库边界 | **C**：提取到的证据与原文**全部进仓库** |
| Q14 | 落地方式 | **C**：计划确认后立即执行 P0（只读、零风险），后续阶段按授权点逐段确认 |

> **Q13=C 的记录**：用户在被明确提示「源仓库 `kizemo/long-doc-processor` 已公开推到 GitHub，
> 写入对方内部 prompt/模板等于公开发布腾讯私有资产」之后，仍选择 C。
> 本计划按用户决策执行，不再二次劝阻；实施时须把该决策原样记入 handoff，
> 并在提交前向用户复述一次即将入库的内容清单。

## 3. 阶段划分

### P0 · 静态取证（只读，零风险，计划确认后立即执行）

| 任务 | 产出 |
|---|---|
| P0-1 精析 4 份样本：图元类型全表、版式类全表（去重）、每页/每模块密度、语义色用法、inline SVG 的使用场景 | `docs/evidence/recorder-figure-census.md` |
| P0-2 探测客户端载体：`WeType\3.0.4.40\` 与 `WetypeCore_3.0.4.40\` 内是否有 `app.asar` / JS bundle / 资源包 / 模板文件；列出可分析载体清单 | `docs/evidence/wetype-artifacts.md` |
| P0-3 若 P0-2 命中 JS/asar：用 `rea` CLI 6.8.0 跑 `analyze_javascript_application`，定位录音笔模块入口 | `docs/evidence/rea-*.json`（REA evidence bundle） |
| P0-4 与我方产物做结构对比（我们的 recap vs 样本 recap），列出「样本有、我们没有」的版式模式清单 | `docs/evidence/gap-matrix.md` |

**不做**：不安装、不运行、不修改客户端；不喂音频；不注册 MCP。

### P1 · 图元门禁升级（Q11 = B+C）

| 任务 | 落点 |
|---|---|
| P1-1 门禁解耦：正文门禁（`verify_all.py` 等）不再判定图元；图元错误只影响「丢图」，不影响正文结论 | `scripts/verify_all.py` 等 |
| P1-2 **保留跨门禁溯源**：`source` 仍须能在正文逐字命中 | `check_visual_diversity.py` V2 / `check_recap.py` R3 维持 |
| P1-3 新增「图元错误清单」规则组（任一命中即丢图并写报告）：<br>① 数值与原文不符 ② 关系边/因果在原文无依据 ③ 引用归属错误 ④ 图元标题/图注与 data 矛盾 ⑤ 单位或口径不一致 | `check_visual_diversity.py` 新增 V7–V11 |
| P1-4 规约与 qa-gates 同步 | `references/规约清单.md`、`references/qa-gates.md` |

**这是本次计划里优先级最高的一项**——密度是「不够好」，图元说错话是「错的」，后者更严重。

### P2 · 密度下限（Q8=B / Q12=A）

| 任务 | 落点 |
|---|---|
| P2-1 recap：每 module ≥1 图元，写成 `check_recap.py` 新规则 R9 | `scripts/check_recap.py` |
| P2-2 长文：每 800 字 ≥1 图元，参数 `--min-figures-per-800-chars`（默认 800，可调） | `scripts/render_figures.py` + `check_visual_diversity.py` |
| P2-3 提升自动发现命中率（当前仅表格/有序列表/无序列表/年份段落四类触发），优先于放宽标准 | `scripts/render_figures.py` |

**红线**：不加密度不得靠降低标准——溯源逐字、不伪造关系、宁缺毋滥三条不动。

### P3 · 版式补齐（Q2=B）

依据 P0-4 的 gap 清单，补齐样本有而我们没有的版式模式（行内混排、单模块多图元、分页节奏等）。
具体族清单**待 P0 结论**，本阶段不预设。

### P4 · 交互族（Q5/Q9 = B+C）

| 任务 | 落点 |
|---|---|
| P4-1 `BUILDERS[ftype]` 改安全查表，缺 builder 时跳过并写报告（消除 KeyError） | `scripts/render_figures.py:602-605` |
| P4-2 补「交互」族纯 CSS builder（折叠 / 切换已有基础，扩展为完整族） | `scripts/render_figures.py` + `markdown_to_html.py` |

**约束**：recap 零脚本红线（R8）不动 ⇒ 只做纯 CSS 能做到的形态。

### P5 · 客户端流程逆向（Q1=C / Q6=C / Q13=C）

从 P0-2/P0-3 定位到的载体里，提取 AI 录音笔的**录音处理流程**：分段 → 转写 → 提炼 → 配图决策，
以及其 prompt / 模板 / 参数。产出写进仓库（Q13=C）。

**需授权点**：若 P0-2 未命中可静态分析的载体，需要运行客户端或抓包时，**停下来向用户申请**。

### P6 · 黑盒对照实验（Q4=B）

**需授权点 · 必须单独申请**：准备若干段已知内容的音频，走一遍 AI 录音笔流程，
对照输入与输出反推其分段/提炼/配图决策规律。仅在 P0+P5 仍无法反推决策规律时才申请。

### P7 · 人工盲评（Q2=C）

同样内容，我方 recap 与 AI 录音笔 recap 并排，第三方盲评「信息层级 / 阅读节奏」谁更好。
这是唯一能回答「满不满意」的标准，无法自动化，**必须人工做**。

### P8 · 同步四部署点（需授权）

源仓库 `F:` / `D:\Users\Duanyi\.claude\skills` / `E:` / `C:` cc-haha / mcode。
**需授权点**：commit / push 一律逐文件点名，禁用 `git add -A` / `git add .`。

## 4. 验收标准（Q2=D 三项）

| 项 | 判据 | 自动化 |
|---|---|---|
| A 密度 | recap 每 module ≥1 图元；长文每 800 字 ≥1 图元 | ✅ 门禁 |
| B 版式 | P0-4 gap 清单逐条清零 | ✅ 清单比对 |
| C 观感 | 并排盲评胜出 | ❌ 人工 |

**附加硬门禁**（不因加密度而放宽）：图元错误清单零命中；溯源逐字 100%；零位图；recap 零脚本；
单一类型 ≤60%；测试 failed/errors 不高于基线 46/16。

## 5. 风险

| 风险 | 处置 |
|---|---|
| 加密度逼出凑数图元，违反「宁缺毋滥」 | 靠提升自动发现命中率（P2-3），不靠放宽标准；图元错误清单兜底 |
| 长文六重守恒 / 数值零丢失被破坏 | 长文路径 `--replace` 禁用；图元默认不删正文 |
| 客户端无可静态分析载体 | P0-2 结论为准；届时向用户申请运行/抓包授权 |
| Q13=C 的公开发布风险 | 用户已决策；提交前向用户复述入库清单 |
| LLM 额度 | 图元 spec 生成只用 `MiniMax-M3`；M-Plan 按 5 小时块计 |
| 上下文耗尽 | 本计划各阶段独立成轮；P0 产出全部落盘，不回灌对话 |

## 6. 授权点汇总

| 阶段 | 是否需要用户再次授权 |
|---|---|
| P0 静态取证 | ❌ 计划确认即可执行（只读） |
| P1–P4 门禁/密度/版式/交互 | ❌ 计划确认即可执行 |
| P5 客户端逆向（若需运行/抓包） | ✅ 需要 |
| P6 喂音频黑盒实验 | ✅ 需要 |
| P7 人工盲评 | ✅ 需要用户参与 |
| P8 commit / push / 四部署点同步 | ✅ 需要，逐文件点名 |
| 注册 REA MCP（需重启客户端） | ✅ 需要 |

---

## 7. 执行状态回填（2026-12-26）

> 本表按 `handoff-2026-12-25-ai-recorder-v5.md` §A–§V 盘上记录回填；原 §3 各阶段条目保留为原始计划文本。

| 阶段 | 状态 | 证据 / 说明 |
|---|---|---|
| P0 静态取证 | 完成 | `docs/evidence/recorder-figure-census.md`、`wetype-artifacts.md`、`gap-matrix.md` |
| P1 图元门禁升级 | 完成 | V7–V11 图元错误清单；R9 图元密度；门禁解耦 + 跨门禁溯源保留（§A–§D） |
| P2 密度下限 | 完成 | R9（recap 每 module ≥1 图元）；`render_figures.py --min-figures-per-800-chars`（默认 800，可调） |
| P3 版式补齐 | 完成 | 24 族全量 builder；真实清洗稿 24/24 族验证闭环（§T/§U/§V + 交互族 5 形态 `.tmp_probe/schema-interactive/`） |
| P4 交互族 | 完成 | `BUILDERS.get` 安全查表消除 KeyError；纯 CSS 6 形态（折叠 / 切换 / 提示 / 标签页 / 翻面 / 清单）均通过真实稿 recap 门禁 |
| P5 客户端流程逆向 | 取证收口（待用户裁决） | 静态探针两轮（`wetype-artifacts.md` §6）；动态抓包四轮（`p5-dynamic-capture-2026-12-26.md` §7–§9）：取得 WS 隧道与 CmdId 观察（4814/36 创建分享，属推定）、分享页 / 完整 recap HTML / 封面图；body 为应用层密文 ⇒ prompt 原文未取得（不编造） |
| P6 黑盒对照实验 | 未做（需授权 + 音频） | — |
| P7 人工盲评 | 材料就绪，待用户打分 | `G:\study\阿伟低价引流\review\blind-review-kit-v2.html` + sample-A/B/C |
| P8 四部署点同步 / 入库 | 部分已入库；当前候选待逐文件点名 | 已入库 e6c48d5 / 2ff8605；待入库 5 文件：`scripts/check_summary_schema.py`、`scripts/render_figures.py`、`tests/test_check_summary_schema.py`、`references/figure-contract.md`、`references/recap-spec.md`（禁 `git add -A` / `git add .`） |
| P9（后续追加）图示表达力 v5.1/v5.2 | 已落地 | 深度路线 24 族、逐图主题 K1、图号交叉引用 K2（V18）、真实交付物 v438（§I–§K） |
