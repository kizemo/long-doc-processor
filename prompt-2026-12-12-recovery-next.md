# 承接 prompt · 2026-12-12（续）

- 承接：`F:\soft\00selfmade\long-doc-processor\handoff-2026-12-12-recovery.md`（**先完整读它**，细节全在里面）
- 基线：分支 main；源仓库 `F:\soft\00selfmade\long-doc-processor`（HEAD `a77eca9`）；安装版两份 `D:\Users\Duanyi\.claude\skills`（`8bc8044`）、`E:\Users\Duanyi\.claude\skills`（`997b43c`）
- 本轮做过的：回灌 15 文件 → 源仓库 commit → 两个安装版 commit → README 对齐 v4.27 → 跑通验证 → 修了 check_html_anchors 的 GBK 崩溃（**该修复尚未提交**）
- 本轮只剩 3 件事（详见 handoff §5）：
  1. **部署到 mcode 原生技能目录** `D:\Users\Duanyi\.minimax\skills\long-doc-processor`（目前不存在）→ 用户的核心诉求
  2. 把 GBK 修复提交到 F: / D: / E: 三处（先复制再 add，别用 `git add -A`）
  3. 修 `edge_interactive_check.mjs` 假阳性：目标已在视口内时不应判「未滚动」
- 期限/约束变化：上一轮要求「本轮只做回灌一件事」已**完成**；本轮可动文件（本轮已越过只读阶段）
- 禁止事项：不删任何文件、不整目录覆盖、不做换行符转换、不动 `jsterp-upload` / `relay-port` 的在途改动、不 push
