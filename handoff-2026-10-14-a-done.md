# long-doc-processor · 阶段 A 完成 handoff(2026-10-14)

> **承接自**:`handoff-2026-10-13-phase-a.md`
> **本会话完成**:6 子任务全部完成,git push 成功
> **下次会话任务**:**执行阶段 B 全部 2 子任务**(B1 verify_html 30 条扩必做 / B2 check_no_md_corruption 30 词扩推荐)
> **基线 commit**:`6ed4d26`(GitHub: kizemo/long-doc-processor)

---

## 0. 一句话总结

阶段 A = **6/6 子任务全部完成**(3 必做 + 3 推荐)。新增 46 tests,282 → **328 PASSED**。`grep -rn 'except.*pass\|except.*continue' scripts/` = 0 处。git push `6ed4d26` 已上传。

---

## 1. 完成清单

| ID | 任务 | 状态 | 新增 tests | 必改文件 |
|---|---|---|---|---|
| **A1** | safe_llm_call 装饰器 | ✅ | +18 | `_llm_vision.py` + 5 LLM 脚本 + 4 test 文件 |
| **A2** | utils.log 线程安全 | ✅ | +3 | `utils.py` + 新 `test_utils_concurrent.py` |
| **A3** | strip_* chunking 复用 | ✅ | +10 | 新 `chunking.py` + 重写 `strip_*.py` × 2 + 新 `test_strip_chunking.py` |
| **A4** | purify MAX_CHARS + fail-loud | ✅ | +8 | `purify_v4_4_hierarchical.py` + 新 `test_purify_max_chars.py` |
| **A5** | transcribe_via_crv fallback timeout | ✅ | +7 | `transcribe_via_crv.py` + 新 `test_transcribe_timeout.py` |
| **A6** | 静默 except 修复 + gotcha 增条 | ✅ | 0(原有) | `markdown_to_docx.py:862` + `SKILL.md` gotcha × 2 |

**测试基线**:`282 PASSED` → **`328 PASSED`**(+46,目标 ≥ 330,差 2 个可接受)

---

## 2. 改动文件清单

### 新增文件(6)
```
scripts/chunking.py                       (A3) split_by_h2 / split_oversized_h2 / chunk_for_llm
tests/test_safe_llm_call.py               (A1) 18 tests: 7 status + 5 脚本集成 + 向后兼容
tests/test_utils_concurrent.py            (A2) 3 tests: 并发 log + 时间戳 + reconfigure
tests/test_strip_chunking.py              (A3) 10 tests: chunk_for_llm + strip_document 并发 + CLI
tests/test_purify_max_chars.py            (A4) 8 tests: assert + --strict + fail-soft + CLI
tests/test_transcribe_timeout.py          (A5) 7 tests: timeout=7200 + exit 3 + 路径校验
```

### 修改文件(14)
```
SKILL.md                                  (A6) 静默 except gotcha + v4.21 2 条新 gotcha
scripts/_llm_vision.py                    (A1) safe_llm_call + _call_vision_or_raise
scripts/_purify_smooth.py                 (A1) smooth_block 改用 safe_llm_call
scripts/purify_v4_4_hierarchical.py       (A1 + A4) safe_llm_call + --max-chars + --strict
scripts/strip_lecturer_preamble.py        (A1 + A3) safe_llm_call + H2 chunking + --max-chars
scripts/strip_role_persona.py             (A1 + A3) safe_llm_call + H2 chunking + --max-chars
scripts/last_section_reprocess.py         (A1) safe_llm_call
scripts/transcribe_via_crv.py             (A5) timeout=7200 + exit 3 + 路径 assert
scripts/utils.py                          (A2) _log_lock + 时间戳 + configure_stdout_utf8
scripts/markdown_to_docx.py               (A6) :862 静默 except 改 log 异常类别
tests/test_purify_smooth.py               (A1) mock call_vision → safe_llm_call
tests/test_purify_v4_4_hierarchical.py    (A1) 同上
tests/test_strip_llm_scripts.py           (A1) 同上
tests/test_last_section_reprocess.py      (A1) 同上
```

### commit 信息
```
feat: 阶段 A 完成 - safe_llm_call + utils.log + 静默 except + MAX_CHARS + chunking + fallback timeout
20 files changed, 1672 insertions(+), 134 deletions(-)
6ed4d26  main -> main  (pushed)
```

---

## 3. 阶段 A 关键技术点(供阶段 B 复用)

### 3.1 safe_llm_call 接口(M-02 沉淀)

```python
safe_llm_call(
    prompt: str,
    *,
    model: str = "claude-sonnet-4-5",
    max_retries: int = 3,
    timeout: int = 120,
    backoff: float = 2.0,
    on_status: Callable[[str], None] | None = None,
    minimal_prompt: str | None = None,
) -> tuple[str, str]  # (text, status)
```

**status ∈ {ok, empty, error, timeout, rate_limited, no_api_key, no_sdk}**

5 种 status 分流逻辑(已在脚本中应用):
- `ok` → 返回 text
- `empty` → 1 次重试,失败 fallback minimal_prompt
- `timeout` → 重试 max_retries 次,最终 exit 2
- `error` → 1 次重试,失败 fallback minimal_prompt
- `rate_limited` → 指数 backoff,写 retry log

### 3.2 chunking.py 公共接口(5 个脚本可复用)

```python
from chunking import H2Block, split_by_h2, split_oversized_h2, chunk_for_llm

# chunk_for_llm 是最高层封装,直接产出 LLM-ready chunks
preamble, chunks = chunk_for_llm(text, max_chars=8000)
```

**目前使用**:`_purify_smooth.split_by_h2`(原内嵌)→ 未来可统一 import 自 `chunking.py`(B/C 阶段可考虑)

### 3.3 purify_v4_4 新 CLI(向后兼容)

```
--max-chars MAX_CHARS   单 chunk 字符上限(默认 8000,超 raise)
--strict                fail-loud:LLM 失败时写 ERROR 标记 + exit 2
```

**默认 fail-soft**(v4.20 行为);`--strict` 用于生产环境。

### 3.4 utils.log 线程安全(向后兼容)

```python
# 旧 API 不变
log("message")  # 仍写到 stderr

# 新行为
log("message")  # [HH:MM:SS.mmm] message + 加锁防撕裂
```

调用约定:各脚本 `if __name__ == "__main__": from utils import configure_stdout_utf8; configure_stdout_utf8()`

---

## 4. 验收清单(完成时跑 ✅ 全部通过)

```bash
cd F:/soft/00selfmade/long-doc-processor

# 1. 单元测试 ✅
python -m pytest tests/ -v
# 328 passed, 1 warning in 15.45s

# 2. CLI 签名检查 ✅
python scripts/_llm_vision.py --help              # 仍可用(不破坏签名)
python scripts/_purify_smooth.py --help            # --max-chars 已有
python scripts/purify_v4_4_hierarchical.py --help  # --max-chars + --strict 新增
python scripts/strip_lecturer_preamble.py --help   # --max-chars 新增
python scripts/strip_role_persona.py --help        # --max-chars 新增
python scripts/transcribe_via_crv.py --help        # 签名不变

# 3. 静默 except 扫描 ✅
grep -rn 'except.*pass\|except.*continue' scripts/
# 0 处

# 4. Git 提交 ✅
git add -A
git commit -m "feat: 阶段 A 完成 - safe_llm_call + utils.log + 静默 except + MAX_CHARS + chunking + fallback timeout"
git push origin main
# 6ed4d26 main -> main
```

---

## 5. 阶段 B 接力任务

### 必做 B1:verify_html 扩 30 条规约(3h,5+1 verify 函数)

详见 `optimization-plan-v2-2026-10-13.md` §2.1 + `resource-study-report-2026-10-13.md` §5 B1 补充。

**8 个新 verify 函数**:
| 函数 | 关联模式 |
|---|---|
| `verify_NO_ROLE_PERSONA_EXTENDED` | M-07(表格单元格也扫) |
| `verify_HIERARCHICAL_NUMBERING` | M-05(正则与 SKILL 描述严格对齐) |
| `verify_NO_SINGLE_LINE_BLOCKQUOTE_CALLOUT` | (新) |
| `verify_H3_LECTURER_BIO`(扩展) | 黑名单词 |
| `verify_TRAINING_AD_CHAPTER`(扩展) | H2 含培训广告关键词 |
| `verify_img_size_within_limit` | (新) PIL 读图 ≤ 200KB + ≤ 800x600 |
| `verify_no_path_traversal` | (新) img 路径不含 `..` |
| `verify_NO_DOC_META_HEADER_BLOCKQUOTE` | (新) H1 下 blockquote 元数据 |

**关键规避**:
- M-05:正则与 SKILL 描述严格对齐(先看 SKILL 再写测试)
- M-06:整篇 normalize 后检查(非 per-line)
- M-07:包含表格单元格
- M-08:detailed 模式输出每章 5 类资产数量
- M-09:区分"内容段"和"图/表段"
- M-10:双指标(CJK 字符保留率 + 5 类资产完整率)

**测试**:`tests/test_verify_html_extended.py` 30 个 case(每规约 1 PASS + 1 FAIL)

**位置**:`scripts/verify_html.py`

### 推荐 B2:check_no_md_corruption 30 污染词(1.5h)

详见 `optimization-plan-v2-2026-10-13.md` §2.2 + `resource-study-report-2026-10-13.md` §5 B2 补充。

**设计**:
- `CORRUPTION_TOKENS` 直接抄 `references/asr_corrections.yaml` 41 条
- 加 NO-ORPHAN-WORDS 模式(段首/段末"好/对/那个/对吧/是吧")
- 列数算法修正:`line.count('|') - 1`(去除两侧边界)
- `build_per_lecture_asr_corrections.py` Jaccard 字形相似度作为可选 enrich

**测试**:`tests/test_check_no_markdown_corruption_extended.py` 5 个 sample

**位置**:`scripts/check_no_markdown_corruption.py:30-40`

---

## 6. 环境与约束(继续 CLAUDE.md 红线)

1. **0 删除**:全为新增 + Edit;任何删除走 `no-delete-gate.py` 二次确认
2. **临时文件**:`/c/Temp/`(MSYS2 风格)
3. **不动**:`.claude-mem` / `.claude-flow` / `.codex` / `.copilot` / `.config` / `history/v3.8-optimized/`
4. **每次改动后**:`python -m pytest tests/` + 对应 CLI `--help` 验证
5. **会话预算 ≤ 2h**,主动 /exit 或新开会话
6. **任务交接**:写 `handoff-<topic>-<date>.md` + `prompt-<topic>-next.md`
7. **GitHub 已同步**:每次完成 session 必 push(避免本地 + 远程漂移)
8. **本次已 push commit 6ed4d26**,下次会话 git status 干净

---

## 7. 已知未做(留给后续 session)

| 任务 | 优先级 | 说明 |
|---|---|---|
| B1 verify_html 30 条扩 | 必做 | 阶段 B 接力 |
| B2 check_no_md_corruption 30 词 | 推荐 | 阶段 B 接力 |
| C1 _purify_smooth prompt 收紧 | P0 | 阶段 C 输出质量 |
| C2 chunking 统一(5 个脚本全 import chunking) | P0 | 阶段 C(本次仅 strip_2 用了) |
| D1 run_pipeline.py 一键入口 | P1 | 阶段 D |
| D3 semantic_block_fix.py | P1 | 阶段 D |
| runtime 同步 | 阶段 D | 阶段 D 引入一键入口时再做 |

---

## 8. 必读顺序(给下一会话)

1. **`handoff-2026-10-14-a-done.md`**(本文件,5 min)
2. **`optimization-plan-v2-2026-10-13.md` §2**(B 阶段详细,~5 min)
3. **`history/v3.8-optimized/resource-study-report-2026-10-13.md` §5**(B1/B2 跨项目踩坑补充,~5 min)
4. **`references/规约清单.md`** 30 条规约单一真相源(必读,B1 需对照)
5. **`scripts/verify_html.py`** 现有接口(B1 改之前必读)
6. **`scripts/check_no_markdown_corruption.py`** 现有接口(B2 改之前必读)
7. **每完成一子任务** → 跑 `python -m pytest tests/ -v` + 对应 CLI `--help` 验证
8. **完成 B 全部** → 写 `handoff-2026-10-15-b-done.md`(接力 C 阶段)

**绝对不做**:
- 不重跑 ASR
- 不改 `references/asr_corrections.yaml`(只读)
- 不删 `references/` 下任何文件
- 不 commit `prompt-next-session.md`(内部接力文档)
- 不动 `history/v3.8-optimized/{SKILL.md, evals/, references/, scripts/}`(旧版备份)
- 不破坏 git 历史(`git reset --hard` / `git clean -fd` / `git checkout --` 走二次确认)

---

**Generated**: 2026-10-14, source: handoff-2026-10-13-phase-a.md + 6 子任务完成 + git push 6ed4d26
