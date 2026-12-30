# long-doc-processor 完整运行手册（v5.18 原版 SKILL.md 核心段）

> 从 SKILL.md 迁出（v5.19.0 skill-forge 瘦身）；逐字保留。需要完整表格/细节时按需读取。

## 🚫 Gotchas（必看，反模式清单）

## 🚫 Gotchas（必看，反模式清单）

| 不要做 | 因为 |
|---|---|
| **不要保留讲师资历/讲师简介/讲师介绍/自我介绍类 H2/H3/H4 标题** | v4.9 必查（H3-LECTURER-BIO）：这类段是讲师铺垫/培训广告，2026-08-05 大城任务保留 14 行 `1.1 讲师资历与学员痛点` 段是反例；改为删除整段 |
| **不要在 D0 purify 后保留 `##### N.M.Z.W` 4 级嵌套 H5 标题** | v4.9 禁止 H5（verify H4-NUMBERING 仅识别 N.M.Z 三级）；必须降级为 H4 下的加粗子标题 `**N.M.Z.W 标题**`；2026-08-05 大城任务 20 个 H5 残留是反例 |
| **不要让 H3/H4 下只挂 1 个次级标题且自身无引言** | v4.9 必查（NO-SINGLE-SUBHEADING）：冗余结构应合并（删 H3 升级 H4，或删加粗子标题并入 H4）；2026-08-05 大城任务 7 处冗余（6 H4 + 1 H3）反例 |
| **不要跳过合并后的"总结与行动建议"章节** | v4.9 必做：所有 long-doc 任务合并完成 → 渲染前必须新增 `## N 总结与行动建议` H2，含 N.1 全文要点回顾 / N.2 可执行行动清单（表格）/ N.3 决策流程图；缺失视为任务未达标 |
| **不要把单个音视频总结当长文档处理** | 用户问"总结一下这段视频"应路由到 `claude-real-video`；本 skill 用于"多份素材合并 + 结构化 + 出 HTML" |
| **不要把短文档（< 5 页）丢进来** | 流水线开销比收益大；用 `docx` 直接转即可 |
| **不要在 SKILL.md/正文里复读每条规约定义** | 规约细节在 `references/规约清单.md`，跑 verify 即可；正文里只放"做 / 不做"决策信号 |
| **不要在 `<stem>_transcript_raw.md` 上跑净化** | 它含 ASR 时间戳；净化输入应是术语校验后的 `<stem>_transcript.md` |
| **不要靠 LLM 净化纠正术语错误** | 实测 LLM 是放大器（raw 14 处错 → cleaned 36 处错）。必跑 `post_pass_terms.py` L3 兜底 |
| **不要把术语替换留到下次再说** | 每条新术语同步在 `post_pass_terms.py` 的 `SAFE_REPLACEMENTS` 表加一条 |
| **不要试图合并跨语言文档** | 中英混排会触发乱码 + 编号冲突；先单独跑 |
| **不要跨会话复用 `crv-out-*` 目录** | claude-real-video 自动升级 whisper 模型，缓存可能漂移 |
| **不要把"v4.4 重大变更"当正文读** | changelog 是给开发者看的；模型只看当前生效的指令 |
| **不要用 `python <skill-script> --help` 探查 CLI** | 部分 skill 脚本（已知 `reorganize_to_skeleton.py`）的 main() 守卫失效，`--help` 也会执行 main() 副作用并写垃圾到工作目录；改用 `Read` 工具读脚本顶部 argparse 段 |
| **不要在非 蒋太帅 MP3 项目用 `reorganize_to_skeleton.py`** | 该脚本 `SKELETON_CHAPTERS` / 路径 / 关键词表都硬编码 蒋太帅；少壮/老草/其他讲座调用必报 FileNotFoundError 或归类错乱；改写项目级 merge 脚本替代 |
| **不要默认选 ASR 模型** | v4.8 起 Step 0 必做：向用户展示 5 个模型选项 + 时长预估表，用户选定后再执行；默认选 turbo GPU 浪费时间（高精度但慢）或 base CPU 浪费精力（快但低质） |
| **不要把交付物放在 Step 0.5 选定的 `OUT` 之外** | v4.25：`<OUT>/<stem>_cleaned.md` + `<OUT>/<stem>_final.html` 必须同在 `OUT` 根目录；`OUT` 由 Step 0.5 三选一定（① `AV_DIR` ② `AV_DIR/<首个音视频名>` ③ `AV_DIR/output`）；中间件一律进 `AV_DIR/tmp/` |
| **不要跳过 Step 0 / Step 0.5 直接开始 ASR** | 新会话首问 2 步：Step 0 选 ASR 模型 + 时长预估；Step 0.5 三选一定 `OUT`（① 同目录 ② 同名子目录 ③ `output`）；用户决策后再执行 |
| **不要混淆 INPUT_STEM 与 OUTPUT_STEM** | `INPUT_STEM` = 音视频文件名；`OUTPUT_STEM` = 交付文档文件名；选项②时二者相同，选项①③时 `OUTPUT_STEM` 单独确认（别用音频流水号 `01.第一天上午` 当文档名） |
| **不要在 H1 标题下保留文档元描述（"本文档由视频转录净化整理..."）** | v4.10 必查（NO-DOC-META-HEADER）：元描述是冗余信息，最终读者关心内容不是元数据；2026-08-10 边界标品任务首版 H1 下出现 1 段 90 字符元描述是反例，必须删除 |
| **不要在正文保留"学员/讲师/主讲导师/大力老师"等人称角色** | v4.10 必查（NO-ROLE-PERSONA）：通用角色化润色是核心原则，"案例店铺/商家/运营团队/某案例"替代人称；2026-08-10 边界标品任务 11 处"学员"用法全部需要润色是反例；例外：直接引用讲师原话（带引号）可保留 |
| **不要用"有学员提出/学员问/Q："作为问答体例开头** | v4.10 必查（FAQ-PATTERN）：统一用 "FAQ：" 开头；2026-08-10 边界标品任务 1 处"有学员提出：新店铺..."改为 "FAQ：新店铺..." 是反例修复示范 |
| **不要在 markdown 引用图片路径用反引号（`img/xxx.jpg`）** | 渲染会变成 `<code>` 而非 `<img>`；改用真正的图片语法 `![alt](img/xxx.jpg)`；2026-08-10 边界标品任务 5 张关键帧笔记初始用反引号导致 verify_html 不识别 `<img>` 是反例 |
| **不要绕过 `memory_guard` 直接 `subprocess.run` 跑音视频处理** | 本机被 ffmpeg 打死过 4 次（单进程提交 99~107 GB，系统 commit limit 被打穿，dwm / 输入法 / 远程控制连锁死）；上限必须由内核在**分配点**强制，`CREATE_SUSPENDED → AssignProcessToJobObject → NtResumeProcess` 零竞态（`references/memory-safety.md`） |
| **不要在长音视频上裸跑「先看看会怎样」** | 危险形态是**间歇性**的（8 次炸 1 次）；采样监控（20 ms 轮询 + 6 GB 就杀）拦不住分配风暴；先跑预算检查（`estimate_asr_peak_mb`），超了换小模型或分段 |
| **不要用 `text=True` 却不指定 `encoding` 读子进程输出** | 本机 locale 是 cp936(GBK)，子进程输出里一个 GBK 非法字节就让读取线程抛 `UnicodeDecodeError`；必须 `encoding="utf-8", errors="replace"` |
| **不要在 LLM 后端不可用时假装跑完了** | `call_vision` 后端不可用会抛 `LLMBackendError`；若你绕过了它，净化步骤会 fail-soft 保留原文，交付一份**没净化过**的 cleaned.md 且全程无报错。`verify_all.py` 的 `LLM_STEPS_EXECUTED` 规则就是抓这个的 |
| **不要相信「流水线 exit 0 = 质量达标」** | exit 0 只说明没崩；质量判据是 `verify_all.py` 全部 PASS + `regression_test.py` 通过 |
| **不要在 crop_box 已目视校准后还留着 5% 内缩** | 5% 内缩是给未校准的 LLM 坐标兜底的；坐标已人工量过就传 `--inset-pct 0`，否则整页 PPT 表格会被切掉整列（实测） |
| **不要对任意文档直接跑 `post_pass_terms.py`** | 它的规则表 `safe_replacements_2.json` 来自某个具体项目，含 `心里→新客` 这类**无上下文**规则，会把正常中文改错；且脚本原先只认技能自带的 `day{N}/` 目录。现在用 `--file <md> --dry-run` 先看命中再决定 |
| **不要手写补丁脚本只做 `replace` 不先 dry-run** | v5.16（P0-2）：一律用 `scripts/apply_patch.py --md <md> <patches.json>`（JSON 补丁 `old/new/count`）：先全量 dry-run 打印每条 old 的命中数，任一命中数与 `count` 不符 ⇒ 整批拒绝写盘；通过后自动备份 `.bak.<时间戳>` → LF 写回 → 立刻跑 quick_gate → 红了自动回滚。**补丁脚本必须先 dry-run 看计数，再写盘；不许 `cnt=1` 蒙**（本轮 `私有岗位认证负责承担专业工作。` 实际 2 处、脚本写 1 处，整轮白跑） |
| **不要改完正文只跑 `verify_all` 就交付** | v5.16（P0-1）：任何补丁写盘后立刻跑四连 `scripts/quick_gate.py --md <md> --spec <spec.json> --html <final.html> --raw-md <raw.md>`（G20–G24 / >120 字散文段 / verify_all / spec V8 标签依据 / 可选 check_visual_diversity / v5.18 起 recap_sync 硬门禁）；任一非 0 即整体非 0 |

## 改句三问（v5.16 · P0-3：任何 old→new 必过）

任何正文 `old→new` 写盘前必须先答完三问（`apply_patch.py` / `quick_gate.py --patch` 配合机械兜底）：

1. **recap 引用**：该句是否被 recap 引用？跑 `python scripts/recap_quote_guard.py --terms tmp/lexicon_lock.json`（或看 `*_recap.html` 是否逐字引用了该句）；改了 recap 引用的句子 ⇒ 必须重生成 recap 并复核 R12/R13。
2. **图元依据**：该句是否被 figure spec 的 label / 节点 / 步骤标签引用？V8 会判红（`quick_gate.py --spec` 直接查 spec 标签；`check_visual_diversity.py --source` 查渲染产物）；改原文前先决定「同步改 spec label」还是「保留原句」。
3. **禁词**：新句子是否带进 `讲师 / 学员 / 课堂 / 课程 / 授课…`（NO_ROLE_PERSONA_EXTENDED / NO_COURSE_LEXICON）或 V19 过程话术（`口径 / 正文 / 原文 / 本图…`）？唯一词表 `references/forbidden-lexicon.yaml`；`apply_patch.py` 在 dry-run 阶段就拒绝命中项，`quick_gate.py --patch` 同样预扫。

> 本轮（2026-12-28 AI工作台对照飞书）四起事故逐条对位：①「课堂推演」→ 第 3 问（NO_COURSE_LEXICON）；② L1437「讲师」→ 第 3 问（NO_ROLE_PERSONA_EXTENDED）；③ L1450「学员」→ 第 3 问；④ figure#4 标签「私有岗位认证负责承担专业工作」→ 第 2 问（V8 图元依据）。改句前没问第 1 问（recap 引用）⇒ 沿用旧 recap 是隐患。

## 任务识别与路由

| 输入/请求 | 首先读取 | 条件读取 |
|---|---|---|
| **任何 long-doc 任务启动前** | `references/启动清单.md` | — |
| **音视频端到端流程（mp3/mp4 → HTML）** | `references/av-end-to-end-checklist.md` | 含 13 步 + 时间预算 + 反模式清单（v4.6 蒋太帅任务复盘沉淀，v4.7 补 L1/L3 防线步骤）**+ `references/memory-safety.md`（v4.22：内存硬上限红线，必读）**|
| **音视频（.mp3/.m4a/.wav/.mp4/.mkv/.mov/...）** | `references/phase-0-asr.md` | 视频同时读 `references/image-pipeline.md`（关键帧节）。**v4.4 起主路径调 `claude-real-video`**（`crv` 视频 / `crv-audio` 音频），whisper 降为兜底。**v4.7 起术语纠错走 L1/L2/L3 三层防线**（详见 `references/phase-0-asr-term-injection.md`）**v4.22 起：所有音视频子进程必须走 `scripts/memory_guard.py`，跑之前先过预算检查**|
| `.doc/.docx/XMind` 原始输入 | `references/phase-0-input.md` | 含图片时 `references/image-pipeline.md` |
| 视频关键帧（已有 `frames/` 子目录）| `references/image-pipeline.md`（视频关键帧节）| 配合转录文本时 `references/phase-1-purification.md` |
| 单份长文档净化 | `references/phase-1-purification.md` | Step 2 先读 `references/content-rules.md`（直播/培训转录）再读 `references/purification-prompt.md`；含图片再读 `image-pipeline.md` |
| 多份已净化 Markdown 合并 | `references/phase-2-merge.md` | `references/qa-gates.md`、相关 `references/gotchas.md` |
| **已合并文档结构重排（H3 过多 / 需要两级骨架）** | `references/phase-2.5-restructure.md` | `scripts/restructure_outline.py`、`references/qa-gates.md`（Phase 2.5 节）|| 最终输出 HTML 渲染 | `references/phase-3-render-html.md` | `references/image-pipeline.md`、`scripts/verify_html.py` |
| 多份独立文档逐份处理 | `references/batch-processing.md` | 当前文档对应 Phase reference |
| 验收失败或异常 | `references/qa-gates.md` | 按错误类型读 `references/gotchas.md` |
| 维护 skill 或复盘 | `references/maintenance.md` | 必要时读 `lessons.md` |

## 规约与验证（必读）

> **本 skill 所有规约的单一真相源：`references/规约清单.md`。**

每次 long-doc 任务**结束前必须**：

```bash
python scripts/verify_all.py <output.md>     # 跑完整规约校验
python scripts/regression_test.py            # 历史案例回归
```

任意一条不通过 = 任务未达标。`verify_html 6/6 PASS` ≠ 达标，必须也通过 `verify_all`。

各规约剥离脚本（LLM 驱动，不用纯 regex）：

| 脚本 | 规约 | 输入 → 输出 |
|---|---|---|
| `scripts/strip_lecturer_preamble.py` | NO-LECTURER-PREAMBLE | md → md（LLM 改写铺垫） |
| `scripts/strip_asr_terms.py` | ASR-TERM-FIX / TERMS-OK | md → md（rule-based） |
| `scripts/strip_nested_numbering.py` | NO-NESTED-NUMBERING | md → md（regex） |
| `scripts/renumber_headings.py` | NUMBERING-* | md → md（已有） |
| `scripts/asr_transcribe.py` | ASR-PRESENCE / ASR-LANG（兜底） | 音视频 → md（whisper.cpp 路径，claude-real-video 不可用时降级） |
| `scripts/transcribe_via_crv.py` | ASR-PRESENCE / ASR-LANG（v4.4 主路径） | 音视频 → md（调 `claude-real-video` 的 `crv` / `crv-audio`，输出兼容格式） |
| `scripts/validate_terms.py` | TERMS-OK | md → md（术语校验 + 报告，**L2 防线**）|
| `scripts/extract_top_terms.py` | （v4.7 新增；**L1 防线**） | `references/电商术语表.md` → `asr_top_terms.txt`（Top-K 97 条术语，~400 chars）|
| `scripts/post_pass_terms.py` | （v4.7 新增；**L3 防线**）| cleaned.md → cleaned.md（上下文安全替换，10 条规则：心客→新客/欧→O/达木→达摩/打爆→打散）|
| `scripts/extract_skeleton.py` | （v4.4 新增；hierarchical pipeline） | raw.md → 全文骨架 md（注入 chunk prompt） |
| `scripts/last_section_reprocess.py` | LAST-SECTION-COMPLETE / H3-NAMING-CONSISTENT / LOGIC-CHAIN | cleaned.md → cleaned.md（末段独立 LLM 修复） |
| `scripts/per_section_stats.py` | （诊断工具） | cleaned.md → 章节保留率 + 5 类资产报告 |
| `scripts/asr_context_audit.py` | ASR-SUSPECT-TERM / G20（v5.6 新增，v5.8 证据分级+标题替换；S1 最上游） | md → md（候选挖掘 + LLM 语境判定 + 双证据门槛 ≥2 源自动替换 / 1 源→待确认或必须修 / keep 豁免；已改词条回写项目级 asr_corrections.yaml） |
| `scripts/lexicon_lock.py` | 词法冻结（v5.8 新增；层 1） | raw + AI 笔记 + 术语表 + 内置词表 → `tmp/lexicon_lock.json`（protected_terms / wrong_terms / paraphrase_ok） |
| `scripts/lexical_fidelity_audit.py` | LEXICAL-FIDELITY / G20b / G23（v5.8 新增；交付前必跑） | cleaned.md → `tmp/lexical_report.md` + `tmp/lexical_candidates.json`（novel_lowfreq / not_in_source / pinyin_near_source / llm_introduced；≥2 源自动改，high 未处置必红） |
| `scripts/group_headings.py` | SECTION-PARAGRAPH-LIMIT / G21（v5.6 新增；S2 在 chunk 之前） | md → md（长正文分组小标题 + intro + 重编号 + 逐字守恒） |
| `scripts/check_quality_gates.py` | G20a / G20b / G21 / G22 / G23 / G24（v5.6 新增，v5.8 扩展词法保真，v5.9 扩展单位保真；S4 门禁） | md → 门禁结果 + 报告（已并入 verify_all.py 的 RULES） |
| `scripts/unit_fidelity_audit.py` | UNIT-FIDELITY / G24（v5.9 新增；交付前必跑） | clean.md + raw + AI 笔记 → `tmp/unit_report.md` + `tmp/unit_candidates.json`（万元↔万人、亿元↔亿人 同量级元↔人对冲突 high 必须修；金额语境/裸万补单位降为待确认；G24 只判 high 未处置） |

## 三段式总流程

```
Phase 0 输入准备（按后缀分桶）
  ├── 文本类(.docx/.xmind/.md)  → Step 0.5/0.6 现有路径
  └── 音视频类(.mp3/.mp4/...)   → Step 0.4 claude-real-video（v4.4 主路径）
                                   → Step 0.4.1 L1 ASR 注入（v4.7，opt-in：调 faster-whisper `initial_prompt` 用 `asr_top_terms.txt`）
                                   → Step 0.4.5 L2 电商术语校验（validate_terms.py）
                                   → Step 0.7 视频抽帧（crv 已含，无需再跑）
                ↓
Phase 1 单文档净化（hierarchical pipeline；v4.4 新增 Step 1.5 骨架 + 2.5 per-section + 2.6 末段）
                                   → Step 1.99 L3 post-pass（v4.7 必跑：post_pass_terms.py，cleaned.md + final.html 都跑）
                ↓
Phase 2 多文档合并 → Phase 2.5 结构重排（v4.24）→ [v5.6 S2] group_headings.py 分组小标题
                 → Phase 2.7 LLM 精炼（v5.6 顺序硬约束：先 S1 asr_context_audit → S2 group_headings → refine_stage --mode chunk 全量 → --mode long）
                 → [v5.8 词法保真] lexicon_lock.py 生成词元台账 → lexical_fidelity_audit.py 出 lexical_report.md（后段新增词必须可解释）
                 → [v5.9 单位保真] unit_fidelity_audit.py 出 unit_report.md（数值+单位须与 raw/AI 笔记同量级一致，防 66.8万→66.8万元）
                 → Phase 3 渲染 HTML
                      ├── [v5.11 能力 · v5.15 起必跑] 全文版头部总览图元（开篇信息图）：
                      │     figspec_overview.py <src_md> <tmp>/overview_spec.json --report <tmp>/overview_report.md
                      │     → 合并 longfig spec + overview spec（概览图元附在 figures 末尾）→ <tmp>/longfig_spec_merged.json
                      │     → render_figures.py <src_md> <tmp>/<stem>_fig_raw.md --spec <merged> --replace --number-figures
                      │     → add_fig_index.py <fig_raw> <fig_md> --spec <merged> --title 图表索引
                      │     → markdown_to_html.py <fig_md> output/<stem>_final.html
                      │     （概览不占图号；check_visual_diversity.py 判 V21 概览逐项有据 + V22 暗色层；recap 页不做总览）
                      └── [既有] 长图 spec / 图元渲染 / 图表索引 / HTML 渲染（同上链路，仅多了概览合并步）
                                                    ↓
                                         scripts/verify_all.py（全量 RULES，含 G20a/G20b/G21/G22/G23/G24 质量门禁）
                                                    ↓
                                         scripts/regression_test.py（强制）
                                                    ↓ 全部通过
                                                    产物回写源目录
```

每个阶段入口都在对应的 reference；阶段之间不要跳过 `qa-gates.md`。

## 核心不变量

- **信息量守恒**：净化可重写语句，但禁止减少独立信息单元；
- **禁止编造**：不添加原文没有的章节、案例、数据；
- **产物回写源目录**：`.final.html` 与 `img/` 子目录放在源文件所在目录，不写入 skill 安装目录；
- **不输出 .docx**：最终交付物为可独立打开的 HTML；
- **净化统计仅在会话总结**：4 类噪声清理估算、保留率、保留率说明等**不写入 HTML**；
- **图片若存在则处理**：抽取 → OCR → 冲突时以 OCR 为准 → 必要时生成新配图；视频关键帧按 `image-pipeline.md` 视频节再生；
- **讲者铺垫 = 0**：所有"讲师认为/说/指出/..."直接改写为观点陈述，不得保留主语（LLM 驱动，详见 `scripts/strip_lecturer_preamble.py`）。
- **讲师自我介绍/资历 = 0（v4.9 新增）**：H2/H3/H4 标题禁止出现 `讲师资历 / 讲师简介 / 讲师介绍 / 自我介绍 / 讲师背景` 等黑名单模式；讲师开场/收场的个人介绍段必须删除整段，不得保留（verify 强制 `H3-LECTURER-BIO`）。
- **LLM 精炼 = 表达质量靠模型、守恒靠脚本（v4.26 新增）**：口语化 / 罗嗦 / 长段落必须交给大模型改写（`scripts/refine_stage.py`）；脚本只负责「不能丢什么」（数值 / 术语 / H4 / 表格 / 禁用词 / 长度，六重校验），任一不过 → 重试一次 → 仍不过**回退原文**。长段落口径：散文段单独数、列表按项、表格行不计入。
- **机器守恒 ≠ 人读得通（v4.27 新增）**：六重守恒只保证「东西没丢」，**不保证「句子读起来更好」**。压缩过度会产生「守恒但读着别扭」的句子（指代悬空 / 成分残缺 / 并列项残缺 / 因果链断裂 / 半句）——机器**判不了**，必须**人工通读**一遍（口径见 `references/refine-stage.md` §8）。通读报告要分「真缺陷」与「可选润色」两层。
- **长段落统计必须三分口径（v4.27 新增）**：散文段 / 列表项 / 表格行**分别**计数，报告把三个数字分开列。混算会把一个 6 条的列表组当成 400 字的「长段落」，产出假阳性清单。用 `scripts/check_long_paragraphs.py`。
- **目录锚点静态检查 ≠ 交互验收（v4.27 新增）**：静态断链只证明「id 存在」，证明不了「点得动、跳得准」。交付带目录的 HTML 时必须跑 `scripts/edge_interactive_check.mjs`（Edge + CDP 真实点击）。
- **长文体例 = 零课堂框架词（v4.25 新增）**：成品不得出现 `课程 / 讲师 / 讲课 / 课堂 / 授课 / 同学们 / 学员 / 分享者` 等课堂框架词，**标题同样适用**（`课程缘起` / `数据监控答疑` 一律改陈述式短语）；改写只动表述层，数值 / 术语 / 案例 100% 守恒（verify 强制 `NO-COURSE-LEXICON`）。
- **ASR 误听 = 语境级纠正，不臆造（v5.6 新增，v5.8 证据分级）**：候选挖掘 + LLM 语境判定 + 证据门槛（`confidence=high` 且 ≥2 源硬证据 + 数值 token 守恒）才自动替换（**正文+标题行**，代码块除外）；high 仅 1 源 → 「待确认」、0 源 → 「待确认」、被数值守恒/词边界/代码块拦下 → 「必须修」；低/中置信 → 「待回听」；均可写进 `tmp/asr_todo_listen.md` 并全部进 G20b。项目确认保留写 `keep: true` + `reason` 豁免。工具 `scripts/asr_context_audit.py`（S1，最上游）。
- **长正文必须分组小标题（v5.6 新增）**：叶子节连续散文段 > 6 段或正文 > 900 字 ⇒ `scripts/group_headings.py` 拆 2–4 组、8–18 字观点型标题、补 intro、重编号；必须在 `refine_stage --mode chunk` 之前做（chunk 保护 H4 且禁止新增标题）。
- **质量门禁 G20a/G20b/G21/G22/G23（v5.6 新增，v5.8 词法保真扩展）**：`scripts/check_quality_gates.py` + `verify_all.py`（`G20_ASR_SUSPECT` 疑似误听零命中 / `G20B_PENDING_TERMS` 未裁决词零命中 / `G21_SECTION_PARAGRAPHS` 叶子节散文段 ≤ 8 且 ≤ 1,200 字 / `G22_ORAL_RESIDUE` 口语残留与行首时间戳零命中 / `G23_LEXICAL_HIGH_CONF` lexical_report 高置信未处置候选 = 0）。
- **词法冻结 + 自造词审计（v5.8 新增）**：净化/重组/改写阶段不得引入原文未出现的品类、品牌、名词，只用原文词 / `lexicon_lock.json` 锁表词 / 通用词；交付前必跑 `scripts/lexicon_lock.py` + `scripts/lexical_fidelity_audit.py`，`tmp/lexical_report.md` 中「必须修 / 待确认」词进 G20b、high 未处置进 G23；确认修正回流 `references/asr_corrections.yaml` 与项目 `tmp/asr_corrections.yaml`；`recap_quote_guard.py` 额外吃 `lexicon_lock.json` 的 `wrong_terms`。
     - **单位保真审计 + G24（v5.9 新增）**：ASR 常把「66.8 万人」写丢单位成「66.8 万」，后段 LLM 易擅自补成「66.8 万元」；新增 `scripts/unit_fidelity_audit.py` 抽取成品所有「数值 + 单位（万元/万人/亿元/亿人）」，对照 raw 转写 + AI 笔记：源为对侧同量级单位（如源 66.8 万人 → 成品 66.8 万元）且成品非金额语境 ⇒ `high/unit_conflict`「必须修」，写进 `tmp/unit_report.md` 后由 G24（`G24_UNIT_FIDELITY`，`check_quality_gates.py` + `verify_all.py`）判红；金额语境（支出/利润/金额等）降为 `unit_context_money` 待确认，源仅裸「X 万/亿」成品擅自补单位 ⇒ `unit_unattested` 待确认；`--keep 66.8万元` 可豁免。`refine-stage.md` 同步「单位冻结」约束：不得把裸「X 万」擅自补成万元/万人。交付前必跑顺序：`lexicon_lock.py` → `lexical_fidelity_audit.py` → `unit_fidelity_audit.py` → 门禁。

## 必做清单（v4.9.1 合并后强制 4 步）

合并完成 → 渲染 HTML 前，**必做这 4 步**（缺一步视为任务未达标）：

1. **讲师铺垫清理**：跑 `scripts/strip_lecturer_preamble.py` 改写铺垫句式；检查 H2/H3/H4 标题是否含讲师自我介绍/资历类黑名单词（`讲师资历 / 讲师简介 / 自我介绍` 等），命中则**删除整段**
2. **冗余次级标题合并**：检查 H3/H4 下是否只挂 1 个次级标题且自身无引言段；命中则**合并**（删 H3 升级其唯一 H4 为 H3，或删加粗子标题并入 H4）
3. **总结与行动建议章节**：在 cleaned.md 末尾新增 `## N 总结与行动建议` H2（N = 当前 H2 计数 + 1），必须含 3 段：
   - **N.1 全文要点回顾**：用 bullet list 总结前 N-1 个 H2 章节的核心要点（每章 1 个 bullet）
   - **N.2 可执行行动清单**：表格形式（`阶段 / 关键动作 / 量化指标` 3 列），按时间顺序拆解
   - **N.3 决策流程图**：用 `因为 ... 所以 ...` 逻辑链列出决策要素，含 `1./2./3.` 编号
   - **合成必须走护栏**（v5.3）：用 `python scripts/summary_guard.py --compose <base.md> <chapter.md> <out.md>` 合并（仅当总结章是文末最后一个 H2 才替换旧章 + 替换后字数守恒，拒绝无条件 `re.sub` 截断）
4. **培训广告章节删除（v4.9.1 新增）**：检查 H2 标题/正文是否含培训广告类关键词（陪跑 / 服务体系 / 年费 / 高客单服务 / 1v1 辅导课程 / 一对一辅导课程 / 线下诊断服务 / 工程师协助搭建 / 课程原价 / 扫码加入 等），命中则**整章删除**（对应 `TRAINING-AD-CHAPTER` 规约自动检测，详见 `references/规约清单.md`）
5. **verify 全套校验**：跑 `python scripts/verify_all.py <cleaned.md> --raw-md <transcript.md> --html <final.html>` 确认所有规约（含 v4.9 `H3-LECTURER-BIO` + `NO-SINGLE-SUBHEADING` + v4.9.1 `TRAINING-AD-CHAPTER` 等 30 条）PASS
6. **全文版头部总览图元（v5.11 能力 / v5.15 起必跑）**：全文版笔记（非 recap）渲染 HTML 前，必须跑 `python scripts/figspec_overview.py <src_md> <tmp>/overview_spec.json --report <tmp>/overview_report.md`（LLM 步骤，走项目 `_llm_step.py` 注入凭据），然后把 overview spec 的 `figures[0]` **附在**长图 spec 的 `figures` **末尾**合成一份 merged spec，再依次跑 `render_figures.py --spec <merged> --replace --number-figures` → `add_fig_index.py --spec <merged> --title 图表索引` → `markdown_to_html.py`。概览走 `placement:"head"` 自动插入 H1 后、首个 `##` 前，**不占图号**（正文图号与交叉引用零位移）；门禁 `check_visual_diversity.py` 的 **V21** 判「每条 basis 逐字命中原文 + 数字不漂移 + 概览唯一且在首个 `##` 前」，**V22** 判暗色层。overview spec **落 `tmp/`，不进 `output/`**；`output/` 根只放 `_cleaned.md` / `_final.html` / `img/`。

## 项目级 wrapper 推荐（v4.9.1 新增）

**背景**：`scripts/purify_v4_4_hierarchical.py` 即使 prompt 写"每 chunk 1 H2"，LLM 仍倾向产出多 H2；强行降级会破坏 LLM 反映的"自然子主题"结构。**蒋太帅之外的项目**应使用项目级 wrapper。

**已沉淀的 wrapper**（放 `references/project_wrappers/`）：
- **`_purify_strict.py`**：项目级 strict purify，prompt 硬约束（必须用骨架 H2 名、每 H3 ≥ 2 段正文、H3 编号与 H2 一致、禁止 `## 第N章...` 风格、禁止加粗子标题替代 H3/H4）。阿不项目实测：7 块重跑产出 0 空 H3 + 0 编号错位。
- **`_merge_parts_v2.py`**：项目级 merge v2，**不做 H2→H3 降级**（信任 LLM 结构），只做 H1 加总 + "第N章"前缀 + 检测空 H3 合并。

**何时使用**：
- 默认：新会话启动 long-doc 任务，**直接用项目级 wrapper**，不用 skill 原版 `purify_v4_4_hierarchical.py` + 已废弃的 `_merge_parts_to_skeleton.py`
- 例外：蒋太帅项目仍可用原版（因为骨架短 + 7 章恰好对齐）

**调用示例**：
```bash
PYTHONIOENCODING=utf-8 python references/project_wrappers/_purify_strict.py \
    # 自动读 AV_DIR/tmp/<stem>_skeleton.md + AV_DIR/tmp/parts/part*.md,输出 part*_strict.md
PYTHONIOENCODING=utf-8 python references/project_wrappers/_merge_parts_v2.py \
    # 自动合并 part*_strict.md → <stem>_cleaned.md
```

**详见 `references/gotchas.md` "信任 LLM 结构,不要强行 H2→H3 降级" 段**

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
- 跨平台含中文路径，shell 调用 Python 推荐先 `cd` 源目录再执行；
- **讲者铺垫不能用纯 regex**：变体太多，LLM 语义处理才稳定（见 `scripts/strip_lecturer_preamble.py`）；
- **术语纠错不能用单一防线**：L1（ASR prompt）+ L2（validate_terms）+ L3（post_pass_terms）缺一不可，老草任务复盘证实 LLM 净化会放大而非纠正错词；
- **新术语加进术语表时**：必须同步更新 `scripts/post_pass_terms.py` 的 `SAFE_REPLACEMENTS` 表（一条新术语 = 一条新替换规则），否则下次任务该错词仍会漏网；
- **不要跳过 `_post_terms_fix` 直接 `_purify_smooth`**（v4.16 新增）：LLM 是错词放大器（v4.7 老草任务实证），必须先规则替换 ASR 错词（石木床→实木床、权占→全站等），再让 LLM 通顺化
- **不要让 `_purify_smooth` 单块 > 8K chars**（v4.16 新增）：LLM 任务过重会"自由发挥"编造通用模板（如"价格带布局的重要性"、"总结与展望"），实测智篆 2026-09-17 项目首版 v7 跑了 26 块，每块编造了不存在的章节；必须按 H2 切分 + 长 H2 按 H3 再切
- **不要用 `SMOOTH_PROMPT` 处理跨章节合并**（v4.16 新增）：每 H2 章节必须独立调 LLM，否则 LLM 会编造跨章节内容
- **项目级 ASR 错词规则按"长词在前、短词在后"顺序**（v4.16 新增）：避免短词误匹配（如"权占"必须在"权值"前替换）。详见 `scripts/_post_terms_fix.py`（skill 标准 + 数据驱动 YAML 配置）
- **PURIFY_PROMPT 不删时间戳是历史 bug**（v4.16 文档化）：原 prompt "保留时间戳行格式"是 v4.5 之前的设计 bug，LLM 输出仍可能保留 `[XXXXXs → XXXXXs]` 前缀；`_purify_smooth` 强制删除，但要在 verify 后做最终检查（`grep -c "^\["` 应为 0）
- **不要用 `_purify_smooth` 单步解决所有问题**（v4.16 新增）：通顺化只能改写原文，不会修复 LLM 删减过度的章节。如果 verify NO-INFO-LOSS FAIL（CJK 保留率 < 35%），需手动 enrich 第 1 章和末段补 5 类资产

更细的失败模式见 `references/gotchas.md`。

## 工作目录与产物布局（v4.25 改版）

三个目录变量，**先定后跑**。Step 0.5 必问，详见 `references/av-end-to-end-checklist.md` § Step 0.5。

| 变量 | 取值 | 谁决定 |
|---|---|---|
| `AV_DIR` | 第一个音视频所在目录 | 客观事实,自动取(**不是** CWD,**不是** skill 安装目录) |
| `OUT` | 交付目录 | **Step 0.5 三选一**:① `AV_DIR` 本身 ② `AV_DIR/<第一个音视频名>`(默认) ③ `AV_DIR/output` |
| `TMP` | `AV_DIR/tmp` | 固定,**无选项** |

### 目录形状

```
AV_DIR/
├── 01.第一天上午.mp3                 ← 用户原始素材（不动）
├── tmp/                            ← 全部中间文件与脚本（固定）
│   ├── <stem>_transcript_raw.md
│   ├── <stem>_transcript.md
│   ├── <stem>_terms_report.json
│   ├── <stem>_skeleton.md
│   ├── parts/
│   ├── crv-out-*/
│   ├── asr_corrections.yaml        ← 项目级错词表
│   └── *.py                        ← 一次性脚本 / 补丁 / 审计报告
└── <OUT>/                          ← 交付目录（三选一）
    ├── <stem>_cleaned.md           ← ⭐ 净化主产物
    ├── <stem>_final.html           ← ⭐ 最终交付
    └── img/                        ← 配图（Phase 1.8 跑过才有）
```

### 两条硬约束

1. **交付目录只放交付物**:`<stem>_cleaned.md` / `<stem>_final.html` / `img/`。任何 `.json` / `.py` / `_raw` / `_transcript` / `_skeleton` / `crv-out-*` / `parts/` 出现在 `OUT` 根目录即违规。
2. **中间文件与脚本一律进 `TMP`**：包括临时 markdown、审计报告、分组计划 JSON、补丁脚本、ASR 产物、关键帧目录。

### 旧文档里的路径怎么读

v4.24 及更早的示例把 `output/` 写死。v4.25 起按下表读：

| 旧写法 | 新读法 |
|---|---|
| `output/<stem>_cleaned.md`、`output/<stem>_final.html` | `<OUT>/<stem>_cleaned.md`、`<OUT>/<stem>_final.html` |
| `output/test-crv2/...`(中间产物) | `<TMP>/...` |
| `output/crv-out-*`、`output/parts/` | `<TMP>/crv-out-*`、`<TMP>/parts/` |

用户选 ③ 时 `<OUT>` 物理上就叫 `output/`，旧写法恰好仍然成立 —— 三种选择只是目录名不同，流程完全一致。

**verify_all.py 调用**:

```bash
python <SKILL>/scripts/verify_all.py <OUT>/<stem>_cleaned.md \
  --raw-md <TMP>/<stem>_transcript.md \
  --html <OUT>/<stem>_final.html
```

**regression_test.py**：蒋太帅 case 默认 path 指向源目录根的 `<stem>_numbered.md`(兼容旧 `test_cases.json`)；按 v4.25 收纳时把 numbered.md 放到它期望的位置即可，不改脚本。

完成时必须向用户报告三个绝对路径(`AV_DIR` / `OUT` / `TMP`)、`TMP` 里关键中间件清单、`<OUT>/img/` 中已生成的图片清单,并附上 `verify_all.py`、`verify_html.py`、`regression_test.py` 的输出。
