#!/usr/bin/env python3
"""apply_patch_and_gate.py — 一条命令：备份 → dry-run 断言 → 写盘 → 四连门禁 → 失败回滚（v5.18 · P2-2）。

与 scripts/apply_patch.py 的关系：
  - `apply_patch.py` 是 P0-2 的底层实现（函数与 CLI 都在那里）；
  - 本脚本是**标准入口**，不复制任何逻辑，只把补丁来源做宽（JSON 文件 / 内联 JSON /
    stdin）并把 quick_gate 的参数原样转发，目的是以后修稿不再手写一次性补丁脚本。

流程（与 apply_patch.py 完全一致）：
  1. 每条 new 文本先过禁词扫描（references/forbidden-lexicon.yaml 唯一数据源）；
  2. 全量 dry-run：每条 old 的命中数必须等于 count，否则整批拒绝写盘、磁盘零变化；
  3. 备份 <md>.bak.<时间戳> 后按 UTF-8 + LF 写回；
  4. 写盘后立刻跑 quick_gate（含 --recap 时「recap 比正文旧 ⇒ FAIL」硬门禁）；
  5. 门禁红了默认自动回滚到备份（--no-rollback 可保留现场）。

用法：
    python scripts/apply_patch_and_gate.py --md <file.md> <patches.json|->
        [--patch-json '<JSON>'] [--spec S] [--raw-md R] [--html H] [--fig-md F]
        [--recap C] [--dry-run] [--no-gate] [--no-rollback] [--allow-forbidden]

补丁 JSON：
    [{"old": "...", "new": "...", "count": 1}, ...]    （或 {"patches": [...]}）
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import apply_patch  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="补丁原子化 + dry-run + 四连门禁 + 失败回滚（v5.18 · P2-2）"
    )
    ap.add_argument("--md", required=True, help="待打补丁的 Markdown")
    ap.add_argument("patches", nargs="?", default=None,
                    help="补丁 JSON 路径；传 - 表示从 stdin 读取")
    ap.add_argument("--patch-json", default=None, help="内联补丁 JSON 字符串")
    ap.add_argument("--dry-run", action="store_true", help="只打印命中数，不写盘")
    ap.add_argument("--spec", default=None, help="传给 quick_gate 的 --spec")
    ap.add_argument("--raw-md", default=None, help="传给 quick_gate 的 --raw-md")
    ap.add_argument("--html", default=None, help="传给 quick_gate 的 --html")
    ap.add_argument("--fig-md", default=None, help="传给 quick_gate 的 --fig-md")
    ap.add_argument("--recap", default=None, help="传给 quick_gate 的 --recap（recap 必须不旧于正文）")
    ap.add_argument("--no-gate", action="store_true", help="写盘后不跑 quick_gate")
    ap.add_argument("--no-rollback", action="store_true",
                    help="门禁红了保留写盘结果，只打印回滚命令")
    ap.add_argument("--allow-forbidden", action="store_true",
                    help="放行 new 文本里的角色/课堂禁词（不推荐）")
    args = ap.parse_args(argv)

    tmp_path: Path | None = None
    try:
        if args.patch_json:
            fd, name = tempfile.mkstemp(prefix="ldp_patch_", suffix=".json")
            tmp_path = Path(name)
            import os

            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(args.patch_json)
            patches_arg = str(tmp_path)
        elif args.patches == "-":
            data = sys.stdin.read()
            if not data.strip():
                print("ERROR: stdin 没有补丁 JSON 内容", file=sys.stderr)
                return 2
            fd, name = tempfile.mkstemp(prefix="ldp_patch_", suffix=".json")
            tmp_path = Path(name)
            import os

            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(data)
            patches_arg = str(tmp_path)
        elif args.patches:
            patches_arg = args.patches
        else:
            print("ERROR: 需要补丁 JSON 文件路径、- （stdin）或 --patch-json", file=sys.stderr)
            return 2

        inner = [
            "--md", args.md, patches_arg,
            "--spec", args.spec or "",
            "--raw-md", args.raw_md or "",
            "--html", args.html or "",
            "--fig-md", args.fig_md or "",
            "--recap", args.recap or "",
        ]
        # 清掉空值参数，保持 apply_patch 的参数解析简单
        cleaned: list[str] = []
        i = 0
        while i < len(inner):
            tok = inner[i]
            if tok.startswith("--") and i + 1 < len(inner) and inner[i + 1] == "":
                i += 2
                continue
            cleaned.append(tok)
            i += 1
        for flag, enabled in (
            ("--dry-run", args.dry_run),
            ("--no-gate", args.no_gate),
            ("--no-rollback", args.no_rollback),
            ("--allow-forbidden", args.allow_forbidden),
        ):
            if enabled:
                cleaned.append(flag)

        return apply_patch.main(cleaned)
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
