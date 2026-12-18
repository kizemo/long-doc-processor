# long-doc-processor · 阶段 A 执行 handoff(2026-10-13)

> **承接自**: `handoff-2026-10-13-optimization.md`(4 维度 review + 优化方案制定)
> **本会话完成**: 优化计划 v2 + GitHub 仓库建立 + 跨项目 13 模式沉淀 + 本 handoff
> **下次会话任务**: **执行阶段 A 全部 6 子任务**(4 必做 + 2 推荐,~6-7h / 2 session)
> **基线 commit**: `e1218f08a90b2f19f289c9f3ed3ab6d38253493d` (GitHub: kizemo/long-doc-processor)

---

## 0. 一句话总结

阶段 A = **6 处让程序从"能跑"变成"扛造"的修补**:3 处加超时/防卡死、2 处加质量门、1 处日志不乱。**预估 6-7h,分 2 session 完成**。完成后 tests ≥ 330 PASSED。

---

## 1. 完整项目背景(必读链路)

| 文档 | 路径 | 用途 |
|---|---|---|
| **本 handoff** | `F:/soft/00selfmade/long-doc-processor/handoff-2026-10-13-phase-a.md` | **本文件**(阶段 A 完整执行指南) |
| 上一份 handoff | `F:/soft/00selfmade/long-doc-processor/handoff-2026-10-13-optimization.md` | 4 维度 review + 优化方案制定 |
| **优化方案 v2**(详细) | `F:/soft/00selfmade/long-doc-processor/optimization-plan-v2-2026-10-13.md` | **阶段 A+B 详细任务(必读)** |
| 优化方案 v1(总览) | `F:/soft/00selfmade/long-doc-processor/optimization-plan-2026-10-13.md` | 5 阶段 A/B/C/D/E 总览 |
| **跨项目报告** | `F:/soft/00selfmade/long-doc-processor/history/v3.8-optimized/resource-study-report-2026-10-13.md` | **13 条 M-XX 跨项目踩坑模式(必读)** |
| lessons 自跑记录 | `F:/soft/00selfmade/long-doc-processor/history/v3.8-optimized/lessons.md` | 25+ 条使用教训(参考) |
| SKILL.md v4.20 | `F:/soft/00selfmade/long-doc-processor/SKILL.md` | 主文档(~515 行) |
| 规约清单 | `F:/soft/00selfmade/long-doc-processor/references/规约清单.md` | 30 条规约单一真相源 |
| GitHub 仓库 | https://github.com/kizemo/long-doc-processor | 远程 mirror |
| **一句话 prompt** | `F:/soft/00selfmade/long-doc-processor/prompt-phase-a-next.md` | 新会话第一句话直接引用 |

---

## 2. 项目状态基线(2026-10-13)

```
scripts/                 39 个 .py
references/              21 个(.md + .yaml)
tests/                   19 个 test 文件
unit tests              282 个 PASSED in ~1.0s
git                      本地 init + 已 push main 到 GitHub
commit                   e1218f08a90b2f19f289c9f3ed3ab6d38253493d
branch                   main
remote                   https://github.com/kizemo/long-doc-processor.git
ANTHROPIC_API_KEY        未设置(LLM 调用 graceful fail,测试用 mock)
claude-real-video        在 PATH(transcribe_via_crv.py 可实测)
Python                   3.14.6 (MSYS2 bash)
pytest                   9.1.1
proxy                    http://127.0.0.1:7897 (git push 已验证)
```

---

## 3. 阶段 A 任务总览(优先级矩阵)

| ID | 任务 | 风险 | 收益 | 必做 | 估时 | 顺序 |
|---|---|---|---|---|---|---|
| **A1** | `safe_llm_call` 装饰器 | 低 | 🔴 消除 30K 卡死 | ✅ | 2h | 1st |
| **A2** | `utils.log` 线程安全 | 极低 | 🟠 消除 3 worker 乱行 | ✅ | 0.5h | 2nd |
| **A6** | 静默 `except` 修复 | 极低 | 🟠 异常可分类 | ✅ | 0.5h | 3rd |
| **A4** | `purify_v4_4` MAX_CHARS + fail-loud | 中 | 🔴 不再静默返回原文 | 推荐 | 1.5h | 4th |
| **A3** | `strip_*` 复用 chunking | 中 | 🟠 30K 输入不超 8K | 推荐 | 2h | 5th |
| **A5** | `transcribe_via_crv` fallback timeout | 低 | 🟠 消除 6h 挂死 | 推荐 | 1h | 6th |

**执行策略**:
- **Session 1**(~2h, 必做优先):A1 → A2 → A6
- **Session 2**(~2h, 推荐后续):A4 → A3 → A5
- 每完成一个子任务 → 跑 `python -m pytest tests/ -v` + 对应 CLI `--help` 验证

---

## 4. 子任务详细设计

### 4.1 A1. `safe_llm_call` 装饰器 ⭐ 必做

**位置**:`scripts/_llm_vision.py`(顶层函数,非方法)

**接口设计**(整合 M-01/M-02/M-12 经验):
```python
def safe_llm_call(
    prompt: str,
    *,
    model: str = "claude-sonnet-4-5",
    max_retries: int = 3,
    timeout: int = 120,
    backoff: float = 2.0,
    on_status: Callable[[str], None] | None = None,
    minimal_prompt: str | None = None,  # M-02 兜底
) -> tuple[str, str]:
    """统一 LLM 调用,带 timeout / retry / backoff / status 分流。

    Returns: (response_text, status)
    status ∈ {"ok", "empty", "timeout", "error", "rate_limited"}
    """
```

**5 种 status 分流逻辑**(M-02 经验):
| status | 处理路径 |
|---|---|
| `ok` | 返回 text |
| `empty` | 1 次重试 → 失败 fallback minimal_prompt |
| `timeout` | 重试 max_retries 次 → 最终 exit 2 |
| `error` | 1 次重试 → 失败 fallback minimal_prompt |
| `rate_limited` | 指数 backoff(`backoff * 2^attempt`) + 写 retry log |

**M-XX 规避要点**:
- **M-01**:SKILL_DIR 用 `Path(__file__).parent`,绝不硬编码 `/c/...`(Windows subprocess 转义变 `F:\c\...`)
- **M-02**:返回 status 而非 raise,调用方可 5 种分流;minimal_prompt 兜底
- **M-12**:`Path(input).resolve()` 绝对化(如调用方传文件)

**影响范围(5 个 LLM 脚本改 1-2 行 import + 替换调用)**:
- `_purify_smooth.py` 替换直接 `call_vision`
- `purify_v4_4_hierarchical.py` 替换
- `strip_lecturer_preamble.py` 替换
- `strip_role_persona.py` 替换
- `last_section_reprocess.py` 替换
- `transcribe_via_crv.py` failover 调用也用(若 LLM 部分)

**必加测试**:`tests/test_safe_llm_call.py`(30 个 mock)
- 5 个 status × 6 脚本 = 30 个
- + 5 edge case(超时 / 空 / minimal_prompt 兜底 / 无 API key / on_status 回调)

**验收**:
```bash
python -m pytest tests/test_safe_llm_call.py -v  # 期望 30/30 PASS
python scripts/_llm_vision.py --help              # 不破坏现有签名
```

---

### 4.2 A2. `utils.log` 线程安全 ⭐ 必做

**位置**:`scripts/utils.py:43-45`

**设计**(整合 M-04):
```python
import threading
import sys

_log_lock = threading.Lock()

def log(msg: str) -> None:
    """线程安全 log(stderr),Windows 兼容 UTF-8。"""
    ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    with _log_lock:
        print(f"[{ts}] {msg}", file=sys.stderr, flush=True)

def configure_stdout_utf8() -> None:
    """M-04:Windows terminal 默认 GBK,reconfigure 避免 UnicodeEncodeError。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
```

**调用约定**:所有脚本 `if __name__ == "__main__": configure_stdout_utf8()`(一次)
**影响范围**:全 39 脚本,0 API 变更,直接 import 即可

**必加测试**:`tests/test_utils_concurrent.py`(1 个并发 log 测试)
- 2 thread × 100 行,验证不交错

**验收**:
```bash
python -m pytest tests/test_utils_concurrent.py -v  # 期望 PASS
python -m pytest tests/ -v                          # 282 个原测试无回归
```

---

### 4.3 A3. `strip_*` 复用 chunking 模式

**位置**:
- 新建 `scripts/chunking.py`
- 改 `scripts/strip_lecturer_preamble.py` + `scripts/strip_role_persona.py`

**设计**:
- 抽 `chunking.py`:`split_by_h2(text) -> [(h2_title, content), ...]`(从 `_purify_smooth.split_by_h2` 抄)
- `strip_*` 主体重写:按 H2 chunking + 并发 LLM(safe_llm_call)
- CLI 签名不变(`<input> <output>`)
- `--max-chars` 默认 8000,超长 H2 按 H3 再切

**M-XX 规避**:
- **M-13**:直播录屏可加 `ffmpeg_extract_keyframes` 作为可选前置(SKILL.md gotcha 加条)

**测试改写**:`tests/test_strip_chunking.py`(现有 4 tests 改用 mock 验证 chunking + LLM 并发)

**验收**:
```bash
python scripts/strip_lecturer_preamble.py --help
python scripts/strip_role_persona.py --help
python -m pytest tests/test_strip_chunking.py -v  # 4+ tests PASS
```

---

### 4.4 A4. `purify_v4_4_hierarchical` MAX_CHARS 硬约束 + fail-loud

**位置**:`scripts/purify_v4_4_hierarchical.py`

**设计**(M-02 衍生):
- 加 `--max-chars` CLI 参数(默认 8000)
- 切分前 `assert single_block <= max_chars`,否则 raise(而非 retry)
- LLM 失败时**写 ERROR 标记到输出** + exit 2(而非静默返回原文)
- 新增 `--strict` flag,strict 模式 fail-loud,默认 fail-soft(向后兼容)

**影响**:`main()` 函数 + `purify_chunk` 内部

**M-XX 规避**:
- **M-02**:fail-loud(写 ERROR + exit 2)替代 fail-soft(静默返回原文)

**必加测试**:`tests/test_purify_max_chars.py`:
- 超 max_chars 输入 → raise
- LLM 失败 + `--strict` → 写 ERROR + exit 2
- LLM 失败 + 默认 → 静默 + 原文(fail-soft 兼容)

**验收**:
```bash
python scripts/purify_v4_4_hierarchical.py --help  # 期望显示 --max-chars / --strict
python -m pytest tests/test_purify_max_chars.py -v
```

---

### 4.5 A5. `transcribe_via_crv` fallback timeout + 路径校验

**位置**:`scripts/transcribe_via_crv.py` 的 `_fallback_to_faster_whisper`

**设计**(M-03/M-12 整合):
- `subprocess.run(..., timeout=7200)`(与主路径一致)
- 入口处 `Path(input_video).resolve()` 绝对化(M-12)
- 失败时 exit code 3(区分主路径失败 vs fallback 失败)
- crv-audio 路径断言:`assert output_dir.is_absolute()`,否则 raise(M-03 衍生)

**必加测试**:`tests/test_transcribe_timeout.py` mock subprocess 加 timeout 测试

**M-XX 规避**:
- **M-03**:crv-audio 路径断言 + fail-over 路径校验
- **M-12**:入口绝对化

**验收**:
```bash
python scripts/transcribe_via_crv.py --help
python -m pytest tests/test_transcribe_timeout.py -v
```

---

### 4.6 A6. 静默 `except` 修复 ⭐ 必做

**位置**:`markdown_to_docx.py:858-862` / `verify_all.py:358` 等 10+ 处

**发现方法**:
```bash
grep -rn 'except.*pass\|except.*continue' scripts/ | head -20
```

**设计**(M-02 衍生):
- 统一加 `log(...)` 记录异常类别
- 改为 `except Exception as e: log(f"<func>: {type(e).__name__}: {e}"); raise` 或 fallback
- SKILL.md "高优先级 gotchas" 加条:"禁止静默 except,必须 log 异常类别 + raise 或 fallback"

**影响**:`grep -rn 'except.*pass\|except.*continue' scripts/` 找全 10+ 处

**测试**:现有 282 tests 应无回归(纯 log 增)

**验收**:
```bash
grep -rn 'except.*pass\|except.*continue' scripts/  # 期望 0 处
python -m pytest tests/ -v  # 282+ tests PASS
```

---

## 5. 13 条跨项目踩坑模式总览(本阶段 A 必读)

| 模式 | 描述 | 关联子任务 |
|---|---|---|
| M-01 | `_wait_and_finalize.py:32` SKILL_DIR 路径 bug | **A1** |
| M-02 | LLM 500 / 1026 错误 | **A1, A4, A6** |
| M-03 | crv-audio 输出路径与 watcher 期望错位 | **A5** |
| M-04 | `_pipeline_all.py` f-string escape + GBK | **A2** |
| M-12 | crv-audio 必须绝对路径 | **A1, A5** |
| M-13 | scenedetect 直播录屏太慢 | **A3**, SKILL.md gotcha |

**完整报告**:`history/v3.8-optimized/resource-study-report-2026-10-13.md`(M-01~M-13 完整描述)

---

## 6. 必改 / 必加文件清单

### 必改(本任务)
```
scripts/_llm_vision.py              (A1) 顶层加 safe_llm_call
scripts/utils.py                    (A2) log 加 lock + configure_stdout_utf8
scripts/_purify_smooth.py           (A1) import + 替换 call_vision
scripts/purify_v4_4_hierarchical.py (A1 + A4) import + 替换 + MAX_CHARS + fail-loud
scripts/strip_lecturer_preamble.py  (A1 + A3) import + chunking 复用
scripts/strip_role_persona.py       (A1 + A3) import + chunking 复用
scripts/last_section_reprocess.py   (A1) import + 替换
scripts/transcribe_via_crv.py       (A1 + A5) failover + 路径校验
scripts/markdown_to_docx.py         (A6) 静默 except 修复
scripts/verify_all.py               (A6) 静默 except 修复
```

### 必加(本任务)
```
scripts/chunking.py                          (A3) split_by_h2 等
tests/test_safe_llm_call.py                  (A1) 30 mock tests
tests/test_utils_concurrent.py               (A2) 1 并发 log test
tests/test_strip_chunking.py                 (A3) 改写 4 tests
tests/test_purify_max_chars.py               (A4) 3 edge cases
tests/test_transcribe_timeout.py             (A5) 1 mock timeout test
```

### SKILL.md 必加 gotcha 条(A2 + A3)
```
- "禁止静默 except,必须 log 异常类别 + raise 或 fallback"(A6)
- "直播录屏 scenedetect 不适用,用 ffmpeg 等距抽帧"(M-13)
```

---

## 7. 验收清单(完成时跑)

```bash
# 1. 单元测试
cd F:/soft/00selfmade/long-doc-processor
python -m pytest tests/ -v
# 期望: ≥ 330 tests PASSED(原 282 + 新 30+ A1 + 新 1 A2 + 改写 4 A3 + 新 3 A4 + 新 1 A5)

# 2. CLI 签名检查
python scripts/_llm_vision.py --help              # 不破坏现有签名
python scripts/_purify_smooth.py --help            # 期望显示 --max-chars
python scripts/purify_v4_4_hierarchical.py --help  # 期望显示 --max-chars / --strict
python scripts/strip_lecturer_preamble.py --help   # 签名不变
python scripts/strip_role_persona.py --help        # 签名不变
python scripts/transcribe_via_crv.py --help        # 签名不变
python scripts/utils.py 2>&1 | head -5             # 配置加载 OK

# 3. 静默 except 扫描
grep -rn 'except.*pass\|except.*continue' scripts/
# 期望: 0 处

# 4. 端到端 sanity
python scripts/verify_all.py
python scripts/regression_test.py

# 5. Git 提交
git add -A
git diff --cached --stat
git commit -m "feat: 阶段 A 完成 - safe_llm_call + utils.log + 静默 except + MAX_CHARS + chunking + fallback timeout"
git push origin main
```

---

## 8. 环境与约束(CLAUDE.md 红线)

1. **0 删除**:全为新增 + Edit;任何删除走 `no-delete-gate.py` 二次确认
2. **临时文件**:`/c/Temp/`(MSYS2 风格)
3. **不动**:`.claude-mem` / `.claude-flow` / `.codex` / `.copilot` / `.config`
4. **每次改动后**:`python -m pytest tests/ <test_name>.py -v` + 对应 CLI `--help` 验证
5. **会话预算 ≤ 2h**,主动 /exit 或新开会话,绝不超时续命
6. **任务交接**:写 `handoff-<topic>-<date>.md` + `prompt-<topic>-next.md`
7. **不破坏 git 历史**:`git reset --hard` / `git clean -fd` / `git checkout --` 走二次确认
8. **GitHub 已同步**:每次完成 session 必 push(避免本地 + 远程漂移)

---

## 9. 风险与回滚

| 风险 | 等级 | 缓解 |
|---|---|---|
| A1 改 6 个 LLM 脚本,引入 import 错误 | 低 | 每个脚本改完立即 pytest + CLI 验证 |
| A2 改 utils.log,影响 39 脚本 | 极低 | 0 API 变更,282 tests 必跑无回归 |
| A3 重写 strip_* 主体 | 中 | 现有 4 tests 必跑 + 手动跑真 input 验证 |
| A4 fail-loud 影响默认行为 | 中 | 默认 fail-soft 向后兼容,strict 显式 opt-in |
| A5 fallback timeout 与主路径不一致 | 低 | exit code 3 区分(主路径 exit 2) |

**回滚**:
```bash
# 单文件回滚(最稳)
git checkout HEAD -- scripts/<file>.py

# 全量回滚(最狠)
git reset --hard e1218f08a90b2f19f289c9f3ed3ab6d38253493d
```

---

## 10. 时间预算与里程碑

| Session | 子任务 | 累积测试 | 预计耗时 |
|---|---|---|---|
| **Session 1** | A1 (2h) + A2 (0.5h) + A6 (0.5h) | 282 → 313 (+31) | ~3h(超 2h 预算则拆 A1 到 2 session) |
| **Session 2** | A4 (1.5h) + A3 (2h) + A5 (1h) | 313 → 330+ (+17) | ~4.5h(拆 A3 单独 1 session) |
| **Session 3(可选)** | 阶段 B(B1 3h + B2 1.5h) | 330+ → 380+ | ~4.5h |

**调整建议**:
- 实际可能 3 session(Session 1 拆 A1 后,Session 2 跑 A1 余 + A2/A6,Session 3 跑 A3/A4/A5)
- 不要赶进度,1 session < 2h,主动停

**里程碑**:
- [ ] A1 done(30 tests)
- [ ] A2 done(1 test)
- [ ] A6 done(扫描 0 处)
- [ ] A4 done(3 tests + --max-chars + --strict)
- [ ] A3 done(4 tests 重写)
- [ ] A5 done(1 test + 路径校验)
- [ ] 全套 pytest ≥ 330 PASS
- [ ] runtime 同步 OK(暂未做,阶段 D 引入一键入口时再做)
- [ ] git push 完成
- [ ] 写 `handoff-2026-10-14-a-done.md`(完成后)

---

## 11. 必读顺序(给下一会话)

1. **`handoff-2026-10-13-phase-a.md`**(本文件,5-10 min)
2. **`optimization-plan-v2-2026-10-13.md`** §0-2(优先级矩阵 + 阶段 A 详细,~5 min)
3. **`history/v3.8-optimized/resource-study-report-2026-10-13.md`** §2 + §3(M-01~M-13 摘要 + 与 A 任务映射,~5 min)
4. **`scripts/_llm_vision.py`** 现有接口(A1 改之前必读)
5. **`scripts/utils.py`** L1-50(A2 改之前必读)
6. **每完成一子任务** → 跑 `python -m pytest tests/ -v` + 对应 CLI `--help` 验证
7. **完成所有 A** → 写 `handoff-2026-10-14-a-done.md`(接力 B 阶段)

**绝对不做**:
- 不重跑 ASR(用现有 transcript 测试)
- 不改 `references/asr_corrections.yaml`(只读)
- 不删 `references/` 下任何文件
- 不 commit `prompt-next-session.md`(内部接力文档)
- 不动 `history/v3.8-optimized/{SKILL.md, evals/, references/, scripts/}`(旧版备份)

---

**Generated**: 2026-10-13, source: 优化方案 v2 + 跨项目报告 + handoff-2026-10-13-optimization.md
