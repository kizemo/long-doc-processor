# Handoff 2026-12-12（续）· 技能恢复 + v4.26/v4.27 回灌落地

> 承接 handoff-2026-12-12.md（只读核查）。本轮**已改文件 + 已提交 3 次**，末尾因上下文硬闸门（ctx-budget-guard 160K）中断，
> **剩 3 件事没做完**，见 §5，按顺序执行即可（约 3–5 次工具调用）。

---

## 1. 用户诉求与结论

用户诉求：「Minimax code 之前做优化时把用户资料目录从 E 盘转到 D 盘，导致技能全部丢失，请帮我恢复，尤其恢复本技能在 Minimax 中的部署」。

**核查结论：技能没有丢。**
- `D:\Users\Duanyi\.claude\skills`（79 项）与 `E:\Users\Duanyi\.claude\skills`（79 项）**逐项一致**（`diff` 无输出）。
- mcode 原生技能目录 `D:\Users\Duanyi\.minimax\skills`（71 项）与迁移前 `E:\Users\Duanyi\.minimax\.minimax\skills`（71 项）**逐项一致**。
- mcode 配置已切到新盘：`C:\Users\Duanyi\AppData\Roaming\MiniMax\minimax-agent-cn-config.json` → `localRuntimeDataParentDir = D:\Users\Duanyi`。
- 迁移脚本 `D:\Program Files\MiniMax Code\migrate-runtime-to-nvme.ps1` 是「只复制不删除」，日志 `migrate-copy-progress.log` 末尾 `COPY_OK` / `[sessions] 结束：复制 20400，跳过 0，失败 0`。
- **真正有风险的不是丢失，而是 v4.26/v4.27 只存在于安装版、且未 commit** —— 本轮已解决。

## 2. 路径拓扑（重要，别再搞混）

| 角色 | 路径 | 说明 |
|---|---|---|
| cc-haha（当前） | `D:\Users\Duanyi\.claude` | 由环境变量 `CLAUDE_CONFIG_DIR=D:\Users\Duanyi\.claude` 指定 |
| MiniMax Code | `E:\Users\Duanyi\.claude` | mcode 用 `USERPROFILE=C:\Users\Duanyi`，而 `C:\Users\Duanyi\.claude` 是 **symlink → E:\Users\Duanyi\.claude** |
| mcode 原生技能 | `D:\Users\Duanyi\.minimax\skills` | mcode 自己的技能注册目录（71 个，与 .claude 里的部分同名，双份共存是既有惯例，如 agentask-relay） |
| 技能源仓库 | `F:\soft\00selfmade\long-doc-processor` | 开发/版本管理，git 分支 main |

⇒ **E: 与 D: 两个安装版都是活的**：cc-haha 用 D:，mcode 用 E:（经 C: symlink）。两边内容必须一致，且都已各自 commit。

## 3. 本轮已交付（都已提交）

| # | 动作 | 结果 |
|---|---|---|
| 1 | 回灌 v4.26/v4.27 到源仓库（**逐文件复制 15 个**，非整目录覆盖） | `F:\soft\00selfmade\long-doc-processor`：SKILL.md + references 7（content-rules / gotchas / phase-1.7-semantic-pass / purification-prompt / qa-gates / 规约清单 / refine-stage[新]）+ scripts 7（markdown_to_html / verify_all / verify_html / refine_stage[新] / check_long_paragraphs[新] / check_html_anchors[新] / edge_interactive_check.mjs[新]） |
| 2 | 源仓库独有 6 脚本保留 | chunking / phase_orchestrator / run_pipeline / preflight_check / enforce_post_merge_4steps / semantic_block_fix **全部还在**（`diff` 只报这 6 个 "Only in F:"） |
| 3 | 源仓库 commit | `a77eca9` feat: 回灌 v4.26/v4.27（LLM 精炼阶段 + 长文体例 + 锚点交互验收）并对齐 README 到 v4.27 |
| 4 | 安装版 D: commit | `8bc8044` feat(long-doc-processor): v4.26/v4.27 安装版定稿（只 `git add -- long-doc-processor`） |
| 5 | 安装版 E: commit | `997b43c` feat(long-doc-processor): v4.26/v4.27 安装版定稿（E: 旧 junction 目标副本同步） |
| 6 | README 对齐 | v4.22 → **v4.27**（badge / 标题行 / 目录树 / 当前状态表 / 版本历史新增 v4.25–v4.27 三行 / footer）；文件计数同步为 scripts 53、references 26、tests 46、verify_all 17 条、verify_html 24 项 |
| 7 | task.md | 已追加「2026-12-12 里程碑」段 |
| 8 | 缺陷修复（**未提交，见 §5**） | `scripts/check_html_anchors.py`：中文 Windows GBK 控制台打印 `✓` 触发 `UnicodeEncodeError` 崩溃 → 改为 `errors="replace"` + ASCII 标记 `[OK]/[X]` |

## 4. 验证证据（已跑，含输出结论）

在 `F:\soft\00selfmade\long-doc-processor` 下执行，样例 `tests/regression_cases/sample_cleaned.md`，产物落在 `C:\Temp\ldp_verify\`（ASCII 路径，Edge 需要）。

| 命令 | 结果 |
|---|---|
| `python scripts/verify_all.py tests/regression_cases/sample_cleaned.md` | 11/12 规则 PASS（含 v4.25 新规约 `NO_COURSE_LEXICON` ✅）；唯一失败 `NO_HALF_WIDTH_PUNCT`（**样例自带 2 处半角逗号**，非脚本问题） |
| `python scripts/verify_html.py C:\Temp\ldp_verify\sample.html` | **全部 PASS**，含 v4.26 新增第 23 项「ordered list numbering continuous」、v4.27 新增第 24 项「anchor jump style present (scroll-behavior + scroll-margin-top)」 |
| `python scripts/regression_test.py --case tmall_2026_d11` | ✅ 1 pass, 0 fail |
| `python scripts/check_long_paragraphs.py --src <好样本>` | PASS（散文 0 / 列表项 0 / 表格行 0）——三分口径生效 |
| `python scripts/check_long_paragraphs.py --src C:\Temp\ldp_verify\bad_long.md` | **FAIL，exit 1**（散文段 1 条 / 216 字符）——判红正确 |
| `python scripts/check_html_anchors.py --html <好样本>` | PASS（4 锚点 / 9 元素有 id / 断链 0）——修复 GBK 崩溃后正常 |
| `python scripts/check_html_anchors.py --html C:\Temp\ldp_verify\bad_anchor.html` | **FAIL**：锚点断链 1 个 `['does-not-exist']`——判红正确 |
| `node scripts/edge_interactive_check.mjs C:\Temp\ldp_verify\sample.html` | ⚠️ **4 个锚点全判失败**：`scrollY=0 targetTop=266 visible=true 未滚动 / 目标未滚动到位` |

## 5. 下一步必交付（**本轮未做完，按序做**）

### 5.1 部署到 mcode 原生技能目录（用户明确要求，最高优先）
`D:\Users\Duanyi\.minimax\skills\long-doc-processor` **目前还不存在**。
推荐用 git archive 只取已跟踪文件（自动排除 `__pycache__` / `.pytest_cache`，且**不做任何删除**）：

```bash
mkdir -p /d/Users/Duanyi/.minimax/skills
cd /d/Users/Duanyi/.claude/skills && git archive HEAD long-doc-processor | tar -x -C /d/Users/Duanyi/.minimax/skills/
ls /d/Users/Duanyi/.minimax/skills/long-doc-processor/   # 期望 SKILL.md / references / scripts
```
备选（不用 git archive）：`cp -p <src>/SKILL.md <dst>/` + `cp -r <src>/{references,scripts,tests} <dst>/`，**不要用 `rm` 清 `__pycache__`**（全局红线 A）。
验证：确认 `SKILL.md` 里 `version: 4.27.0`、标题 `# long-doc-processor v4.27`；然后重启 MiniMax Code 看技能列表。

### 5.2 提交 §3-8 的 GBK 修复（现在只改了源仓库一份）
顺序：先复制 → 再各自 add/commit。

```bash
# 复制到两个安装版
cp -p /f/soft/00selfmade/long-doc-processor/scripts/check_html_anchors.py /d/Users/Duanyi/.claude/skills/long-doc-processor/scripts/check_html_anchors.py
cp -p /f/soft/00selfmade/long-doc-processor/scripts/check_html_anchors.py /e/Users/Duanyi/.claude/skills/long-doc-processor/scripts/check_html_anchors.py
# 源仓库
cd /f/soft/00selfmade/long-doc-processor && git add scripts/check_html_anchors.py && git commit -m "fix: check_html_anchors 在 GBK 控制台打印 ✓ 崩溃"
# 安装版 D:
cd /d/Users/Duanyi/.claude/skills && git add -- long-doc-processor && git commit -m "fix(long-doc-processor): check_html_anchors GBK 控制台兼容"
# 安装版 E:
cd /e/Users/Duanyi/.claude/skills && git add -- long-doc-processor && git commit -m "fix(long-doc-processor): check_html_anchors GBK 控制台兼容"
```
（若 §5.1 已用 git archive 部署，需重新 archive 一次让 mcode 目录拿到修复后的文件。）

### 5.3 修 `edge_interactive_check.mjs` 的假阳性（v4.27 新脚本的真实缺陷）
现象：目标**本就在视口内**（`visible=true`）时，点击后 `scrollY` 合法地保持 0，脚本却判「未滚动 / 目标未滚动到位」→ 短文档全部假红。
要改的判定点（文件内约 191–194、304–306 行）：
- `rec.scrolled = window.scrollY > before + 1;`
- 末尾 `if (!a.scrolled) problems.push('未滚动');` / `if (!a.arrived) problems.push('目标未滚动到位');`
建议改法：**点击前**先记录目标是否已在视口内（`rect.top >= 0 && rect.bottom <= innerHeight`）；若已在视口内，则「不滚动」视为合格，只要求 hash 正确 + 目标可见；只有原本不在视口内才要求 `scrolled && arrived`。
改完用两个样本回归：短文档（本样本，应全绿）+ 长文档（人为撑高到 >2 屏，滚动必须发生）。
⚠️ 交互脚本必须把 HTML 拷到**纯 ASCII 路径**再跑（脚本内部已自动拷到 `%TEMP%\ldp_edge_*`），Edge 对含中文的 file:// URL 会静默失败且退出码仍为 0。

## 6. 避坑（本轮实测）

- **不要 `rm`**：我原计划用 `find -exec rm -rf` 清 `__pycache__`，被全局红线 A 拦下——改用 `git archive` 取干净副本。
- skills 仓库提交**只 `git add -- long-doc-processor`**：`jsterp-upload/SKILL.md`(M)、`jsterp-upload/SKILL.md.pre-metadata.bak`(D)、`relay-port/**`(D) 是别人的在途改动，**不要带、不要删**（本轮三处 commit 都已避开）。
- `LF will be replaced by CRLF` 警告正常，**不要做整仓换行符转换**。
- `C:\Users\Duanyi\.claude` 是 symlink → `E:\Users\Duanyi\.claude`（旧副本）；cc-haha 走 `D:`。引用路径要分清，别把 mcode 的技能目录和 .claude 混为一谈。
- 本机只有 `python`（无 `python3`），Node v26.13.0（≥22，可跑 CDP 脚本）。
- mcode 会话正文在远端 runtime，**不要**再去本地日志里找它做过什么（上一轮已证伪 3 轮）。
- Windows 控制台 GBK：任何新脚本若打印 `✓/✗` 都会崩 —— 新脚本统一用 ASCII 标记或 `reconfigure(errors="replace")`。

## 7. 必读顺序（下一会话）

1. 本文件
2. `F:\soft\00selfmade\long-doc-processor\handoff-2026-12-12.md`（上一轮只读核查：v4.26/v4.27 变更明细、门禁口径）
3. `F:\soft\00selfmade\long-doc-processor\scripts\check_html_anchors.py`（§3-8 已改、待提交的那份）
4. `F:\soft\00selfmade\long-doc-processor\scripts\edge_interactive_check.mjs`（§5.3 待修）
5. `F:\soft\00selfmade\long-doc-processor\references\refine-stage.md`（v4.26 六重守恒口径全文）

## 8. 环境基线

- OS：Windows 11 Pro；shell = Git Bash（Unix 语法）；PowerShell 7+ 可用；`python`=C:\Python314
- 分支：三个仓库均在 `main`（源仓库 F: / 安装版 D: / 安装版 E: 是**三个独立 git 仓库**，HEAD 已各自不同）
- 本轮模型：MiniMax-M3.1-Flash（cc-haha）
- 本轮提交：`a77eca9`(F:) / `8bc8044`(D:) / `997b43c`(E:)；**未 push**
