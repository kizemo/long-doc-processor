# 下一轮 prompt（承接 handoff-2026-12-17-v4.31.md §8 收官记录）

基线：源仓库 F: main @ e90997a（v4.31 已 feat+docs 收官，GitHub 已推）；
四部署点（D/E/C cc-haha + mcode）文件同步 mismatch=none，各点 pytest 110 passed（子集口径：105 既有 + 5 新增）。
源仓库全量口径：378 passed + 46 failed + 16 errors（failed/errors 为既有历史债）。

本轮必做（候选，按优先级）：
1. 实战验证：拿一份真实长文档跑 `--recap`，Edge 无头截图验收折叠/主题切换/切换图元三交互 + R8 门禁全绿；
2. 清偿历史债：修 `scripts/utils.py` 缺 `find_files_by_ext` 等导致的 16 个 collection error 与 46 个既有 failed；
3. P3 增强（真·试算滑杆/逐句重放）**未授权不做**——需「放宽 R5 + 脚本白名单审计」独立提案。

禁止：不 rebase/reset/push E:、C: clone；不删文件；不动别的 skill 的改动；不改共享 CSS 段。
