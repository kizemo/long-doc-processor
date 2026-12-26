# 取证 · 微信输入法客户端可分析载体清单（P0-2 / P0-3）

> 客户端：`C:\Program Files\Tencent\WeType\3.0.4.40\` + `WetypeCore_3.0.4.40\`
> 本轮**只读**：不安装、不运行、不修改客户端，未注册任何 MCP。

## 1. 结论先行

- **客户端是 Flutter 桌面应用，不是 Electron/WebView 应用** ⇒
  **不存在 `app.asar` / JS bundle / 资源包** ⇒ 计划 P0-3 指定的
  `rea` CLI `analyze_javascript_application` **不适用**，**不需要注册 REA MCP**
  （授权点「注册 REA MCP」因此**未被触发**）。
- 业务逻辑在 **`app.so`（Dart AOT 快照）** 里，可用**字符串/符号提取**定位模块；
  本轮已用它定位到 `voice` 模块与「AI 录音笔」相关的中文文案与 Dart 符号。
- **关键发现：recap 的排版渲染在服务端，不在客户端。**
  客户端文案明确写着「转成一张排版后的图片…」「图片正在生成中...」「图片生成失败」
  ⇒ recap 图元 HTML 由**服务端生成**，客户端只负责发起与展示。
  **这解释了为什么 4 份样本是「服务端渲染的自包含 HTML/CSS」**，也意味着
  **客户端里挖不到 recap 版式模板**（版式真相只在样本 HTML 与服务端 prompt 里）。

## 2. 载体清单（按可分析性排序）

| 路径 | 大小 | 类型 | 可分析性 |
|---|---|---|---|
| `C:\Program Files\Tencent\WeType\3.0.4.40\flutter_datas\business_data\app.so` | 13.7 MB | Dart AOT 快照 | **最高**：含全部 Dart 业务逻辑（voice/recorder），可提取符号与文案 |
| `C:\Program Files\Tencent\WeType\3.0.4.40\flutter_datas\business_data\flutter_assets\` | 含 assets/modules/voice | Flutter 资源 | 中：图标与静态资源；**未见 recap 模板** |
| `C:\Program Files\Tencent\WeType\3.0.4.40\wetype_renderer.exe` | 9.65 MB | 渲染进程 EXE | 中：可 strings，但逻辑主体在 app.so |
| `C:\Program Files\Tencent\WeType\3.0.4.40\wetype_server.exe` | 7.53 MB | 常驻服务 EXE | 中：可能含 IPC/HTTP 端点 |
| `C:\Program Files\Tencent\WeType\3.0.4.40\voice_engine\vad\*.bin` | 83 KB + 3 KB | VAD 模型 | 低：语音活动检测（纯模型，无业务逻辑） |
| `C:\Program Files\Tencent\WeType\3.0.4.40\BuildIn\*.bin` | 1 MB–50 MB | IME 模型/词典/声学 | 低：输入法模型（stt.bin 为语音转写模型），与 recap 版式无关 |
| `C:\Program Files\Tencent\WeType\WetypeCore_3.0.4.40\x64\wetype_tip_core.dll` | 5.36 MB | TIP 内核 DLL | 低：输入法核心 |
| `C:\Program Files\Tencent\WeType\3.0.4.40\record_windows_plugin.dll` | 0.36 MB | Flutter 插件（录制） | 中：录音采集插件 |
| `C:\Program Files\Tencent\WeType\3.0.4.40\webview_windows_plugin.dll` | 0.80 MB | Flutter 插件（WebView） | 中：可能承载 recap 展示页 |
| `C:\Program Files\Tencent\WeType\3.0.4.40\flutter_windows.dll` | 17.16 MB | Flutter 引擎 | 低：官方引擎 |

## 3. app.so 提取到的「AI 录音笔」证据

### 3.1 中文文案（命中 56 条，节选）

- `AI 录音笔` → 上下文：「AI 录音笔」
- `转成一张排版后的图片` → 上下文：「转成一张排版后的图片...」
- `图片正在生成中` → 上下文：「图片正在生成中...」
- `图片生成失败` → 上下文：「图片生成失败」
- `输入想要润色和排版的内容` → 上下文：「输入想要润色和排版的内容...」
- `文字整理中` → 上下文：「文字整理中...」
- `已自动开启文字整理` → 上下文：「已自动开启文字整理」
- `按下可开始实时转写并生成总结` → 上下文：「按下可开始实时转写并生成总结」
- `可直接使用保存的文字和图片` → 上下文：「可直接使用保存的文字和图片」
- `关联设备之间可同步历史录音总结` → 上下文：「关联设备之间可同步历史录音总结」
- `跨设备发送图片` → 上下文：「跨设备发送图片」
- `混合后送入语音识别` → 上下文：「混合后送入语音识别」
- `保存语音 PCM 文件` → 上下文：「保存语音 PCM 文件」
- `语音智能整理` → 上下文：「语音智能整理」
- `录音笔模式` → 上下文：「录音笔模式」
- `录音笔更新后体验弹窗` → 上下文：「录音笔更新后体验弹窗」

**读法**：

- 「输入想要润色和排版的内容…」+「转成一张排版后的图片…」+「图片正在生成中...」+「图片生成失败」
  ⇒ **recap 图元/图片由服务端生成**，客户端只发请求、等结果、显示。
- 「已自动开启文字整理」「语音智能整理」「混合后送入语音识别」⇒ 客户端侧只做**采集 + 送识别**。
- 「关联设备之间可同步历史录音总结」「跨设备发送图片」⇒ 产物是**可分享的图片**（不是 HTML 页面）。

### 3.2 Dart 符号（voice / recorder / summary）

| 符号 | 含义 |
|---|---|
| `updateVoiceSmartSummary` | 语音智能总结的写入口（**最可能的 recap 请求构造点**） |
| `_buildVoiceSummaryRecordingTip` | 「录音笔」提示气泡的文案构造 |
| `onShowVoiceSummaryRecordingTip` | 录音笔提示的展示触发 |
| `preserveVoiceSummarySuppression` | 总结抑制状态保持（避免重复触发） |
| `updateVoiceSmartTextPolish` | 文字润色写入口 |
| `PictureRecorder::endRecording` | 原生录制结束（截图/封面图） |
| `_NativePictureRecorder` | 原生图片录制器（生成封面图） |
| `clearVoiceRecognitionRecords` | 清空语音识别记录 |
| `launchActiveVoiceInput` | 启动语音输入 |
| `voicePanelGeometryChanged` | 语音面板几何变化 |
| `reportVoiceStartupUiShown` | 启动 UI 上报 |

- 全部位于 `package:my_desktop_app/modules/voice/...` 命名空间 ⇒ recorder 业务在 `modules/voice` 下。
- **本轮未在 app.so 中定位到明确的「recap HTML 渲染」服务端点**：路径候选里绝大多数是 Dart 包路径
  （噪声），真实 HTTP 端点需下一步按「域名 + /api/ 形态」再筛（**未验证**，不臆造）。

## 4. 与计划阶段的对应

| 计划任务 | 状态 | 结论 |
|---|---|---|
| P0-2 载体清单 | ✅ 完成 | 见第 2 节；最高价值载体是 `app.so` |
| P0-3 `rea` CLI `analyze_javascript_application` | ⛔ **不适用** | 无 JS/asar；客户端是 Flutter AOT |
| 「注册 REA MCP」授权点 | **未触发** | 无需注册（Q10=C 的「先 CLI 探路」已足够） |
| P5 客户端流程逆向 | **前置结论已定** | recap 渲染在**服务端**；客户端侧可挖的是「请求构造 + 提示文案 + 分享图生成」，
  而**不是** recap 版式模板。P5 的目标要从「挖版式」改成「挖请求构造与提示词」 |
| P6 喂音频黑盒实验 | 仍需单独授权 | 本轮未触碰 |

## 5. 复现命令

```powershell
# 载体扫描（只读）
Get-ChildItem 'C:\Program Files\Tencent\WeType' -Recurse -File |
  Sort-Object Length -Descending | Select-Object -First 40

# app.so 字符串提取（本轮已做，产物在 docs/evidence/_appso_extract.txt）
python scripts\_appso_extract.py
```

## 6. P5 静态探针第二轮（2026-12-26）

> 授权范围：只读静态分析，不运行客户端、不抓包（动态抓包需单独确认）。

1. **`_appso_extract.txt`（78,857 行）全量检索**：
   - `/cgi-bin`：0 命中；`*.qq.com` 明文域名仅 2 条（`dashboard.oss.weread.woa.com`、`download.z.weixin.qq.com`，均非录音笔接口）；另有文章页 CDN `wxkeyboardcms-1258476243.file.myqcloud.com`。
   - Dart 符号新增证据：`get:voiceRecap`（与 `voiceSmartSummary` 分开的读取属性）、`get:voiceSmartSummary` / `setVoiceSmartSummary` / `updateVoiceSmartSummary`、`voice_smart_summary`、`voice_summary`、`voice_summary_available`。
   - 功能开关文案：「语音输入记录的采集依赖此开关」「语音采集增强」「请确认已更新原生程序且当前系统支持录音笔」。
   - 「转成一张排版后的图片…」「输入想要润色和排版的内容…」「图片正在生成中…」「图片生成失败」四句在中文常量池相邻（第 3136 / 3171 / 3172 行附近），印证图片由服务端生成、客户端只发起与展示。
2. **原生 EXE 与资源**：
   - `wetype_renderer.exe` 含动作/埋点 id `wt_pc_app_action_open_recording_summary` / `wt_pc_app_action_close_recording_summary`。
   - `wetype_server.exe`（C++）的 `Network` / `Report` 模块走 IPC 转发，字符串里**未见** recap 专用 URL。
   - `flutter_assets` 下 JSON/YAML/TXT/XML **0 命中** summary/recap/smart。
3. **结论与边界（已验证 vs 未验证）**：
   - 已验证：recap 渲染在服务端；客户端有独立的 `voiceRecap` 读取属性；常量池无明文 HTTP 端点/请求体。
   - 未验证：**请求构造（URL/头/body）、提示文案原文、分享图生成参数** — 静态字符串无法还原，需**动态抓包**（运行客户端 → 发起一次录音笔总结 → 代理观察 HTTPS）或继续按 Dart AOT 符号交叉定位。本步未执行动态抓包，也未据此编造任何端点。

## 7. P5 动态抓包（第一轮 · 2026-12-26）

> 授权：用户选择「授权动态抓包」。完整结论见 `docs/evidence/p5-dynamic-capture-2026-12-26.md`。

- **已打通链路**：hosts（临时）+ 本地 TLS 中继（mitmproxy 根 CA 签发叶子证书）成功解密渲染进程流量，**客户端接受该证书（未见证书固定）**；已还原 hosts/DNS/进程。
- **已抓到（请求构造）**：外发走 WebSocket 隧道（`GET /`、`Upgrade: websocket`、`Sec-WebSocket-Protocol: wxws_pb`、`User-Agent: WebSocket++/0.8.1`，上游 `101 Switching Protocols`，目标主机 `sh.wetype.weixin.qq.com`）；业务请求以二进制 WS 帧内嵌 HTTP 风格请求：路径出现 `/oauth_pubkey_v2`、`/api_v2`、`/timestamp`；请求头含 `Kb-Uin`、`Kb-CmdId`、`Kb-SubCmdId`、`Kb-OsType`、`Kb-Version`、`Kb-SystemVersion`、`Kb-PackageType`、`Use_DebugNet`、`Kb-TimeStamp`、`Kb-BodyMd5`、`Kb-TraceId`、`Kb-TaskId`、`Kb-Scene`、`Kb-Sign`、`Content-Type: application/octet-stream`；响应头含 `Kb-BodyMd5`、`Kb-TraceId`、`Kb-Sign`、`Kb-BackTimeCost` 等。
- **未取得（未编造）**：AI 录音笔动作请求、提示文案原文、分享图生成参数。原因：抓包时主机锁屏（LogonUI 17:11:36 启动，SendInput/GetCursorPos 被拒），无法注入输入点击 WeType 入口。
- **下一步**：解锁屏幕后重开 hosts+中继并触发一次「AI 录音笔」总结，对比 `/api_v2` 的 `Kb-CmdId`/`Kb-SubCmdId` 定位 recap 请求。

