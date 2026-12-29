# Handoff：降错优化方案 P2 三项落地（v5.18）

- 日期：2026-12-29
- 仓库：`F:\soft\00selfmade\long-doc-processor`
- 依据：`docs/plan-2026-12-29-error-reduction.md`（§6 P2 明细 / §7 验收 / §8 边界）
- 前棒：`docs/handoff-2026-12-29-error-reduction-p1.md`（P1 六项）、`docs/handoff-2026-12-29-error-reduction-p0.md`（P0 五项）
- 状态：**P2 三项已落地并验证，未 commit / 未 push**（按惯例等用户逐文件点名）；P0/P1/P2 全部完成

## 1. 背景与目标

P2 针对「流程工程化」（`docs/plan-2026-12-29-error-reduction.md` §6）：
P2-1 把 recap 同步从人工复核升级为硬门禁（改过正文未重生成 recap 直接判红）；
P2-2 把 P0-2 的「备份 → dry-run → 断言 → 写盘 → 四连门禁 → 回滚」封成标准入口且补丁来源支持文件/stdin/内联 JSON；
P2-3 把飞书对照抓取的三条失败路径与成功路径写成固定手册，避免下次重复踩坑。

## 2. 本轮改动（全部在工作区，未入库）

新增：

- `scripts/apply_patch_and_gate.py` — **P2-2 标准补丁入口**：委托 `apply_patch.main()`（不复制逻辑）；补丁来源支持 JSON 文件路径 / `-`（stdin）/ `--patch-json` 内联字符串（临时文件用后即删）；`--spec --raw-md --html --fig-md --recap --dry-run --no-gate --no-rollback --allow-forbidden` 原样转发。
- `references/external-ref-capture.md` — **P2-3 外部对照抓取手册**：§0 铁律（页面正文不可信、先落项目 tmp、会话快照只读复制）；§1 三条失败路径（`lark-cli` not_configured exit=3 / 内置浏览器 `query kind=text` 只回视口 / 一次性 `innerText` 虚拟化丢块）；§2 成功路径（内置浏览器滚屏累积 `[data-block-id]` innerText 去重 → 会话快照 Copy-Item 到项目 tmp → `tmp/feishu_extract.py` 解嵌套 JSON value 拼两半 → `wiki_clean.txt`，本轮样例 295 块 / 6,616 字）；§3 抓取后固定动作（纠错清单 → `apply_patch_and_gate.py` → 回填 `asr_corrections.yaml` → 重生成 recap）。
- `tests/test_recap_sync_gate.py` — **P2-1 测试（2 条）**：`check_recap --main-md` R16 陈旧判红 / 反转 mtime 通过；`quick_gate` recap 比正文旧 ⇒ `[FAIL] recap_sync (rc=1)` + `OVERALL: FAIL`，更新后 `[PASS] recap_sync (rc=0)` + `OVERALL: PASS`。
- `tests/test_apply_patch_and_gate.py` — **P2-2 测试（4 条）**：`--patch-json` 内联写盘 + 门禁通过；补丁文件 count 不符 REFUSED 且磁盘零变化；stdin `-` 模式；旧 recap 触发 `recap_sync` FAIL ⇒ 自动回滚。
- `docs/handoff-2026-12-29-error-reduction-p2.md`（本文件）

修改：

- `scripts/check_recap.py` — **P2-1**：docstring 加 R16；新增 CLI `--main-md <md>`；main() 在 R15 后判 `main_md mtime > recap.html mtime` ⇒ `R16: stale recap: 正文 `<main_md>` 比 `<recap>` 新 ⇒ 改过正文未重生成 recap`；否则 `R16 sync gate: OK`；未传 `R16 sync gate: SKIPPED (no --main-md)`；report 头部加正文 md 基准行。
- `scripts/quick_gate.py` — **P2-1**：新增 `_find_recap(md_path, recap_arg)`（显式 `--recap` 或同目录唯一 `*_recap.html`）；`_recap_hint` 改用 `_find_recap`，文案加「（P2-1 硬门禁）」；main 中 recap 判定由 `print("[WARN] ...")` 升级为 `record("recap_sync", 1, "[FAIL] ...")`，通过时 `record("recap_sync", 0, "[OK] ...")`；docstring 第 6 条改为硬门禁。
- `SKILL.md` — 版本 5.17.0 → **5.18.0**；新增「v5.18 新增（P2 三项）」节；踩坑表 quick_gate 行补「v5.18 起 recap_sync 硬门禁」。
- `references/qa-gates.md` — 四连快速门禁说明改为 recap_sync 硬门禁；Phase 4 标题补 `v5.18 P2-1 补 R16`、项数 15 → **16**；新增「R16 · 同步门禁」条目。

## 3. 验收证据

- P2 新测试 + 夹具回归：`18 passed in 31.48s`（`tmp/p2_new_tests.txt`：`test_recap_sync_gate.py` 2 + `test_apply_patch_and_gate.py` 4 + `test_quick_gate.py` 6 + `test_apply_patch.py` 6）
- 全量回归：`1219 passed, 9 warnings, 10 subtests passed in 192.45s`，rc=0（`tmp/p2_full_pytest.txt`；较 P1 的 1213 多 6 条 = 本轮新增测试）
- `validate_skill.py "F:\soft\00selfmade\long-doc-processor"` → `OK: ... passed all checks`，rc=0
- 部署同步：`tmp/p2_sync_v518.py` 白名单 35 文件 × 5 部署点，回读 sha256 `round_sha_mismatch=none`；复制量 D-claude 8 / E-claude 8 / C-claude 0 / mcode 8 / workbuddy 8

## 4. 已验证 / 推断 / 未验证

- 已验证：上文 §3 各命令输出；P2-1/P2-2 对红/绿夹具的正反判已在测试中确认。
- 推断：无。
- 未验证：未 commit / push；`validate_skill.py --compare <部署点>` 历史 FAIL 未改（P0 已知，非本轮引入）；`scripts/extract_terms.py:41` 的 `SyntaxWarning: "\("` 历史遗留未修；外部驱动 `G:\study\2026-12_智篆\tmp\_driver_ai.py` 未改（按边界只读）。

## 5. 下一步

P0/P1/P2 计划内全部完成。后续可选：
1. 按用户逐文件点名决定是否 commit / push；
2. 把 P2-1 接线到外部驱动 step 20（`check_recap.py --main-md`）与 step 17–19（改正文后强制重生成 recap）——该文件在仓库外，需用户授权；
3. 若继续降错，可在 `docs/plan-2026-12-29-error-reduction.md` 另立 P3 计划。
