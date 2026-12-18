# long-doc-processor · 阶段 C 完成 handoff(2026-10-16)

> **承接自**:`handoff-2026-10-15-b-done.md`
> **本会话完成**:C1-C4 全部完成,git push 成功
> **下次会话任务**:**执行阶段 D 全部 7 子任务**(D1 run_pipeline.py 一键入口 / D2 preflight_check.py / D3 semantic_block_fix.py / D4 enforce_post_merge_4steps.py / D5 Phase 1.7/1.8 orchestrator / D6 幂等性 + 断点续跑 / D7 时间预算埋点)
> **基线 commit**:`31a4a10`(GitHub: kizemo/long-doc-processor)

---

## 0. 一句话总结

阶段 C = **4/4 子任务全部完成**(C1 prompt 收紧 / C2 chunking 统一 / C3 fail-loud verify / C4 verbose status)。新增 29 tests,372 → **401 PASSED**。verify_all RULES:20 → **21 条**。5 个 LLM 脚本全部支持 `--verbose`。git push `31a4a10` 已上传。

---

## 1. 完成清单

| ID | 任务 | 状态 | 新增 tests | 改动文件 |
|---|---|---|---|---|
| **C1** | _purify_smooth prompt 收紧 | ✅ | +7 | `_purify_smooth.py` + 新 `test_smooth_prompt_tightening.py` |
| **C2** | chunking 统一(消除 5 脚本重复) | ✅ | +9 | `chunking.py` + `_purify_smooth.py` + 新 `test_chunking_unified.py` |
| **C3** | fail-loud 验证脚本 | ✅ | +5 | `verify_all.py` + 新 `test_verify_purify_fail_loud.py` |
| **C4** | safe_llm_call verbose status | ✅ | +8 | `utils.py` + 5 LLM 脚本 + 新 `test_verbose_status.py` |

**测试基线**:`372 PASSED` → **`401 PASSED`**(+29,目标 ≥ 400)

---

## 2. C 阶段详细技术点

### C1 prompt 收紧关键变化

**原 v4.16**:"对以下一份已净化的 Markdown 章节做通顺化重写,**只改写不通顺的句子**,**禁止删除或新增任何实质内容**(同义改写 OK)"

**新 v4.21**:**只删不改、只重排不重写**。显式禁止:
- ❌ 同义改写原句(把"嗯...今天讲电钻"改成"电钻是经典"是违规)
- ❌ 润色用词(把"标签权重"改成"权重标签"是违规)
- ❌ 合并逻辑相关的完整句子(只允许合并 ASR 串扰的同一句话)

**设计原理**(M-02 / M-10 衍生):
- LLM "改写" 会引入风格污染(把讲师原话改成书面语,丢失口语特征)
- v4.18 智篆项目证实:同义改写过度导致 NO-INFO-LOSS FAIL
- 重排(句序/合并短句)是 OK 的,因为不改变字面表述

### C2 chunking 统一关键变化

**之前**:`_purify_smooth.py` 重复定义 `H2Block` / `split_by_h2` / `split_oversized_h2` / `MAX_CHUNK_CHARS` / `_split_by_chars`(与 `chunking.py` 重复 130+ 行)

**现在**:
- `chunking.py` 加 `MAX_CHARS` 常量(8000),`DEFAULT_MAX_CHARS` 兼容别名
- `_purify_smooth.py` 删所有重复定义,改 `from scripts.chunking import ...`
- `smooth_document` 用 `chunk_for_llm` 一次性切分(替代手写 `split_by_h2` + `split_oversized_h2` 组合)
- 行为不变(`test_purify_smooth.py` 26 个原测试全过,无 API 变更)

**测试验证**:`assertIs(smooth.H2Block, chunking.H2Block)` — 同一对象,非副本。

### C3 fail-loud 验证关键变化

`verify_all.py` 新增 `verify_purify_fail_loud`:
- 扫产物中 `**ERROR**:LLM 净化失败` 或 `**ERROR**:LLM 失败` 标记
- A4 的 `--strict` 模式:LLM 全部失败的 chunk 在产物中写 ERROR 标记
- 本规则验证:产物中不应残留 ERROR 标记(若有,说明 LLM 部分仍失败)

RULES 注册表:20 → **21 条**。

### C4 verbose status 关键变化

`utils.py` 新增 `make_verbose_status_callback(prefix)` 工厂:
- 生成的 callback 把 safe_llm_call 的 status(ok / empty / error / timeout / rate_limited / no_api_key / no_sdk) 写到 stderr
- 便于 5 worker 并发时 debug 状态分流

5 个 LLM 脚本都加 `--verbose` flag(默认 off,向后兼容):
```
_purify_smooth.py         --verbose
purify_v4_4_hierarchical.py --verbose
strip_lecturer_preamble.py --verbose
strip_role_persona.py     --verbose
last_section_reprocess.py --verbose
```

---

## 3. 改动文件清单

### 新增(4)
```
tests/test_smooth_prompt_tightening.py   (C1) 7 tests
tests/test_chunking_unified.py           (C2) 9 tests
tests/test_verify_purify_fail_loud.py    (C3) 5 tests
tests/test_verbose_status.py             (C4) 8 tests
```

### 修改(8)
```
scripts/_purify_smooth.py                (C1 + C2 + C4) prompt 收紧 + chunking 统一 + --verbose
scripts/chunking.py                      (C2) 加 MAX_CHARS 常量
scripts/purify_v4_4_hierarchical.py      (C4) --verbose + on_status
scripts/strip_lecturer_preamble.py       (C4) --verbose + on_status
scripts/strip_role_persona.py            (C4) --verbose + on_status
scripts/last_section_reprocess.py        (C4) --verbose + on_status
scripts/utils.py                         (C4) make_verbose_status_callback
scripts/verify_all.py                    (C3) verify_purify_fail_loud + RULES 注册
```

### commit 信息
```
feat: 阶段 C 完成 - prompt 收紧 + chunking 统一 + fail-loud verify + verbose status
12 files changed, 653 insertions(+), 168 deletions(-)
31a4a10  main -> main  (pushed)
```

---

## 4. 验收清单(完成时跑 ✅ 全部通过)

```bash
cd F:/soft/00selfmade/long-doc-processor

# 1. 单元测试 ✅
python -m pytest tests/ -v
# 401 passed, 1 warning in 15.08s

# 2. CLI 验证 ✅
python scripts/_purify_smooth.py --help         # --verbose 已加
python scripts/purify_v4_4_hierarchical.py --help  # --strict + --verbose
python scripts/strip_lecturer_preamble.py --help  # --verbose
python scripts/strip_role_persona.py --help  # --verbose
python scripts/last_section_reprocess.py --help  # --verbose

# 3. 静默 except 扫描 ✅
grep -rn 'except.*pass\|except.*continue' scripts/
# 0 处

# 4. Git 提交 ✅
git commit -m "feat: 阶段 C 完成 - ..."
git push origin main
# 31a4a10 main -> main
```

---

## 5. 阶段 D 接力任务(7 子任务,一键入口)

### 阶段 D 详细(optimization-plan-v2-2026-10-13.md §3)

阶段 D = **一键入口**(P1,8-10h,7 子任务):
- **D1** `run_pipeline.py` 串 Step 0/0.5/0.6/0.7 + Phase 0/1/2/3 + verify_all(主入口,~3h)
- **D2** `preflight_check.py` 必做首问强制钩子(~1h)
- **D3** `semantic_block_fix.py` D0 净化脚本(~1.5h)
- **D4** `enforce_post_merge_4steps.py` 固化 v4.9.1 必做 4 步(~1h)
- **D5** Phase 1.7/1.8 orchestrator(~1h)
- **D6** 幂等性 + 断点续跑(`pipeline_state.json`)(~1.5h)
- **D7** 时间预算埋点(~0.5h)

**预估**:8-10h,2-3 session。每 session ≤ 2h,主动 /exit。

**D1 是核心**:串所有 phase。其他都是辅助 hook。

### D1 run_pipeline.py 设计

```python
# 核心接口
python scripts/run_pipeline.py \
  --input input.mp4 \
  --stem 讲义标题 \
  --output-dir output/test-crv2/讲义标题

# 内部流程
Step 0.0  preflight_check (D2)
Step 0.5  output dir
Step 0.6  OUTPUT_STEM
Step 0.7  是否插入截图
Phase 0   ASR (transcribe_via_crv.py)
Phase 1   净化 (purify_v4_4 + _purify_smooth)
Phase 1.5 _post_terms_fix
Phase 1.7 LLM Semantic Pass (strip_lecturer_preamble / strip_role_persona)
Phase 1.8 原帧智能裁剪 (可选,按 Step 0.7 选择)
Phase 2   合并 (purify_chunks merge)
Phase 3   渲染 HTML (markdown_to_html.py) + verify_all.py
```

---

## 6. 必读顺序(给下一会话)

1. **`handoff-2026-10-16-c-done.md`**(本文件,5 min)
2. **`optimization-plan-v2-2026-10-13.md` §3**(D 阶段详细,~5 min)
3. **`SKILL.md` "⚡ 必做首问 4 步"段**(D2 必读)
4. **`references/av-end-to-end-checklist.md`**(D1 必读,含 Step 0/0.5/0.6/0.7 详细)
5. **`scripts/regression_test.py`** 现有接口(D1 集成参考)
6. **每完成一子任务** → 跑 `python -m pytest tests/ -v` + 对应 CLI `--help` 验证
7. **完成 D 全部** → 写 `handoff-2026-10-17-d-done.md`(接力 E 阶段)

**绝对不做**:
- 不重跑 ASR
- 不改 `references/asr_corrections.yaml`(只读)
- 不删 `references/` 下任何文件
- 不 commit `prompt-*` 接力文档
- 不动 `history/v3.8-optimized/`
- 不破坏 git 历史
- 临时文件 `/c/Temp/`

---

**Generated**: 2026-10-16, source: handoff-2026-10-15-b-done.md + C1-C4 完成 + git push 31a4a10
