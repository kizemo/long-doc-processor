# 降错优化方案：没有外部校对标稿时，如何让 long-doc-processor 少出错

- 日期：2026-12-29
- 触发：对照飞书课堂记录《2026-12-28_老梁：AI工作台搭建与应用》修正 ASR 转录笔记一役
- 基线：long-doc-processor v5.8（SKILL.md 1,199 行 / 86,418 字）
- 性质：方案提案，本轮未改任何 skill 代码
- 关联材料：`G:\study\2026-12_智篆\docs\纠错清单-2026-12-29-AI工作台对照飞书课堂记录.md`、同目录 `handoff-2026-12-29-AI工作台飞书对照纠错完成.md`

## 0. 结论先行

本轮暴露的错误恰好落成两层，处置原则完全不同：

1. **输入层**（ASR 误字 25 项、缺漏 15 处）—— 只有拿到外部对照文档才能「发现」。没有对照时，只能靠**替代证据**把高风险点从 4 万字里筛出来，交人裁决，而不是指望自动修对。
2. **修复层**（打补丁时自己引入的 4 类次生错误：超 G21 预算、超 120 字段、讲师/学员、课堂、V8 标签无依据、旧词残留）—— **完全可以机械拦住**，本轮之所以发生纯属流程顺序错了（先改、后测、再改）。

所以降错 = 两件事：**能机械判定的全前移到写盘前**；**只能靠人的压到最后 5% 的裁决位**。

## 1. 本轮错误全景与根因

### 1.1 输入层（发现依赖外部对照）

| 证据 | 事实 | 根因 | 现有机制为何没抓住 |
|---|---|---|---|
| 飞书全文 6,616 字 | 25 项 ASR 误字：私有岗位认证、女佣护马甲、猫发酵详情页、内容程度、商家岗位、多推广岗位、AS 负责人/AFT/ASDE、AI 赋力人员、烟阻、女装辅主图、单数报告、口袋子、流程 SQL、Path、GPT-6.3、GBT 6.3/6.2/多宝 DPC、198.168.xxxx、370 亿元、查漏页、容光分析方法、小M（财务 2 处） | 同音/近音、专有名词无热词、数字与英文混读 | `asr_context_audit.py` 只认「≥2 源一致」才动；本轮 25 项几乎全部只出现 1 次（单源），永远不会被自动命中，也不输出候选 |
| 飞书全文 | 15 处框架/要点缺漏（讲师口头补充未进转录） | ASR 丢句、断流 | 任何「保真类」审计只查多出来的，不查少掉的；缺漏天然不可从本文内证 |
| 飞书 OCR 本身有错字（干问办公 / Workfiow） | 对照源不可全信 | —— | 需「语义归一名单」而非照抄，属人工判断 |

### 1.2 修复层（自我引入，可机械拦）

| 事故 | 报错原文（本轮） | 根因 | 哪个门禁抓住的 |
|---|---|---|---|
| 补丁脚本整轮拒绝写盘 | `私有岗位认证负责承担专业工作。` 实际 2 处，脚本 `cnt=1` 断言失败 | 修之前没 dry-run 看命中数 | 脚本自身的原子断言（对了，但白跑一轮） |
| G21 第 18 章叶子节超限 | `H2 '18. 工具验证与工作台开发路径': 散文段 10>8、正文 1238>1200 字` | 插入段落前没算叶子节配额 | `check_quality_gates.py` G21（`G21_MAX_PROSE_PARAS=8` / `G21_MAX_SECTION_CHARS=1200`） |
| 3 段超 120 字 | L420 135 字、L497 123 字、L922 156 字 | 补丁插入的长句未拆 | `check_long_paragraphs.py`（阈值 120，只判散文段） |
| 讲师/学员 2 处 | `line 1437: '讲师' in …`、`line 1450: '学员' in …` | 照飞书原文抄入角色词 | `verify_all.py` NO_ROLE_PERSONA_EXTENDED |
| 「课堂」1 处 | `L808 含 '课堂': … 下面五个场景是课堂推演：` | 同上 | `verify_all.py` NO_COURSE_LEXICON |
| 图元标签无依据 | V8：标签「私有岗位认证负责承担专业工作」在原文无依据 | 改了正文没同步改 figure spec 的 label | `check_visual_diversity.py` `_check_content_claims`（`in origin_norm`） |
| 旧词残留 | 第 4 章 1 处「私有岗位认证」、§4.1.1 标题「岗位认证」 | 只改了列表里的句子，没扫全章 | 靠人工复核 + 二次补丁（漏抓） |
| recap 未随正文重生成 | 沿用上一轮 recap，经复核仍 PASS | 正文改了，摘要是旧的 | 无门禁：md mtime > recap mtime 不拦 |

### 1.3 工具层（选型踩坑）

- `lark-cli` 未配置 → exit 3。
- 内置浏览器 `query kind=text` 只返回视口文本；全量 innerText 被虚拟化丢块。
- 成功路径：内置浏览器 `page.evaluate` 滚屏累积 `[data-block-id]` innerText → 复制会话快照（只读目录）到项目 `tmp` 解析。
- 教训：外部对照抓取要有「失败即降级」的固定手册，不该现场试三遍。

## 2. 没有外部对照时，什么能替代「真值」

| 替代证据 | 原理 | 能抓什么 | 代价 |
|---|---|---|---|
| **冗余（多源投票）** | 同一事实在文内多处出现，互相印证 | 同一个词两三处的拼写分歧 | 只覆盖重复项 |
| **结构自洽** | 格式/单位/版本号/枚举数/缩写展开必须互相对得上 | IP 非法、版本号与族不符、量级异常、说 5 个只列 4 个 | 需维护规则与白名单 |
| **稀缺性（hapax）** | 只出现 1 次 + 低频 + 造词特征 = 高风险 | 绝大多数 ASR 误听 | 误报高，只能列候选 |
| **跨章一致性** | 同一实体换个说法（A 出现 0 次、近义写法 ≥2 次）就是漂移 | 改名改一半、旧词残留 | 需词表（lexicon_lock 已有） |
| **语言先验（LLM 判）** | 让模型只给「候选 + 置信度 + 证据」，不直接改 | 判断某串像不像 ASR 乱码 | 会放大错误（Gotchas 已有教训）；必须人签核 |

一句话答案：**没有真值，就用「冗余 + 自洽 + 稀缺 + 一致 + 先验」五种弱证据做覆盖，再靠「可回滚 + 原子补丁」保证错改不落到交付。** 真正能自动修的比例不高，方案的价值在于把人工复核量从「4 万字全文」压缩到「top-N 候选表」。

## 3. 方案总览

| 编号 | 名称 | 类型 | 优先级 | 改哪里 |
|---|---|---|---|---|
| P0-1 | 四连快速门禁 `scripts/quick_gate.py` | 新脚本 | P0 | scripts/ |
| P0-2 | 补丁原子化 + dry-run（模板/脚本） | 新脚本 + SKILL.md | P0 | scripts/、SKILL.md Gotchas |
| P0-3 | 改句影响面三问（recap / spec / 禁词） | 文档动作 | P0 | SKILL.md、references/qa-gates.md |
| P0-4 | 禁词单一数据源 `references/forbidden-lexicon.yaml` | 重构 | P0 | references/、verify_all.py、quick_gate |
| P0-5 | H3 满额时的落位配额指南 | 文档 | P0 | references/qa-gates.md |
| P1-1 | 稀缺词审计 `scripts/hapax_audit.py` | 新脚本 | P1 | scripts/ |
| P1-2 | `asr_context_audit.py --candidates` 单源候选模式 | 增强 | P1 | scripts/asr_context_audit.py |
| P1-3 | 同义词漂移 `scripts/synonym_drift_check.py` | 新脚本 | P1 | scripts/ |
| P1-4 | 格式自洽 `scripts/format_sanity_check.py` | 新脚本 | P1 | scripts/ |
| P1-5 | 驱动接线补齐（4 个脚本引用 0 次） | 修驱动/文档 | P1 | 驱动 + SKILL.md |
| P1-6 | 外部核出的错词回填 ASR 词库 | 流程 | P1 | references/asr_corrections.yaml |
| P2-1 | recap 同步门禁（mtime 比较） | 门禁 | P2 | 驱动 step 20 / check_recap.py |
| P2-2 | `apply_patch_and_gate.py` 一步流水线 | 新脚本 | P2 | scripts/ |
| P2-3 | 外部对照抓取手册 | 文档 | P2 | references/external-ref-capture.md |

## 4. P0 明细（本轮就可落地）

### P0-1 四连快速门禁 `scripts/quick_gate.py`

把本轮手工跑的四条命令合成一条，任何补丁写盘后立刻跑：

```
python scripts/quick_gate.py --md <file> --spec <spec.json> --html <file.html> --raw-md <raw.md>
```

内部依次调用并汇总 exit code（任一非 0 即整体非 0）：

1. `check_quality_gates.py <md>`（G20/G20B/G21/G22/G23/G24 源）
2. `check_long_paragraphs.py --src <md>`（>120 字散文段）
3. `verify_all.py <md> --raw-md <raw.md> [--html <html>]`（NO_ROLE_PERSONA_EXTENDED / NO_COURSE_LEXICON / V19 等）
4. 若给 `--spec`：`check_visual_diversity.py`（V8 标签依据 / 多样性）
5. 若 md 有改动且 recap 存在：mtime 比较提示（见 P2-1）

验收：以本轮修复前的 refined2 首版为夹具，应一次性报出 G21 第 18 章、3 段超 120 字、讲师/学员 2 处、课堂 1 处、V8 figure#4 五类红；终版应 0 红。

### P0-2 补丁原子化 + 强制 dry-run

把本轮 `feishu_patch.py` / `feishu_fix2.py` 里临时写的 `rp(old,new,cnt)` 固化成模板（或脚本 `scripts/apply_patch.py`），规则：

- 补丁以 JSON 描述：`[{"old": "...", "new": "...", "count": 1}, ...]`
- **先全量 dry-run**：打印每条 old 的命中数；任一命中数与 `count` 不符 ⇒ 整批退出，不写盘（本轮那条 `私有岗位认证负责承担专业工作。` 计数 2 就属于这一类）。
- 写盘前自动备份 `.bak.<时间戳>`；写回强制 `newline="\n"`。
- 写回后立刻跑 P0-1；红了给出回滚命令或直接回滚。
- SKILL.md Gotchas 追加：「补丁脚本必须先 dry-run 看计数，再写盘；不许 `cnt=1` 蒙」。

验收：夹具「old 实际 2 次，脚本写 count=1」应拒绝写盘且磁盘零变化；夹具「count=2」应正常写回并过四连。

### P0-3 改句影响面三问

写进 SKILL.md 的硬规则——任何 `old→new` 都要过三问：

1. **recap 引用**：该句是否被 recap 引用？（`recap_quote_guard.py --terms lexicon_lock.json`；改了就得重生成 recap）
2. **图元依据**：该句是否被 figure spec 的 label 引用？（V8 会判红；改原文前先想清楚是改 spec label 还是保留原句）
3. **禁词**：新句子是否带进 `讲师/学员/课堂/…`（NO_ROLE_PERSONA_EXTENDED / NO_COURSE_LEXICON / V19）？

验收：本轮四起事故（课堂推演、讲师、学员、figure#4 标签）逐条能在这三问里被点名。

### P0-4 禁词单一数据源

- 新建 `references/forbidden-lexicon.yaml`：`role_persona`（讲师/学员…）、`course_lexicon`（课堂…）、`v19`（口径/正文/原文…）三组，**唯一数据源**。
- `verify_all.py` 从它读表（保持现行为不变）；`quick_gate.py` 在写盘前先扫一遍新句子。
- 验收：本轮 4 处命中（L808 课堂、L1437 讲师、L1450 学员、§11.1.3 课堂推演）全部由同一份表报出。

### P0-5 H3 满额落位配额指南

`references/qa-gates.md` 增补一节「H3 预算已满（20）时新内容怎么落」：

- 不许新增 H3；只能挂到既有 `####` 叶子节，或无 H3 的 H2 下新增 `####`；
- 落笔前先算叶子节配额：散文段 ≤ 8、正文 ≤ 1,200 字（G21 当前常量见 `check_quality_gates.py`）；
- 给「已经超了怎么压」的样例：本轮第 18 章 10→8、1238→≤1200 的压缩手法（合并短段、列表替代散述、删重复句）。

验收：把这轮的第 18 章数据作为正反样例写进指南。

## 5. P1 明细（无外部对照时的自动降错）

### P1-1 `scripts/hapax_audit.py` 稀缺词审计

- 抓「全文仅出现 1 次 + ≥2 字中文串 + 不在术语表/内置词表」。
- 排序打分（可解释）：拼音与文中高频词近邻（复用 `asr_context_audit.pinyin_match`）、含罕见字、邻接数字/单位、位于英文缩写旁。
- 输出 `hapax_candidates.md`（top 50），**只列不改**。
- 依据：本轮 25 项错词大多数是单次出现——现有 `asr_context_audit` 的 ≥2 源门槛天然漏掉。

### P1-2 `asr_context_audit.py --candidates` 单源候选模式

- 不碰现有「≥2 源一致才自动替换」的保守逻辑；
- 新增只读输出：单源 suspected 表（词、所在行、近邻候选、置信度、是否被 lexicon 覆盖），供人工一次性过目。
- 目的：把本轮「25 项全靠外部核对才发现」变成「至少 80% 先浮上来」。

### P1-3 `scripts/synonym_drift_check.py` 同义词漂移

- 读 `lexicon_lock.json` 的 `protected_terms` / `paraphrase_ok`：受保护词出现 0 次、其被允许的改写 ≥2 次 ⇒ 报警。
- 纯内部一致性，零外部依赖；能抓「改名改一半」「旧词残留」。
- 验收：本轮 §4.1.1 标题「岗位认证」→「岗位 Agent」、第 4 章残留「私有岗位认证」，应在此报出。

### P1-4 `scripts/format_sanity_check.py` 格式自洽

规则型检查（可离线、可单测）：

- IPv4 四段合法性（本轮 `198.168.xxxx` → 应为内网段 192.168.x）；
- 版本号与已知模型族对照表（白名单）冲突/混写（`GPT-6.3`、`GBT 6.3` / `GBT 6.2`、`多宝 DPC`）；
- 量级异常（`370 亿元` 类数字 + 单位，超合理区间报候选）；
- 英文缩写首现无中文展开（`AS`/`AFT`/`ASDE`，「AS 负责人」混排）；
- 数字声明与枚举数不符（「五个场景」但列 4 条）。

### P1-5 驱动接线补齐

- `_driver_ai.py` 实测引用：`asr_context_audit` 1 次、`lexical_fidelity_audit` 2 次、`unit_fidelity_audit` 2 次、`post_pass_terms` 2 次；**`asr_quality_check` / `glossary_expand` / `extract_terms` / `build_per_lecture_asr_corrections` 均 0 次引用**。
- 决定：要么接进 step 02 前置，要么在 SKILL.md 明确标注「可选步骤 + 何时必须用」；二选一都要在文档里留痕。

### P1-6 外部核出的错词回填词库

- 本轮 25 项错词全部回填 `references/asr_corrections.yaml`（按领域分组）；
- 流程加一条：凡对照外部文档核出错词，收口时同步回填词库，下一份同类音频直接命中。

## 6. P2 明细（流程工程化）

- **P2-1 recap 同步门禁**：驱动 step 20 里，正文 md 的 mtime 晚于 recap 的 mtime ⇒ 直接 RED（或强制重生成），不靠人记。本轮 recap 沿用上一轮是靠人工复核 PASS，是隐患。
- **P2-2 `apply_patch_and_gate.py`**：把 P0-2 的「备份 → dry-run → 断言 → 写 → 四连 → 回滚」封成一条命令，未来修稿零手写补丁脚本。
- **P2-3 `references/external-ref-capture.md`**：把飞书抓取的三路失败与成功路径写成固定手册（lark-cli 未配置 / 浏览器 query 只回视口 / innerText 虚拟化丢块 → 内置浏览器滚屏累积 `data-block-id` → 会话快照复制到项目 tmp 解析）。

## 7. 验收与回归

- 固定金样本：本轮 `AI工作台_refined2` 首版（应红）与终版（应绿）、`final.html`、`AI_longfig_spec*.json`、`recap.html`。
- 每个新增/改动脚本必须在金样本上给出「判红 → 判绿」证据；pytest 用例进 `tests/`。
- 不改 G20–G24 阈值，不改现有硬禁词语义，只做「增补 + 前移」。

## 8. 不做 / 边界

- 不引入外部 API 做离线校对（方案全部本地可跑）。
- hapax 审计、同义漂移、格式自检都**只报不改**（避免 LLM 放大错误这一既有 Gotchas 重演）。
- 不重抓飞书文本，不整体重写正文；纠错尺度沿用本轮「只改可核实项 + 明显 ASR 乱码」。

## 9. 已验证 / 推断

- **已验证**：25 项误字与 15 处缺漏（见纠错清单）；门禁报错原文（G21 10>8 / 1238>1200、长段 135/123/156、NO_ROLE_PERSONA 1437/1450、NO_COURSE_LEXICON L808、V8 figure#4、补丁计数 2 拒绝）；`scripts/` 现有清单与行数；`_driver_ai.py` 引用计数；SKILL.md 段位（Gotchas 660–694、v5.3/v5.4 1169–1190、v5.8 1192–1199）。
- **推断（未量化）**：hapax 与真实 ASR 错词的相关度（仅基于本轮 25 项观察）；格式自检在其它文档上的误报率（未测）；P1 各项对「非 AI 工作台」领域文档的收益（待第二轮样本验证）。

## 10. P3 明细（2026-12-30 收尾遗留，v5.20）

P0–P2 收口后遗留的三处工具链小问题（不影响降错主链路，属「修误报 / 防回归」）：

| 编号 | 内容 | 改哪里 | 状态 |
|---|---|---|---|
| P3-1 | `validate_skill.py --compare` 只比技能载荷（`SKILL.md`/`README.md`/`task.md` + `references/` + `scripts/` + `tests/`），换行 CRLF/LF 归一；修掉历史假 FAIL（原全量 `rglob` 把 `docs/` `history/` `handoff-*` 等仓库级文件也当部署文件比对） | `scripts/validate_skill.py` | 已完成 |
| P3-2 | `validate_skill.py` 第 7 项编译检查把 SyntaxWarning 判失败（非法转义序列；Python 3.14 起直接 SyntaxError） | `scripts/validate_skill.py` | 已完成 |
| P3-3 | `scripts/extract_terms.py:41` 非法转义 `\(` → docstring 改 raw string（`r"""`） | `scripts/extract_terms.py` | 已完成 |

验收（详见 `docs/handoff-2026-12-30-p3-leftover.md`）：
- `validate_skill.py .` → OK；`validate_skill.py . --compare <5 部署点>` → OK（历史 FAIL 清零）
- `tests/test_validate_skill.py` 5 passed（原 2 + 新增 3：载荷过滤+CRLF、缺失/差异报错、SyntaxWarning 判失败）
- 全量回归 rc=0（1219 passed + 新增 3 = 1222 passed）
- 未触碰 G20–G24 阈值、禁词语义与 P0–P2 既有脚本行为
