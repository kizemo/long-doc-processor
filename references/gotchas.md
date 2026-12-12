# 高价值失败模式

按 append-mostly 维护：发现新失败模式直接追加；不删除已记录项除非证明已不适用。

## 编码与 BOM

- PowerShell `Set-Content -Encoding UTF8` 等价于带 BOM UTF8，会导致 `re.sub(r'^# ', ...)` 不匹配。修复：用字节级 `WriteAllBytes` 或 `UTF8Encoding($false)`。
- Python 在 PowerShell 默认 GBK 输出，含 emoji 的 `print` 失败。修复：执行前 `$env:PYTHONIOENCODING='utf-8'`。

## 标题降级

- 禁止连续 `re.sub(r'^## ', '### ', ...)` 与 `re.sub(r'^# ', '## ', ...)`，会级联把刚降级的 H1 再降级一次。
- 修复：用占位符两步法：先 `###X` → `PLACEHOLDER_H3` → `## PLACEHOLDER_H3` → 回填 `### X`。**占位符绝对不能含 `#`**。

## 终端与跨平台

- 跨平台含中文 + 空格的路径，`shell_command` 调用 Python 偶尔会被解析成多个 token。修复：`cd "<源目录>"; python "脚本路径" "参数路径"`。
- `sed -i ''` 是 macOS 写法，在 Windows 上无效。统一使用 Python `re.sub` 完成相同工作。

## 保留率与信息量

- 净化后保留率 9–55% 不必然是错误；可能是大段广告/重复口头禅被删除。必须复核 5 类资产完整性，并填写 `## 统计` 区块。
- 重复口头禅 ≥ 3 遍为典型噪声，可整段删除。

## Word 输出（legacy）

- `markdown_to_docx.py` 不支持 H5：H5 标题以 `##### xxx` 形式残留为纯文本。若需要更深层级，扩展 converter 或保持原 H4 不变。
- `#####` 残留是 converter 硬上限信号，超出 H4 时必须扩展或调整降级策略。

## HTML 输出（v4.0+）

- `<img>` 必须含 `alt`；否则 verify_html.py 失败。
- 图片相对路径必须以 `img/` 开头且文件存在；缺失时 Phase 3 立即报错。
- 单文件 HTML 应内嵌 CSS，避免外部依赖；不得引用 CDN。
- **Markdown 输入头部的 YAML frontmatter**（`---\ntitle: ...\n---`）由 `markdown_to_html.py` 自动剥离；禁止出现在最终 HTML 中（`verify_html.py` #17b 检查 `<p>---</p>` 等伪段落）。
- **配图生成**：Claude / MiniMax-M3 会话内调用 **MiniMax-M3**（环境变量 `MINIMAX_IMAGE_GEN=1`），不依赖外部 image gen 服务；`.prompt.txt` 占位由主代理读取后生成图片。
- **配图视觉规范**（详见 `references/image-style.md`）：
  - 文字容器宽度 ≥ 文字宽度 × 1.2，长文本自动换行；
  - 深色背景必须配浅色文字（白色 / 浅灰），禁止深色文字配深色背景；
  - 文字与背景对比度 ≥ 4.5:1（WCAG AA）；
  - 字号：标题 ≥ 36px，正文 ≥ 24px。
- `scripts/generate_image.py` 默认自动注入视觉规范段到 prompt；禁用请加 `--no-style-suffix`。

## 子代理与弱 runtime

- Codex 多 agent 派发不可用时，主代理串行执行；不得跳过 `qa-gates.md` 验收。
- `multi_agent_v1__spawn_agent` 在 Codex 某些版本不可用，回退到主代理串行。

## frontmatter 与 description

- description 必须以 `Load when...` 开头；不写"This skill does..."。
- description 改动必须由 routing eval 支持，不能凭印象修改。

## 长段落统计口径与人工通读（v4.27 新增）

- **别用「空行切块、整体算长度」统计长段落**：一个 6 条的列表组会被算成 400 字的「长段落」，产出假阳性清单（2026-12-09 实际踩过：报「还有 11 个长段落」，按正确口径真实只有 1 处）。正确口径是**散文段 / 列表项 / 表格行 三分分别统计** —— 用 `scripts/check_long_paragraphs.py`。
- **机器守恒 ≠ 人读得通**：LLM 精炼的六重守恒只保证「东西没丢」，压缩过度会产生「守恒但读着别扭」的句子（指代悬空 / 成分残缺 / 并列项残缺 / 因果链断裂 / 半句）。这类问题机器判不了，**必须人工通读**（口径见 `references/refine-stage.md` §8）。
- **别把行业口语当缺陷**：通读报告要分「真缺陷（读者会卡住/误解）」与「可选润色（措辞偏好）」两层，混在一起报告就不可信。

## 浏览器交互验收（v4.27 新增）

- **Edge headless 对含中文的 `file://` URL / 输出路径会静默失败**：`Page load failed: net::ERR_FILE_NOT_FOUND`，且**不产出任何文件、退出码仍是 0**。修法：先把 HTML 复制到**纯 ASCII 的系统临时目录**再渲染，产物拷回项目 `tmp/`。
- **平滑滚动不能用固定 sleep 断言**：页面开了 `scroll-behavior: smooth` 后，点了锚点动画还没走完，固定 sleep 会**假失败**。修法：轮询 `window.scrollY` 直到稳定。
- **复位滚动会吞掉后续点击**：开了 `scroll-behavior: smooth` 后，测试用的 `scrollTo(0,0)` 本身也是平滑动画；动画未结束时 click 锚点会被吞掉（表现：点了没反应、`scrollY` 停在 0）。修法：复位用 `window.scrollTo({top:0, behavior:'instant'})` 显式覆盖 CSS，再点。
- **只查静态断链 ≠ 锚点能用**：静态检查只证明「锚点 id 存在」，证明不了「点得动、跳得准」。必须做真实浏览器点击验收（`scripts/edge_interactive_check.mjs`，Edge + CDP）。
- **本机 Python 没有 websocket 库**：交互式浏览器验收脚本用 **Node** 写（Node ≥22 自带全局 `WebSocket`，无需 npm 依赖）。