# prompt · 2026-12-12 接力

承接：`F:\soft\00selfmade\long-doc-processor\handoff-2026-12-12.md`（先完整读它，本 prompt 不重复细节）

## 基线
- 分支 `main`；技能**源仓库** `F:\soft\00selfmade\long-doc-processor`；技能**安装版** `E:\Users\Duanyi\.claude\skills\long-doc-processor`
- 本轮是**只读核查**，未提交、未改文件；下一轮才动文件

## 本轮只做这一件事
把安装版已有但源仓库没有的 v4.26/v4.27 回灌进源仓库 → 两边各提交一次 → 跑通验证。

## 交付顺序（详见 handoff §7）
1. 回灌 → 2. 源仓库 commit → 3. 安装版 commit → 4. 验证 → 5. README 对齐版本号

## 硬约束
- 回灌只复制单个文件，**保留源仓库独有的 6 个脚本**（见 handoff §7-1）
- 安装版提交只 `git add long-doc-processor/**`，**禁止 `git add -A`**（别带 jsterp-upload / relay-port 的在途改动）
- 不删任何文件、不整目录覆盖、不做换行符转换
- 路径引用一律用 E: 盘（`C:\Users\Duanyi\.claude` 是 junction）

## 必读
handoff §2（基线路径/HEAD）→ §3（改了什么）→ §7（必交付）→ §8（避坑）→ §9（必读顺序）
