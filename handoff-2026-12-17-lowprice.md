# handoff · 低价引流.mp4 深入处理（2026-12-17 · 已收官）

> 状态：**全流程已跑通并通过全部门禁**，交付物在 `G:\study\阿伟低价引流\output\`
> 任务台账：`G:\study\阿伟低价引流\task.md`（决策 + 进度表）
> 承接：`prompt-2026-12-17-lowprice-next.md`

---

## 1. 任务与已定决策

**源**：`G:\study\阿伟低价引流\低价引流.mp4` — 2h12m46s / 4.08GB / 2232×1326@15fps
**同目录配套素材**（用户选择**不合并**）：`阿伟 1216 课件完结.pdf`、`思维导图.jpg`、`思维导图笔记.emmx`

| 项 | 决策（AskUserQuestion 已确认） |
|---|---|
| ASR 模型 | **large-v3 GPU**（最高精度） |
| 输出目录 | **③ output 子目录** → `G:\study\阿伟低价引流\output\` |
| OUTPUT_STEM | `低价引流` |
| 素材范围 | 仅视频（不合并 PDF/emmx/jpg） |
| 截图 Phase 1.8 | **不跑** |
| 产物形态 | **长文 + recap 双产物** |

**交付物（已生成）**：
- `output\低价引流_cleaned.md`（72,531 B · 插图后全文）
- `output\低价引流_final.html`（83,325 B · 长文）
- `output\低价引流_recap.html`（36,480 B · recap）

---

## 2. 环境事实（全部已实测，勿重复试错）

### 2.1 HF 缓存陷阱（**阻塞级，最容易再踩**）
HF 活动缓存 = `D:\Users\Duanyi\.claude\Cache\huggingface` → 其中 `Systran/faster-whisper-large-v3`
快照**不完整**（缺 model.bin 等 5 个文件），离线加载直接抛 `IncompleteSnapshotError`。
**完整模型在** `C:\Users\Duanyi\.cache\huggingface`（model.bin = 3,087,284,237 B 齐全）。

⇒ **所有 faster-whisper 调用必须带** `HF_HOME=C:/Users/Duanyi/.cache/huggingface`。

### 2.2 LLM 后端（`llm_env.py --check` 是 FAIL，但实际有可用路径）
可用路径 = **本会话环境变量**：
- `ANTHROPIC_BASE_URL=https://api.minimaxi.com/anthropic`
- `ANTHROPIC_AUTH_TOKEN=…` ⇒ 需映射成 `ANTHROPIC_API_KEY`

| 模型 | thinking | 结论 |
|---|---|---|
| `MiniMax-M3` | 无（content[0] 就是 TextBlock） | ✅ **LLM 步骤统一用这个** |
| `MiniMax-M3.1-Flash` | **强制 adaptive thinking** | ❌ `msg.content[0].text` 抛 AttributeError |

skill 原生 `call_vision` 的 `max_tokens=4096` 偏紧且 `stop_reason=max_tokens` **静默截断**
⇒ 已由 `tmp/_llm_step.py` 补丁解决（拼接所有 TextBlock / max_tokens=16000 / 截断检测 / 重试）。

### 2.3 ffmpeg / ffprobe / GPU
- `C:\Python314\Scripts\ffprobe.exe` = **坏壳子**（缺 avutil-58.dll）
- PATH 上的 `ffmpeg` **可用**；另有 `C:\Python314\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe`
- RTX 3090 24GB → faster-whisper CUDA float16 正常

---

## 3. 项目级脚本（都在 `G:\study\阿伟低价引流\tmp\`，**不要重写**）

| 脚本 | 作用 | 本轮新增/修复 |
|---|---|---|
| `_extract_audio.py` | 抽 16kHz 单声道音轨（243MB wav） | — |
| `_llm_step.py` | **LLM 启动器**：给 `call_vision` 打补丁再 `runpy` 跑目标脚本 | — |
| `_llm_stage.py` | `semantic`（Phase 1.7）+ `summary`（总结章） | — |
| `_polish.py` | 拆 >120 字长散文段 + 清课堂框架词 + **标题重编号** + 注入 frontmatter | **修编号正则回溯缺陷**（见 §5） |
| `_restructure_plan.py` | 按源文档章序建 chapters + LLM 分组 + apply-plan + **最终重编号** | **新增最终重编号** |
| `_longfigs_gen.py` | 长文图元 spec（6 类型轮转） | — |
| `_render_figs.py` | 按标题锚点插入图元（绕开 `render_figures.build_output` 死循环） | **新增溯源句单行化**（见 §5） |
| `_recap_gen.py` | 两段式生成 `recap.md` + `recap_spec.json` | — |
| `_driver.py` | 一键驱动全流程（20 步，幂等，每步落 `tmp\logs\NN_*.log`） | 11b polish 步 |

### 关键调用姿势
```bash
# LLM 脚本必须走 _llm_step.py（否则 call_vision 会因 thinking block 炸）
python tmp/_llm_step.py <skill脚本> <args...>
# 全流程（幂等，可单步）
cd "G:/study/阿伟低价引流/tmp" && python _driver.py 11 12 13 14 15 16 17 18 19 20
```

---

## 4. 验收结果（全部实测，见 `tmp\logs\`）

| 门禁 | 结果 |
|---|---|
| `verify_all.py` | ✅ 17/17 规则全过（NO_COURSE_LEXICON / NO_HALF_WIDTH_PUNCT / H3 预算 / LLM_STEPS_EXECUTED…） |
| `verify_html.py` | ✅ 25/25（PASS[25] 无转义 SVG，real `<svg>` count=3） |
| `check_long_paragraphs.py` | ✅ 散文段 0 / 列表项 0 / 表格行 0 超 120 |
| `check_html_anchors.py` | ✅ 14 锚点 0 断链（H1=1 H2=13 H3=11 H4=57 / 表格 6） |
| `check_visual_diversity.py` | ✅ V1–V5 全过（长文 6 图 6 类型） |
| `check_recap.py` | ✅ R1–R8 全过（kicker=1 H1=1 lede=1 PART=5 module=13；3 图 3 类型；零脚本） |
| `regression_test.py` | ✅ 1 pass 0 fail |

产物规模：长文 13 H2 / 11 H3 / 57 H4 / 6 图 / 6 表；recap 5 PART / 13 module / 3 图。

---

## 5. 本轮修掉的 3 个真实缺陷（都是门禁抓不到 / 抓得晚的）

1. **标题双编号（40+ 处）** —— `_polish.py` 的编号正则 `\d+(?:\.\d+)*\s*[.．、:：]\s*`
   在匹配 "2.1 AI 页面操作点击" 时**回溯**成 "2" + "." ⇒ 标题残留 "1 AI 页面操作点击"
   ⇒ 目录变成「2.1 1 页面点击自动化的适用范围」。修法：拆成两条互斥规则
   （多级号+空白 / 整数+分隔符+空白），并加"最终重编号"（restructure 后按文档顺序重排，
   顺带修掉「1.2.3 后跟 1.1.3」的乱序）。**`verify_all` 对此不判红 ⇒ 门禁盲区**。
2. **图元溯源句跨行 ⇒ SVG 被转义** —— `data-visual-source` 若是多行，`html.escape` 不转义换行
   ⇒ `<figure>` 标签断成多行 ⇒ `markdown_to_html.collect_raw_block` 遇标签内空行即放弃透传
   ⇒ 整个图块被 HTML 转义（`verify_html` 第 25 项判红）。修法：`_render_figs.py` 插入前把
   溯源句取**最长单行**（仍是源文逐字子串 ⇒ V2 溯源守恒不破）。
3. **restructure 章序错位 + 23 条条目丢失** —— 源文档 H2 编号每场重启 ⇒ `--plan-out` 用编号当文件名
   ⇒ 同号文件互相覆盖。根因修复 = `_polish.py` 重编号（见 §5.1）+ plan 数组按**文档章序**对齐
   （空章占位 `groups:[]`）。

---

## 6. 避坑清单（全部实测踩过）

1. **HF_HOME 必须显式指定**（§2.1）；**不要跑 crv**（`estimate_asr_peak_mb` ≈11036MB > 预算 6144 ⇒ exit 4）。
2. **LLM 步骤用 `MiniMax-M3`**，不要用 `MiniMax-M3.1-Flash`（强制 thinking ⇒ 必炸）。
3. **LLM 脚本必须走 `_llm_step.py`**。
4. `validate_terms.py` / `references/prompts/semantic-pass-prompt.md` / `scripts/run_semantic_pass.py`
   **在本机/本技能不存在** ⇒ 用 `post_pass_terms.py --file`（先 `--dry-run`）、从
   `references/phase-1.7-semantic-pass.md` 现场抽 prompt、`_llm_stage.py semantic` 兜底。
5. **禁 `rm`**（用户全局红线 A）⇒ 旧产物一律 `mv` 到 `tmp/_superseded/<批次>/`。
6. `render_figures.build_output()` 的 `_block_end()` 对标题行不前进 ⇒ **死循环** ⇒ 只用
   `tmp/_render_figs.py`（按标题锚点插入）；`--replace` 会吃掉标题行 ⇒ **只用插入模式**；
   `anchor` 必须是纯标题文本。
7. 长文渲染命令**不得**带 `--recap`；recap 与长文门禁互不干涉（recap 不能套 refine 六重守恒）。
8. 成品零课堂框架词（标题同样适用）；**frontmatter 值里不能有半角点**（`.mp4` ⇒ NO-HALF-WIDTH-PUNCT 判红）。
9. 交付目录只放交付物；中间件一律进 `tmp/`。

---

## 7. Git 状态

- 本次**未改任何 skill 仓库文件**（补丁全在 TMP 的项目级脚本里）⇒ 四部署点无需同步。
- `F:\soft\00selfmade\long-doc-processor` 仓库：新增本 handoff 与
  `prompt-2026-12-17-lowprice-next.md` 两个未跟踪文件，**未 commit**（提交与否由用户决定）。
- `G:\study\阿伟低价引流\` 不在 git 仓库内。

---

## 8. 下一步（可选，非阻塞）

1. 本次实战暴露 2 个**技能门禁盲区**（§5.1 双编号、`verify_all` 不查标题编号形态），
   可作为 v4.32 候选：给 `verify_all` 加一条「标题编号形态」规则 + 把编号剥离写进
   `restructure_outline`/`polish` 的公共工具。
2. `render_figures.esc()` 不转义换行是 skill 侧的真缺陷（跨行溯源句 ⇒ SVG 转义），
   可提为 skill 修复：属性值里的换行应转成 `&#10;`。
3. 图形表达力路线：矢量图元（8 族）已在真实项目跑通，可作 v4.32 样本。
