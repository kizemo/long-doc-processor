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
