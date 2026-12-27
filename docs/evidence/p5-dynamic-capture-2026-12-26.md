# P5 动态抓包（第一轮）· 2026-12-26

> 授权：用户在问卷中选择「授权动态抓包」（本机运行微信输入法客户端、发起一次录音笔总结、通过本机代理观察 HTTPS；只读观察、不修改客户端）。
> 本文件**只写实测结论**；未取得的部分明确标「未取得」，不编造端点或 prompt 原文。

## 1. 结论先行

- **已打通本地观察链路**：`sh.wetype.weixin.qq.com` / `wetype.weixin.qq.com` 经 hosts 临时指向 127.0.0.1 → 本地 TLS 中继（mitmproxy 根 CA 签发叶子证书）→ 转发真实上游（`101.91.29.17` / `101.226.95.60` :443）。
  - **客户端接受该证书**：渲染进程的 TLS 握手成功（未见证书固定导致的 TLS 失败）。
- **已抓到请求构造（部分）**：渲染进程启动阶段走的是**单条 WebSocket 隧道**，业务请求以二进制 WS 帧内嵌 HTTP 风格请求（`Kb-*` 头 + 二进制 body）发出。详见 §2–§3。
- **未取得**：AI「录音笔」动作本身的请求、**提示文案原文**、**分享图生成参数**。
  - 原因：本轮抓包窗口期主机进入锁屏（LogonUI 于 17:11:36 启动；`SendInput` 返回 0/ERROR_ACCESS_DENIED，`GetCursorPos` 拒绝访问），无法用自动化点击 WeType 的「AI 录音笔」入口触发总结动作。

## 2. 传输通道（实测）

| 项 | 实测值 |
|---|---|
| 目标主机（DNS 缓存） | `sh.wetype.weixin.qq.com` → `101.91.29.17`、`101.226.95.60` |
| 客户端握手 | `GET / HTTP/1.1`；`Upgrade: websocket`、`Connection: Upgrade`、`Sec-WebSocket-Protocol: wxws_pb`、`Sec-WebSocket-Version: 13`、`User-Agent: WebSocket++/0.8.1`；`Host: wetype.weixin.qq.com` |
| 上游应答 | `101 Switching Protocols` |
| 承载方式 | 之后全部为 WebSocket **二进制帧**；帧内为 HTTP 请求行 + `Kb-*` 头 + `Content-Type: application/octet-stream` 的二进制 body |

## 3. 帧内请求构造（渲染进程重启后捕获 8 帧请求 / 8 帧响应）

**请求行路径（本轮出现）**：`/oauth_pubkey_v2`、`/api_v2`（多条）、`/timestamp`。

**请求头名称（实测出现）**：

- `Kb-Uin`（设备/用户标识，值不抄录）
- `Kb-CmdId`、`Kb-SubCmdId`（业务命令号）
- `Kb-OsType`、`Kb-Version`（`3.0.4.40`）、`Kb-SystemVersion`（`Windows.10.0.26300.0`）、`Kb-PackageType`、`Use_DebugNet`
- `Kb-TimeStamp`、`Kb-BodyMd5`、`Kb-TraceId`、`Kb-TaskId`、`Kb-Scene`
- `Kb-Sign`（请求签名，hex；值不抄录）
- `Kb-SharedKeySuffix`、`Kb-DeviceCodeRestrictionV2`（部分请求）
- `Content-Length`、`Kb-CompressionType`、`Content-Type: application/octet-stream`、`Host: wetype.weixin.qq.com`

**响应头名称（实测出现）**：`Kb-TaskId`、`Kb-CompressionType`、`Kb-BodyMd5`、`Kb-TraceId`、`Kb-Sign`、`Kb-BackTimeCost`、`Content-Type: application/octet-stream`、`Cache-Control: no-cache, must-revalidate`、`Connection: keep-alive`。

> 说明：`Kb-Uin` / `Kb-Sign` / `Kb-TraceId` 等属会话/设备敏感值，仅保存在本机未跟踪的 `.tmp_probe/` 原始文件里，**没有写入本文件或仓库**。

## 4. 未取得 / 阻塞（未验证，不臆造）

- **提示文案原文**（服务端 prompt）：客户端只发送转写文本与参数，prompt 在服务端；本轮未触发总结动作 ⇒ 未取得。
- **分享图生成参数**：同上，未取得。
- 阻塞点：抓包窗口期主机锁屏（LogonUI 17:11:36 启动），无法注入鼠标/键盘事件点击 WeType「AI 录音笔」入口。

## 5. 工具与还原（均未入库，`.tmp_probe/`）

| 文件 | 作用 |
|---|---|
| `.tmp_probe/p5_tls_relay.py` | 本地 TLS 中继（127.0.0.1:443；叶子证书由 `~/.mitmproxy/mitmproxy-ca.pem` 签发；WS 透传原始字节落盘） |
| `.tmp_probe/p5_ws_parse.py` → `p5_ws_frames.txt` | 解析 WS 帧为可读摘要 |
| `.tmp_probe/p5_relay.jsonl`、`p5_relay_raw_c2s.bin`（5,961 B）、`p5_relay_raw_s2c.bin`（8,718 B） | 本轮原始采集（含敏感设备标识，仅本机） |
| `.tmp_probe/hosts.bak-p5-20261226` | hosts 备份（已还原） |

**已还原**：hosts 已恢复原样（`p5-capture-temp` 标记已消失）、`ipconfig /flushdns` 后 `sh.wetype.weixin.qq.com` 解析回真实 IP、443 中继已停、WeType 渲染进程已重启并直连真实服务器、系统代理保持原始状态（ProxyEnable=0）。

> ⚠️ 本轮试过「开系统代理 → mitmproxy」，但系统代理会把本机所有 WinINet 流量（含 MCode 自身）一起卷进抓包；已立即回退并删除当次日志。**后续只用 hosts + 本地中继（仅影响目标主机名）**。

## 6. 下一轮（解锁屏幕后即可继续）

1. 重新启用 hosts 映射 + 启动中继（脚本现成）；
2. 解锁屏幕后触发一次 WeType「AI 录音笔」总结（自动点击或请用户手动点击入口）；
3. 对比 `/api_v2` 的 `Kb-CmdId` / `Kb-SubCmdId` 变化与对应请求体，定位 recap 请求与参数；
4. 结束时同样恢复 hosts / DNS / 渲染进程。

## 7. 第二轮（解锁窗口 18:22–18:25）

- 18:22 解锁后重开 hosts + 本地中继，渲染进程确认经中继；再次抓到启动期 WS 帧（`.tmp_probe/p5_relay_raw_c2s.bin` 6,057 B / `p5_relay_raw_s2c.bin` 8,718 B，`p5_relay.jsonl` 8 条，构造同 §2–§3）。
- 用 Win32 鼠标注入（`SetCursorPos` + `mouse_event`）逐级进入 WeType 界面，实测 UI 结构：
  - 右键任务栏输入指示器 → `ConfigMenuWindow`（445×392）菜单项只有五项：**临时隐藏工具栏 / 自定义工具栏 / 设置 / 关于 / 帮助与反馈**（**没有直接的「AI 录音笔」入口**）。
  - 该菜单**约 1–2 秒自动关闭**（跨工具调用必失效）⇒ 右键、等窗口、点击「设置」必须写在同一个脚本里。
  - 点击「设置」打开 `wetype.flutter.setting`「设置」窗口（1498×1179），左侧栏：**输入 / 语音输入 / 常用语和剪贴板 / 外观 / 快捷键 / 跨设备 / 手机版 / 工具栏 / 升级和反馈**；默认页是「升级和反馈」。
  - 设置窗口同样**不跨调用存活**（下一个工具调用时已自行消失）⇒ 未能完成「点进语音输入页」的第二步。
- 主机在 **18:25:42 再次锁屏**（LogonUI 进程启动；18:25:44 安全事件 `4800` 锁屏；`GetCursorPos`/`SetCursorPos` 再次被拒），自动化再次被阻断。
- 已**再次还原**：hosts（无 `p5-capture-temp` 标记）、`ipconfig /flushdns`、443 停止监听、渲染进程重启并直连真实 IP；系统代理未改动（`ProxyEnable=0`）。
- 副作用：设置窗口消失后的一次点击落到了 MCode 侧栏，切换到了「FluxFile 162」会话视图（未发送任何消息）。
- 下一轮建议：解锁后把「右键→设置→点语音输入→点录音笔入口」写成一个**长驻脚本**（自身连续截图落盘、不跨工具调用），或先在 WeType 输入法**工具栏自定义**里找 AI 录音笔入口。

## 8. 第三轮（2026-12-26 18:52–19:11，解锁窗口内）——打通「录音笔 UI + 真实语音注入 + 全量加密流量」

### 8.1 关键进展（已验证，盘上可复核）
- **找到入口（用户提示 + 实测）**：WeType 状态栏（`wetype.statusbar.window`，rect `2311,1286,249×70`）**最右侧图标 = AI 录音笔**。
  该工具栏在**右键任务栏输入指示器弹出 `ConfigMenuWindow` 时可见**；右键后立刻点它（物理坐标约 `2532,1318`）即打开
  **录音笔窗口**：标题 `录音笔`、类名 `WeTypeVoiceSummaryNativeFull`。窗口底部提示快捷键 **`Ctrl+Win+A`**。
  （设置窗口路径仍可用但更慢：`设置` → `语音输入` 页，设置窗口约 30 秒空闲自动关闭。）
- **录音笔 UI 流程打通**：
  - 新建窗口主按钮「开始录音」（物理坐标约 `866,1164`；窗口在左栏态的「开始录音」按钮约 `376,386`）；
  - 录音中：左下计时 +「实时转写中...」+ 主区「AI 实时总结中...」；停止按钮约 `1504,1198`；
  - 停止后：有转写 → 左侧出现录音条目 + 主区先「AI 总结全文中...」再出结果；无有效语音 → 「录音未出现可整理的议题或结论」且不保存（左侧仍「暂无录音」）。
- **语音注入方案（已验证可行）**：
  - ToDesk Virtual Audio 的「扬声器/麦克风」**不是回环**（TTS 播放时采集 mean -91 dB）。
  - 改用真实 USB 声卡做**声学回环**：默认播放 = `扬声器 (USB Audio Device)`，默认录音 = `麦克风 (2- USB Audio Device)`，
    并在 WeType 设置→语音输入→麦克风显式选 `麦克风 (2- USB Audio Device)`。
  - 关键坑：该 USB 扬声器的系统音量为 **2%**（scalar 0.02），调到 100% 后 USB 麦克风采集到 TTS **max 0.0 dB**；之前 2% 时仅 -35.8 dB（偏弱，未必能被 VAD 识别）。
  - 切换默认设备/音量的脚本（均落盘在本机未跟踪 `.tmp_probe/`）：`p5_audio_dev.ps1`（IPolicyConfig）、`p5_vol.ps1`（IAudioEndpointVolume）。
- **必须重启 `wetype_server.exe` 才能抓全**：`wetype_server.exe` 持有到 `101.91.29.17:443` 的**直连持久连接**（按 IP，绕过 hosts），
  只重启 `wetype_renderer.exe` 不够；杀掉 server 后手动拉起（服务不会自动重启它），新进程按域名解析 → `127.0.0.1:443` → 进中继。
  （`wetype_renderer.exe` 被杀后同样不会自动重启，需要手动 `Start-Process`。）
- **已注入真实语音并成功转写**：用系统 TTS（Microsoft Huihui Desktop，`System.Speech`，经 USB 扬声器 +18 dB 放大播放）录 36.7 秒中文讲话，
  录音笔成功转写（左侧新条目「今天我们复盘低价引流计划… 12月26日 19:08」，底部「转写原文」显示中文内容）。
- **流量规模（已验证）**：本轮抓包原始件 `.tmp_probe/p5_relay_raw_c2s.bin` **162,127 B** / `p5_relay_raw_s2c.bin` **111,735 B**；
  `p5_relay.jsonl` **315 行**（含多段 `ws_tunnel` 与周期 `req/resp`）。
### 8.2 未取得 / 未验证
- **转写后的「AI 总结全文」本轮未产出**：转写成功、主区先显示「AI 总结全文中...」，随后停在「录音未出现可整理的议题或结论」（转写原文仍保留）。
  原因未定性（可能：转写文本只被识别到前两句 / 总结环节判定无议题 / 时长或停顿阈值）⇒ **下一棒可重试更长更连贯的讲话，或查看「原文」按钮**。
- **分享图生成（recap）请求未触发**：因无总结结果，未点「分享」。提示文案原文、分享图生成参数**仍未取得（不编造）**。
- **流量明细尚未离线解出**：本轮原始 WS 字节已含转写/总结期间全部中继流量，但 `.tmp_probe/p5_r3_parse.py` 的「按 jsonl 里 ws_tunnel 顺序切段」口径**不可靠**
  （多条隧道并发/交错写入同一 raw 文件，顺序与落盘不一一对应）⇒ 需要**给中继加「按连接 id 分文件 + 逐帧解码落盘」**再解析。
  已知可读特征（第一、二轮已见）：WS 帧内是 protobuf 风格 HTTP 信封（`POST /api_v2`、`Kb-CmdId 4814`、`Kb-SubCmdId 1/2/26` 等）；后续隧道帧可能为压缩/加密内容，需按帧记录而非整段。
### 8.3 本轮工具与证据（均在 `.tmp_probe/`，未入库）
| 文件 | 说明 |
|---|---|
| `p5_round3_env.py` / `p5_round3_restore.py` | 启停 hosts + 中继 + 重启渲染进程；还原并校验 |
| `p5_round3_live.ps1` | **命令驱动常驻 UI 驱动**（600 秒）：导航到语音输入页后轮询 `p5_r3_cmd.txt`（`click x y` / `rclick` / `wait` / `shot name` / `exit`），截图落盘 `r3_*.png` |
| `p5_click_shot.py` | 单次点击+截图工具 |
| `p5_audio_dev.ps1` / `p5_vol.ps1` | 枚举/切换默认音频端点（CoreAudio IPolicyConfig）、设端点音量 |
| `p5_r3_parse.py` / `p5_r3_frames_summary.txt` | WS 帧初步解析（切段口径待改进，见 8.2） |
| `r3_*.png`（约 20 张） | 各步界面截图（菜单/设置/语音输入页/麦克风下拉/录音中/停止后/总结后） |
| `tts_test_*.wav` / `tts_full*.wav` / `cap_loud*.wav` | TTS 与回环采集测试音频（非证据件，仅本机） |
### 8.4 工具坑（本轮新增）
- WeType 的 Flutter 窗口（`ConfigMenuWindow` / `wetype.flutter.setting`）**没有 UIA 子节点**（`Descendants` 数=0）⇒ 只能按截图坐标点。
- 设置窗口**约 30 秒空闲自动关闭**，且关闭后重开可能复用同一 hwnd；跨工具调用必失效 → 必须用长驻脚本/命令文件。
- 常驻驱动里写命令时：`click x y` 的坐标是**物理像素**（截图为 2560×1440，`SetCursorPos` 直接用同值）；不要用 Python DPI 虚化的 `GetWindowRect`。
- 任务栏输入指示器的 UIA Name 是「任务栏输入指示 单击右键查看微信输入法设置」，**不是**「输入指示」。
- PowerShell 中调用无参函数要用 `@(Func)`，不能写 `(Func())`。
- 后台 `Remove-Item` 被本地安全策略拦（需 `mavis-trash`）；测试文件直接覆盖命名带时间戳即可。
### 8.5 本轮后环境还原状态（已验证）
- hosts 无 `p5-capture-temp` 标记、443 无监听、DNS 已解析回外网 IPv6；系统代理未动（`ProxyEnable=0`）；
- 默认播放设备已还原为 `扬声器 (ToDesk Virtual Audio)`；USB 扬声器音量已还原为 0.02；WeType 麦克风设置已点回「自动检测」（截图 `r3_80_mic_restore.png`，建议目视复核）；
- 默认录音设备**仍为 `麦克风 (2- USB Audio Device)`**（原默认未确证，保持现状）；
- WeType 进程：`wetype_service` 4948 / `wetype_server` 9492 / `wetype_update` 16072 / `wetype_renderer` **101180**（已手动拉起）。
### 8.6 下一轮（最高优先）
1. 改进 `.tmp_probe/p5_tls_relay.py`：**每个连接单独文件 + 解码 WS 帧**（c2s 去 mask、拼接分片、记录 opcode/长度）并抓取之后重录一次；
2. 让录音笔**产出总结**（更长连续讲话、确认转写完整），再点「分享」抓 recap/分享图生成请求；
3. 从帧载荷中提取 `/api_v2` 的 `Kb-CmdId`/`Kb-SubCmdId`、请求体（转写文本上传、总结请求、提示词字段）——若 body 为 protobuf/压缩/加密，如实标注未解出部分。

---

## 9. 2026-12-26 20:24–20:35 第四轮（中继逐帧解码 + 分享页取证）

> 本轮全部为本机实测。原始采集在 `.tmp_probe/p5_r4/`（含 `Kb-Uin`/`Kb-Sign` 等敏感值，**不入库、不抄录**）。

### 9.1 中继改造（已验证）
- 新 `.tmp_probe/p5_tls_relay_r4.py`（旧 `p5_tls_relay.py` 保留未动）：按连接编号（`conn001`…）落盘 `p5_r4/connNNN_{c2s,s2c}.raw`、逐帧 `connNNN_{dir}.frames.jsonl`（fin/opcode/rsv1/masked/len）、重组消息 `connNNN_{dir}_msgMMM.bin`、事件索引 `p5_r4/index.jsonl`（`conn_open`/`http`/`ws_open`/`ws_msg`/`ws_close`）。支持去 mask、续帧（opcode 0x0）、控制帧、permessage-deflate 判定。
- 实测握手 `subprotocol: wxws_pb`、`deflate: false`（无压缩扩展）。20:24:53–20:31 共 **87 conn / 43 ws_open / 260 ws_msg**，全部连向 `wetype.weixin.qq.com:443`。
- 新 `.tmp_probe/p5_round4_env.py`：写 hosts、flushdns、起中继，并**同时重启 `wetype_server.exe` 与 `wetype_renderer.exe`**。

### 9.2 消息信封（外层已解出；payload 加密）
- c2s：顶层字段 5 为内层结构 → field1=`POST`、field3=`/api_v2`、field5=重复 header map（`Kb-CmdId`/`Kb-SubCmdId`/`Kb-TaskId`/`Kb-Scene`/`Kb-Sign`/`Kb-BodyMd5`/`Content-Length`/`Content-Type`/`HOST` 等）、field6=**body**。s2c 顶层字段 4 同构（field2 耗时、field5 body）。
- **body 为应用层密文**：实测 `md5(body) == Kb-BodyMd5`（`conn071_c2s_msg004` 的 336 B body = `23042EF5…`，与 header 一致），`Content-Type: application/octet-stream`、`Kb-CompressionType: 0`、高熵非 UTF-8 ⇒ **prompt、转写文本、总结文本都不可读**。
- 工具：`.tmp_probe/p5_r4_parse.py`（信封解析）、`p5_r4_summary.py`、`p5_r4_scan.jsonl`（260 条逐条 Cmd/Sub/clen）。

### 9.3 观察到的 `Kb-CmdId`/`Kb-SubCmdId`（外层）
| cmd/sub | 次数 | 最大 Content-Length | 备注 |
|---|---|---|---|
| 4814/1 | 84 | 7104 | 高频轮询型（20:25–20:30） |
| 4959/0 | 4 | 33520 | 大包上传（20:25:01/15/55、20:29:12） |
| 4814/34 | 22 | 176 | 高频小包 |
| 4814/36 | 2 | 560 | **创建分享**：20:26:23 一次；**20:29:57 点「复制链接」后 1 s 内**一次，随后剪贴板得到分享链接 |
| 4814/1、2、5、6、26、28、41、42、91；4329/2；4814/0 | 各 1–4 | 160–7680 | 语义未定（payload 加密，不猜测） |

### 9.4 界面与「总结」状态（本轮实测）
- 20:28 找到录音笔窗口（类 `WeTypeVoiceSummaryNativeFull`，标题「录音笔」，rect `99,219–1674,1356`，与第三轮 `150,240..1616,1340` 略有出入）。左侧列表有 **12月26日 19:08** 一条（即第三轮那条 36.7 s 讲话），主区**已带完整总结**（标签`运营复盘`/标题`低价引流计划搭建：三步落地与测试标准`），顶部按钮为 `继续录音 / 原文 / 分享`。
- 第三轮停在「录音未出现可整理的议题或结论」的那条转写，本轮重启进程后已带总结；20:25:01–20:26:23 间有 `4959/0` 大包上传与 `4814/1` 轮询 ⇒ **总结由云端生成（ASR+LLM 均在服务端），客户端只收发密文**，prompt 无法从流量取得（如实标注未取得）。
- 本轮实际未重录：按 (866,1164) 点「开始录音」时录音笔窗口被前台 MCode 遮挡，点击落到 MCode（无副作用）；已补 `SetForegroundWindow` 前置办法。TTS `tts_r4.wav`/`tts_r4_loud.wav`（5.49 MB，约 57 s）已生成未播放。
- 界面文案：「原文」页标题`转写原文`，右上`复制`，正文示例：「今天我们复盘低价引流计划的搭建：/ 第一步：…/ 整体顺序是：定位、选定方法、设置指标、执行复盘。」（短转写即可出总结）。

### 9.5 「分享」取证（已取得）
- 点 `分享`(1496,370) 弹菜单：`分享到微信`、`复制链接`。
- 点 `复制链接`(1416,536) → 剪贴板 `https://r.qq.com/wetype/voicerecorder?share_token=shr-…`（`.tmp_probe/share_page.html`，token 不抄录）。
- 分享页 SSR HTML：`__NUXT__` 含 `recapTitle`、`createTimeMs=1798283319491`(19:08:39)、`status:"complete"`、`coverUrl=download.z.weixin.qq.com/voicerecap/recap_html/e2/e1/<id>/v1001000/a663877a6a27020268.png`（512×512，已下 `.tmp_probe/share_cover.png`）。
- 正文 iframe：`/wetype/api/getVoiceRecorderFrame?share_token=…` → 完整 recap HTML（24,811 B，`.tmp_probe/share_frame.html`，纯文本 `share_frame_text.txt`）。
- **修正**：不存在单独的「分享图生成」客户端请求——分享图(url) 与分享正文都是 `4814/36` 创建分享后由服务端返回、页面直取。

### 9.6 分享内容结构（可借鉴的「总结+图示」schema）
按 `share_frame.html` class 统计（括号为行内文案）：
1. `eyebrow` 分类标签（运营复盘）
2. `title` 标题（低价引流计划搭建：三步落地与测试标准）
3. `lede` 一句话总述（本次复盘梳理了……完整流程：先……再……按……决定去留。）
4. `flow` + `flow-node`×4（`num` 01–04 / `name` 定位/选定方法/设置指标/执行复盘 / `desc`）+ `flow-arrow`：**四步流程图**
5. 编号分节 1/2/3 + `prep-grid`/`prep-item`（`tag` 事前 + 小标题 + 描述）
6. `param-grid`（k/v：每日消耗 5–10 元/天、测试周期 7 天、保留门槛 CTR≥3%）：**指标卡**
7. `decision`（`d-line` 计划上线 → `d-branch` keep：点击率≥3% 保留 / stop：点击率偏低直接关闭）：**判定分支图**
8. `insight`（这套打法的逻辑是：小额试错、数据说话——…）
9. `note` 收束句

### 9.7 环境还原（已验证）
hosts 无 `p5-capture-temp`；DNS 刷新；443 无监听；`ProxyEnable=0`；默认播放已还原 `扬声器 (ToDesk Virtual Audio)`；USB 扬声器音量 0.02；默认录音仍为 USB 麦克风（原默认未确证，保持现状，同 §8.5）；WeType 进程 `wetype_service 4948 / wetype_server 166104 / wetype_renderer 91212`（已手动拉起直连）。

### 9.8 本轮脚本/文件（全在 `.tmp_probe/`，未入库）
`p5_tls_relay_r4.py`、`p5_round4_env.py`、`p5_round4_restore.py`、`p5_r4_live.ps1`、`p5_r4_tts.ps1`、`p5_r4_orch.py`、`p5_r4_cmd.py`、`p5_r4_parse.py`、`p5_r4_summary.py`、`p5_r4_scan.jsonl`、`tts_r4_text.txt`/`tts_r4*.wav`、`r4_*.png`（6 张）、`share_page.html`、`share_cover.png`、`share_frame.html`、`share_frame_text.txt`。

### 9.9 对 long-doc-processor 的借鉴结论（不偏离目标）
1. **可借鉴的是输出 schema，而非 prompt**：录音笔总结=分类标签→标题→一句总述→流程图→编号分节（带 事前/事后 类标签）→指标卡→判定分支→洞察句→收束句；约 150 字短转写就产出完整结构化总结 ⇒ 质量瓶颈在**输出模板约束**。
2. 协议与模型调用全在云端密文通道（`wxws_pb` + `Kb-Sign`/密文 body），**prompt 原文不可得**。
3. 建议下一步（P7 稿，不改代码）：把 9.6 schema 写成 long-doc-processor 的总结模板 + 门禁（必须含流程图/指标卡/判定/洞察之一），再评效果。
4. 注：本文件中的「4814/36=创建分享」等语义是按点击时序对齐的**推定**，非解密所得。
