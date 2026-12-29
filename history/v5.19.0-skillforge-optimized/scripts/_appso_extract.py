#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P0-2/P0-3 客户端载体深挖：从 WeType Flutter AOT (app.so) 提取
1) HTTP API 路径 / 端点
2) UTF-16LE 中文字符串（录音笔/摘要/分段/配图相关）
3) VoiceSummary / recorder / recap 相关标识符
4) 大小写不敏感的 schema 名、JSON 键名
只读，不运行客户端。
"""
import re
import os
import collections

APP = r"C:\Program Files\Tencent\WeType\3.0.4.40\flutter_datas\business_data\app.so"
OUTDIR = r"F:\soft\00selfmade\long-doc-processor\docs\evidence"
os.makedirs(OUTDIR, exist_ok=True)

b = open(APP, "rb").read()

# ---------- 1. ASCII 字符串全集 ----------
ascii_strings = [m.group().decode("ascii", "replace")
                 for m in re.finditer(rb"[ -~]{6,200}", b)]
seen = set()
ascii_uniq = []
for s in ascii_strings:
    if s not in seen:
        seen.add(s)
        ascii_uniq.append(s)

# ---------- 2. UTF-16LE 中文字符串 ----------
utf16_cn = []
for m in re.finditer(rb"(?:[\x20-\x7e]\x00|[\x00-\xff][\x4e-\x9f]){4,300}", b):
    try:
        s = m.group().decode("utf-16-le", "ignore")
    except Exception:
        continue
    cn = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")
    if cn >= 3:
        utf16_cn.append(s)

# ---------- 3. 主题过滤 ----------
TOPIC = re.compile(
    r"(recorder|recording|recap|summary|summariz|transcri|transcript|segment|"
    r"voice|audio|meeting|memo|note|podcast|diagram|figure|chart|image|"
    r"prompt|template|polish|refine)", re.I)
CN_TOPIC = re.compile(
    "录音|转写|分段|摘要|总结|提炼|要点|图示|配图|图片|图表|备注|纪要|"
    "会议|整理|润色|改写|提炼|提示词|模板|语音")

api_paths = set()
for s in ascii_uniq:
    for m in re.finditer(r"(?:https?://[^\s\"'<>]+)|(?:/[a-z0-9_\-]+(?:/[a-z0-9_\-.]+){1,6})", s):
        v = m.group()
        if len(v) > 4 and not v.startswith(("///", "/*")):
            api_paths.add(v)

topic_ascii = sorted({s for s in ascii_uniq if TOPIC.search(s)})
topic_cn = sorted({s for s in utf16_cn if CN_TOPIC.search(s)})
cn_all = sorted(set(utf16_cn))

# ---------- 4. JSON / schema 键名候选 ----------
schema_keys = set()
for s in ascii_uniq:
    for m in re.finditer(r'"([A-Za-z][A-Za-z0-9_]{2,40})"\s*:', s):
        schema_keys.add(m.group(1))
    for m in re.finditer(r'\b([a-z][a-z0-9]+(?:[A-Z][a-z0-9]+)+)\b', s):
        schema_keys.add(m.group(1))
schema_keys = sorted(k for k in schema_keys if TOPIC.search(k) or k in (
    "content", "text", "title", "summary", "segments", "items", "nodes", "edges",
    "layout", "type", "role", "name", "value", "label", "timestamp", "start", "end"))

out = os.path.join(OUTDIR, "_appso_extract.txt")
with open(out, "w", encoding="utf-8") as f:
    f.write(f"# app.so 提取 (read-only)\nbytes={len(b)}\n")
    f.write(f"ascii uniq strings: {len(ascii_uniq)}\n")
    f.write(f"utf16 CN strings: {len(cn_all)}\n\n")
    f.write("=== [A] HTTP / API 路径候选 (%d) ===\n" % len(api_paths))
    for p in sorted(api_paths):
        f.write(p + "\n")
    f.write("\n=== [B] 主题相关 ASCII 标识符 (%d) ===\n" % len(topic_ascii))
    for s in topic_ascii:
        f.write(s + "\n")
    f.write("\n=== [C] 主题相关中文串 (%d) ===\n" % len(topic_cn))
    for s in topic_cn:
        f.write(s + "\n")
    f.write("\n=== [D] 全部中文串 (%d) ===\n" % len(cn_all))
    for s in cn_all:
        f.write(s + "\n")
    f.write("\n=== [E] schema/JSON 键候选 (%d) ===\n" % len(schema_keys))
    for s in schema_keys:
        f.write(s + "\n")

print("app.so bytes:", len(b))
print("ascii uniq:", len(ascii_uniq), " utf16 CN:", len(cn_all))
print("api paths:", len(api_paths), "topic ascii:", len(topic_ascii),
      "topic cn:", len(topic_cn), "schema keys:", len(schema_keys))
print("->", out)
print("\n--- 主题相关中文串（前 60）---")
for s in topic_cn[:60]:
    print("  ", s[:150])
print("\n--- API 路径候选（前 60）---")
for p in sorted(api_paths)[:60]:
    print("  ", p[:150])
