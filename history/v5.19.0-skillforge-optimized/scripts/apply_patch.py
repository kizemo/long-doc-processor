#!/usr/bin/env python3
"""apply_patch.py — 补丁原子化 + 强制 dry-run（v5.16 · P0-2）。

把「先备份 → 全量 dry-run 看命中计数 → 断言 → 写盘 → 门禁 → 红了自动回滚」
封成一条命令，替代临时手写的 rp(old, new, cnt) 补丁脚本。

补丁 JSON（数组，或 {"patches": [...]}）：
    [{"old": "...", "new": "...", "count": 1}, ...]
  * count 缺省为 1；必须与 `old` 在当前文本中的实际命中数完全一致，否则整批拒绝写盘。
  * 多条补丁按顺序在内存里依次试算（后一条看到的是前一条替换后的文本）。
  * 每条 new 先过禁词扫描（references/forbidden-lexicon.yaml 唯一数据源）：
    role_persona / course_lexicon 命中 ⇒ 整批拒绝（--allow-forbidden 可放行，不推荐）；
    v19 只做提示。

用法：
    python scripts/apply_patch.py --md <file.md> <patches.json> [--dry-run]
        [--spec S] [--raw-md R] [--html H] [--fig-md F] [--recap C]
        [--no-gate] [--no-rollback] [--allow-forbidden]

写盘位置固定 UTF-8 + newline="\\n"（LF）；写盘前同目录生成 <md>.bak.<时间戳>。
写盘后立刻跑 scripts/quick_gate.py（P0-1 四连）；红了默认用备份自动回滚。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import forbidden_lexicon  # noqa: E402


def load_patches(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    patches = data.get("patches") if isinstance(data, dict) else data
    if not isinstance(patches, list):
        raise ValueError(f"补丁 JSON 必须是数组或 {{'patches': [...]}}: {path}")
    out: list[dict] = []
    for i, item in enumerate(patches, 1):
        if not isinstance(item, dict):
            raise ValueError(f"patch#{i} 不是对象")
        old = item.get("old")
        new = item.get("new")
        if not isinstance(old, str) or not old:
            raise ValueError(f"patch#{i} 缺少非空字符串 old")
        if not isinstance(new, str):
            raise ValueError(f"patch#{i} 缺少字符串 new")
        count = item.get("count", 1)
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ValueError(f"patch#{i} 的 count 必须是非负整数")
        out.append({"old": old, "new": new, "count": count})
    if not out:
        raise ValueError("补丁 JSON 为空数组")
    return out


def scan_new_texts(patches: list[dict]) -> tuple[list[str], list[str]]:
    """禁词扫描每条补丁的 new 文本；返回 (阻断, 提示)。"""
    blocking: list[str] = []
    warnings: list[str] = []
    for i, item in enumerate(patches, 1):
        hits = forbidden_lexicon.scan_forbidden(
            item["new"], groups=("role_persona", "course_lexicon", "v19")
        )
        for group, term in hits:
            line = f"patch#{i} new 含 {group}:{term!r}"
            if group == "v19":
                warnings.append(line)
            else:
                blocking.append(line)
    return blocking, warnings


def dry_run(original: str, patches: list[dict]) -> tuple[bool, list[str], str]:
    """在内存里依次试算全部补丁；任一命中数与 count 不符 ⇒ 返回 False。"""
    working = original
    lines: list[str] = []
    ok = True
    for i, item in enumerate(patches, 1):
        hits = working.count(item["old"])
        expected = item["count"]
        status = "OK" if hits == expected else "MISMATCH"
        lines.append(
            f"patch#{i}: old 命中 {hits}，断言 count={expected} ⇒ {status}"
            f"  | old={item['old'][:36]!r}"
        )
        if hits != expected:
            ok = False
            break
        working = working.replace(item["old"], item["new"])
    return ok, lines, working


def _run_gate(md: Path, args) -> tuple[int, str]:
    cmd = [sys.executable, str(SCRIPTS / "quick_gate.py"), "--md", str(md)]
    for flag, val in (
        ("--spec", args.spec),
        ("--raw-md", args.raw_md),
        ("--html", args.html),
        ("--fig-md", args.fig_md),
        ("--recap", args.recap),
    ):
        if val:
            cmd += [flag, str(Path(val).resolve())]
    import os

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(REPO_ROOT),
        env=env,
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="补丁原子化 + 强制 dry-run（v5.16 · P0-2）")
    ap.add_argument("--md", required=True, help="待打补丁的 Markdown")
    ap.add_argument("patches", help="补丁 JSON 路径")
    ap.add_argument("--dry-run", action="store_true", help="只打印命中数，不写盘")
    ap.add_argument("--spec", default=None, help="传给 quick_gate 的 --spec")
    ap.add_argument("--raw-md", default=None, help="传给 quick_gate 的 --raw-md")
    ap.add_argument("--html", default=None, help="传给 quick_gate 的 --html")
    ap.add_argument("--fig-md", default=None, help="传给 quick_gate 的 --fig-md")
    ap.add_argument("--recap", default=None, help="传给 quick_gate 的 --recap")
    ap.add_argument("--no-gate", action="store_true", help="写盘后不跑 quick_gate")
    ap.add_argument("--no-rollback", action="store_true",
                    help="门禁红了保留写盘结果，只打印回滚命令")
    ap.add_argument("--allow-forbidden", action="store_true",
                    help="放行 new 文本里的角色/课堂禁词（不推荐）")
    args = ap.parse_args(argv)

    md = Path(args.md).resolve()
    patches_path = Path(args.patches).resolve()
    if not md.exists():
        print(f"ERROR: md 不存在: {md}", file=sys.stderr)
        return 2
    if not patches_path.exists():
        print(f"ERROR: 补丁 JSON 不存在: {patches_path}", file=sys.stderr)
        return 2
    try:
        patches = load_patches(patches_path)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: 补丁 JSON 解析失败: {exc}", file=sys.stderr)
        return 2

    original = md.read_text(encoding="utf-8", errors="replace")

    # 1) 禁词预扫（写盘前）
    blocking, warnings = scan_new_texts(patches)
    print("== 禁词扫描（references/forbidden-lexicon.yaml）==")
    for b in blocking:
        print(f"  [阻断] {b}")
    for w in warnings:
        print(f"  [提示] {w}")
    if not blocking and not warnings:
        print("  [OK] 未命中禁词")
    if blocking and not args.allow_forbidden:
        print("RESULT: REFUSED（new 文本命中禁词，未写盘）")
        return 1

    # 2) 全量 dry-run（命中数断言）
    print("== dry-run 命中计数 ==")
    ok, lines, working = dry_run(original, patches)
    for line in lines:
        print(f"  {line}")
    if not ok:
        print("RESULT: REFUSED（命中数与 count 不符，整批拒绝写盘；磁盘零变化）")
        return 1
    if args.dry_run:
        print("RESULT: DRY-RUN OK（全部断言通过，未写盘）")
        return 0

    # 3) 备份 + 写盘（UTF-8 / LF）
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = md.with_name(md.name + f".bak.{stamp}")
    shutil.copy2(md, backup)
    with md.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(working)
    print(f"== 已写盘 ==\n  md: {md}\n  backup: {backup}")

    if args.no_gate:
        print("RESULT: WRITTEN（--no-gate，未跑 quick_gate）")
        return 0

    # 4) 写盘后立刻跑四连门禁；红了默认自动回滚
    gate_rc, gate_out = _run_gate(md, args)
    print("== quick_gate ==")
    print(gate_out.rstrip())
    if gate_rc == 0:
        print("RESULT: WRITTEN + GATE PASS")
        return 0

    if args.no_rollback:
        print(f"RESULT: GATE FAIL（已写盘未回滚；回滚命令：Copy-Item -LiteralPath "
              f"'{backup}' -Destination '{md}' -Force）")
        return 1
    shutil.copy2(backup, md)
    print(f"RESULT: GATE FAIL ⇒ 已自动回滚（{backup.name} → {md.name}）")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
