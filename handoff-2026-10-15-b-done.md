# long-doc-processor · 阶段 B 完成 handoff(2026-10-15)

> **承接自**:`handoff-2026-10-14-a-done.md`
> **本会话完成**:B1 + B2 全部完成,git push 成功
> **下次会话任务**:**执行阶段 C 全部 4 子任务**(C1 prompt 收紧 / C2 chunking 统一 / C3 fail-loud / C4 verbose status)
> **基线 commit**:`a95fce2`(GitHub: kizemo/long-doc-processor)

---

## 0. 一句话总结

阶段 B = **2/2 子任务全部完成**(B1 必做 + B2 推荐)。新增 44 tests,328 → **372 PASSED**。verify_all RULES 注册表:12 → **20 条**(3 基础 + 9 旧 + 8 新)。check_no_markdown_corruption 污染词:3 → **44 条**。git push `a95fce2` 已上传。

---

## 1. 完成清单

| ID | 任务 | 状态 | 新增 tests | 改动文件 |
|---|---|---|---|---|
| **B1** | verify_all 扩 20 条规约 | ✅ | +30 | `verify_all.py` + 新 `test_verify_all_b1.py` |
| **B2** | check_no_md_corruption 30 污染词 | ✅ | +14 | `check_no_markdown_corruption.py` + 新 `test_check_no_markdown_corruption_extended.py` |

**测试基线**:`328 PASSED` → **`372 PASSED`**(+44,目标 ≥ 350)

---

## 2. B1 详细:verify_all 8 个新 verify 函数

| 函数 | 关联模式 | 关键点 |
|---|---|---|
| `verify_no_role_persona_extended` | M-07 | 表格单元格也扫 + 引号豁免正则 |
| `verify_hierarchical_numbering` | M-05 | 正则 `^##\s+(\d+)\.\s+\S` 与 SKILL 严格对齐 |
| `verify_no_single_line_blockquote_callout` | M-06 | 整篇 normalize,单行 `>` 计数(多行 box 合法) |
| `verify_h3_lecturer_bio_extended` | v4.14 | 加 9 类黑名单(主讲人资历/线下/招生/系统课等) |
| `verify_training_ad_chapter_extended` | v4.14 | 加 4 类关键词(会员价/购物车链接报名/线下系统课程/线下 N 天) |
| `verify_img_size_within_limit` | v4.19 | PIL 读图 ≤200KB + ≤800x600,PIL 未装跳过 |
| `verify_no_path_traversal` | (新) | img src / link 不含 `..` |
| `verify_no_doc_meta_header_blockquote` | (新) | H1 后紧跟 blockquote(与 NO_DOC_META_BLOCKQUOTE 互补) |

**RULES 注册表**(20 条):
```
基础 3 项:FRONTMATTER / LINKS / CJK_RATIO
扩展 9 项:NO_DOC_META_HEADER / NO_DOC_META_BLOCKQUOTE / H3_LECTURER_BIO /
           NO_SINGLE_SUBHEADING / TRAINING_AD_CHAPTER / NO_NESTED_NUMBERING /
           H4_PER_H3_MAX / H4_TOTAL_MAX / NO_ORPHAN_H3
v4.21 B1 新增 8 项:NO_ROLE_PERSONA_EXTENDED / HIERARCHICAL_NUMBERING /
                    NO_SINGLE_LINE_BLOCKQUOTE_CALLOUT / H3_LECTURER_BIO_EXTENDED /
                    TRAINING_AD_CHAPTER_EXTENDED / IMG_SIZE_WITHIN_LIMIT /
                    NO_PATH_TRAVERSAL / NO_DOC_META_HEADER_BLOCKQUOTE
```

---

## 3. B2 详细:check_no_md_corruption 44 污染词

**CORRUPTION_TOKENS**:3 → **44 条**(v4.12 原 3 + asr_corrections.yaml 41)
- 长词 9:皮气护理/最大化作间法/相产品均头/数据筛毯/...
- 中词 16:心中式/带梦图/掀车/摩特图/...
- 短词 13:权占/点几率/汉堡国/心客/打笔/...
- 英文 3:打爆/GGC/AI助力

**NO-ORPHAN-WORDS 新增**(规约 26):
- `ORPHAN_WORD_TOKENS` = [好, 对, 那个, 对吧, 是吧, 嗯, 啊, 哦, 呢, 这个, 然后]
- `ORPHAN_PARAGRAPH_MAX_LEN` = 20 字符
- 检测段首/段末孤立词(单独成段)

**列数算法修正**:
- 原:`line.count('|')` — 多计 1 列
- 新:`line.count('|') - 1` — 正确去除两侧边界

---

## 4. 改动文件清单

### 新增(2)
```
tests/test_verify_all_b1.py                       (B1) 30 tests
tests/test_check_no_markdown_corruption_extended.py (B2) 14 tests
```

### 修改(2)
```
scripts/verify_all.py                              (B1) 12 → 20 规则,加 8 个 verify 函数
scripts/check_no_markdown_corruption.py            (B2) 3 → 44 污染词,加 NO-ORPHAN-WORDS,列数算法修正
```

### commit 信息
```
feat: 阶段 B 完成 - verify_all 扩 20 条 + check_no_md_corruption 44 污染词
4 files changed, 1200 insertions(+), 4 deletions(-)
a95fce2  main -> main  (pushed)
```

---

## 5. 验收清单(完成时跑 ✅ 全部通过)

```bash
cd F:/soft/00selfmade/long-doc-processor

# 1. 单元测试 ✅
python -m pytest tests/ -v
# 372 passed, 1 warning in 15.64s

# 2. CLI 验证 ✅
python scripts/verify_all.py            # 20 条规则全量跑
python scripts/check_no_markdown_corruption.py --help  # 44 污染词

# 3. 静默 except 扫描 ✅
grep -rn 'except.*pass\|except.*continue' scripts/
# 0 处

# 4. Git 提交 ✅
git commit -m "feat: 阶段 B 完成 - verify_all 扩 20 条 + check_no_md_corruption 44 污染词"
git push origin main
# a95fce2 main -> main
```

---

## 6. 阶段 C 接力任务

### 阶段 C 详细(optimization-plan-v2-2026-10-13.md §3)

阶段 C = 输出质量(P0,6-8h,4 子任务):
- **C1**: `_purify_smooth` prompt 收紧("只删不改/只重排不重写")
- **C2**: 切分统一(`chunking.py`)— 5 个 LLM 脚本全 import 此模块
- **C3**: fail-soft → fail-loud(`--strict` flag,生产环境开)— 阶段 A4 已部分实现
- **C4**: `_llm_vision.py` verbose status(整合到 safe_llm_call 的 on_status 回调)

**预估时间**:
- C1 prompt 收紧(2h)
- C2 chunking 统一(2h)
- C3 fail-loud(1h,A4 已部分完成,补 verify)
- C4 verbose status(1h)

**关键依赖**:
- C2 需要把 `_purify_smooth.split_by_h2` / `split_oversized_h2` 删掉,改 import 自 `chunking.py`
- C3 已由 A4 实现部分(`--strict` flag);可加 `verify_purify_fail_loud.py` 验证产物含 ERROR 标记
- C4 整合到现有 safe_llm_call 的 on_status 回调(只需在 5 个 LLM 脚本中传 on_status=lambda s: log(f"[verbose] {s}"))

---

## 7. 必读顺序(给下一会话)

1. **`handoff-2026-10-15-b-done.md`**(本文件,5 min)
2. **`optimization-plan-v2-2026-10-13.md` §3**(C 阶段详细,~5 min)
3. **`scripts/_purify_smooth.py`** 现有 C1 prompt 模板(改之前必读,~5 min)
4. **`scripts/chunking.py`** 已有公共接口(C2 集成基础)
5. **每完成一子任务** → 跑 `python -m pytest tests/ -v` + 对应 CLI `--help` 验证
6. **完成 C 全部** → 写 `handoff-2026-10-16-c-done.md`(接力 D 阶段)

**绝对不做**:
- 不重跑 ASR
- 不改 `references/asr_corrections.yaml`(只读)
- 不删 `references/` 下任何文件
- 不 commit `prompt-*` 接力文档
- 不动 `history/v3.8-optimized/`
- 不破坏 git 历史
- 临时文件 `/c/Temp/`

---

**Generated**: 2026-10-15, source: handoff-2026-10-14-a-done.md + B1 + B2 完成 + git push a95fce2
