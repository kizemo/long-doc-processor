# Handoff 2026-12-12（完结）· 技能恢复 + 缺陷修复全部落地

> 承接 `handoff-2026-12-12-recovery.md` §5 的三项待办，**本轮全部完成**。

## 1. 结论

| # | 待办（recovery §5） | 状态 | 证据 |
|---|---|---|---|
| 5.1 | 部署到 mcode 原生技能目录 | ✅ | `D:\Users\Duanyi\.minimax\skills\long-doc-processor\` 已存在（SKILL.md / references / scripts / tests） |
| 5.2 | GBK 修复提交到 F: / D: / E: 三处 | ✅ | 见 §2 提交表 |
| 5.3 | `edge_interactive_check.mjs` 假阳性 | ✅ | 短文档 4/4 通过、长文档 32/32 通过，exit 0 |

## 2. 提交（三个独立 git 仓库，均未 push）

| 仓库 | commit | 内容 |
|---|---|---|
| `F:\soft\00selfmade\long-doc-processor` | `b240c9b` | fix: edge_interactive_check 假阳性 + check_html_anchors GBK 兼容 |
| `D:\Users\Duanyi\.claude\skills` | `a3ac3e1` | 同上（安装版 D:） |
| `E:\Users\Duanyi\.claude\skills` | `bb06b52` | 同上（安装版 E:） |

前序提交（未变）：源仓库 `a77eca9` / D: `8bc8044` / E: `997b43c`。

## 3. 本轮代码改动（只有 2 个文件）

### `scripts/check_html_anchors.py`
GBK 控制台打印 `✓` 崩溃 → `sys.stdout/stderr.reconfigure(errors="replace")` + ASCII 标记 `[OK]/[X]`。

### `scripts/edge_interactive_check.mjs`（3 处）
1. **视口内锚点不再判「未滚动」**：点击前记录 `alreadyVisible`（`rect.top>=0 && rect.bottom<=innerHeight`）；
   判定改为 `needsScroll = !alreadyVisible`，只有原本不在视口内才要求 `scrolled && arrived`。
2. **文档末尾锚点不再判「目标未滚动到位」**：`waitTargetArrived` 增加兜底 —— 已滚到底（`scrollY >= maxScroll-2`）
   且目标在视口内即算到位（末尾锚点本来就到不了 top=16）。
3. **长文档不再 Runtime.evaluate 超时**：`CDP.send` 增加 `timeoutMs` 参数，evaluate 放宽到 600s；
   `alreadyVisible` 时跳过 4s 的到达等待。

## 4. 验证证据（本轮实跑）

| 命令 | 结果 |
|---|---|
| `node scripts/edge_interactive_check.mjs C:\Temp\ldp_verify\sample.html`（短文档，4 锚点） | 4/4 通过，exit 0（修复前 4/4 假红） |
| `node scripts/edge_interactive_check.mjs C:\Temp\ldp_verify\long.html`（30 节长文档，32 锚点） | 32/32 通过，exit 0（修复前末尾 6 个假红） |
| 长样本生成 | `C:\Temp\ldp_verify\long.md` → `markdown_to_html.py` → `long.html`（docHeight 8827+） |
| mcode 目录校验 | `grep alreadyVisible` = 5、`grep reconfigure` = 2、SKILL.md 含 v4.27 描述 ✅ |

## 5. 遗留（可选，不紧急）

- README 未记录 v4.27 这两个修复点（版本号已是 v4.27）。
- `D:\Users\Duanyi\.minimax\skills\long-doc-processor` 是**纯拷贝、非 git 仓库**：以后改技能需
  `cd /d/Users/Duanyi/.claude/skills && git archive HEAD long-doc-processor | tar -x -C /d/Users/Duanyi/.minimax/skills/` 重新部署。
- 上一轮 verify_all 的 `NO_HALF_WIDTH_PUNCT` 失败属样例自带半角逗号，非脚本问题（已在 recovery handoff 记录）。

## 6. 环境基线

- Windows 11 / Git Bash / `python`=C:\Python314 / Node v26.13.0；三个仓库均在 `main`，**均未 push**。
- 交互脚本的 HTML 必须放纯 ASCII 路径（`C:\Temp\ldp_verify\`），Edge 对含中文 file:// URL 会静默失败且退出码仍 0。
- 本轮结束时 MiniMax 额度块已用 98%（块结束 00:00）—— 下轮建议开新会话。
