#!/usr/bin/env python3
"""quick_gate.py — 四连快速门禁（v5.16 · P0-1）。

任何补丁写盘后立刻跑一条命令，把本轮手工跑的几条门禁合成一条并汇总退出码：

    python scripts/quick_gate.py --md <file.md> --spec <spec.json> --html <file.html> --raw-md <raw.md>

内部依次执行（任一非 0 即整体非 0）：
  1. check_quality_gates.py <md>                 （G20/G20B/G21/G22/G23/G24）
  2. check_long_paragraphs.py --src <md>         （>120 字散文段）
  3. verify_all.py <md> --raw-md <raw.md> [--html <html>]
  4. --spec：spec 标签 V8 依据（节点/步骤/卡片标签必须在 md 原文命中）+
     若同时给了 --html 或 --fig-md：check_visual_diversity.py <渲染产物> --source <md>（V1–V22 多样性/保真）
  5. --patch：写盘前扫描补丁 new 句子的禁词（references/forbidden-lexicon.yaml 唯一数据源）
  6. recap 同步硬门禁（v5.18 · P2-1）：recap 比正文旧（或显式 --recap 更旧）
     ⇒ 记一条 FAIL，强制重生成 recap 后再交付

选项：
  --fig-md <file>   用渲染后的 figure md 代替 --html 做 check_visual_diversity
  --recap <file>    指定 recap.html（缺省在同目录自动找唯一 *_recap.html）
  --patch <json>    补丁 JSON（[{"old","new","count"}]），先扫禁词再跑门禁
  --json <out.json> 汇总落盘
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_visual_diversity as cvd  # noqa: E402
import forbidden_lexicon  # noqa: E402


def _run(cmd: list[str]) -> tuple[int, str]:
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
    out = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, out


def _load_spec_figures(spec_path: Path) -> list[dict]:
    data = json.loads(spec_path.read_text(encoding="utf-8"))
    figs = data.get("figures") if isinstance(data, dict) else data
    if not isinstance(figs, list):
        raise ValueError(f"spec 缺少 figures 列表: {spec_path}")
    return [f for f in figs if isinstance(f, dict)]


def _ordered_figures(figs: list[dict]) -> list[dict]:
    """渲染产物里总览图在文档头部（figure#1），spec 里它可能在末位（v5.15 merged 末位）。"""
    def is_overview(f: dict) -> bool:
        return (str(f.get("type", "")) == "总览"
                or str(f.get("shape", "")).startswith("总览")
                or str(f.get("id", "")).startswith("ov-"))

    heads = [f for f in figs if is_overview(f)]
    rests = [f for f in figs if not is_overview(f)]
    return heads + rests


_LABEL_KEYS = {"title", "label", "name"}
_SKIP_KEYS = {
    "detail", "note", "quote", "text", "caption", "insight", "relation",
    "source", "anchor", "basis", "id", "time", "tone", "verdict", "new",
}


def _collect_labels(node, out: list[str]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            if k in _SKIP_KEYS:
                continue
            if k in _LABEL_KEYS and isinstance(v, str):
                if v.strip():
                    out.append(v.strip())
            elif isinstance(v, (dict, list)):
                _collect_labels(v, out)
    elif isinstance(node, list):
        for item in node:
            if isinstance(item, str):
                if item.strip():
                    out.append(item.strip())
            elif isinstance(item, (dict, list)):
                _collect_labels(item, out)


def spec_label_v8_hits(spec_path: Path, origin_text: str) -> tuple[list[str], int]:
    """V8 关系有据：spec 里的可见标签必须在原文命中（归一化后比对）。

    返回 (命中明细行, 检查的图元数)。标签抽取与 check_visual_diversity 同口径
    （_norm + _LABEL_SPLIT_RE）。
    """
    figs = _ordered_figures(_load_spec_figures(spec_path))
    origin_norm = cvd._norm(origin_text)
    hits: list[str] = []
    for idx, fig in enumerate(figs, 1):
        labels: list[str] = []
        _collect_labels(fig.get("data", {}), labels)
        # 去重保序
        labels = list(dict.fromkeys(labels))
        bad: list[str] = []
        for label in labels:
            for seg in cvd._LABEL_SPLIT_RE.split(label):
                norm = cvd._norm(seg)
                if len(norm) < 2:
                    continue
                if norm not in origin_norm:
                    bad.append(seg)
        if bad:
            fid = fig.get("id", "-")
            hits.append(
                f"figure#{idx} (id={fid}) 标签在原文无依据：" + "; ".join(bad[:5])
            )
    return hits, len(figs)


def _scan_patch_forbidden(patch_path: Path) -> tuple[list[str], list[str]]:
    """写盘前扫描补丁 new 句子；返回 (阻断命中, 提示命中)。"""
    data = json.loads(patch_path.read_text(encoding="utf-8"))
    patches = data.get("patches") if isinstance(data, dict) else data
    if not isinstance(patches, list):
        raise ValueError(f"补丁 JSON 缺少数组: {patch_path}")
    blocking: list[str] = []
    warnings: list[str] = []
    for i, item in enumerate(patches, 1):
        new_text = str(item.get("new", ""))
        hits = forbidden_lexicon.scan_forbidden(
            new_text, groups=("role_persona", "course_lexicon", "v19")
        )
        for group, term in hits:
            line = f"patch#{i} new 含 {group}:{term!r}"
            if group == "v19":
                warnings.append(line)
            else:
                blocking.append(line)
    return blocking, warnings


def _find_recap(md_path: Path, recap_arg: str | None) -> Path | None:
    recap: Path | None = None
    if recap_arg:
        recap = Path(recap_arg)
    else:
        cands = sorted(md_path.parent.glob("*_recap.html"))
        if len(cands) == 1:
            recap = cands[0]
    if recap is None or not recap.exists():
        return None
    return recap


def _recap_hint(md_path: Path, recap_arg: str | None) -> str | None:
    recap = _find_recap(md_path, recap_arg)
    if recap is None:
        return None
    try:
        if recap.stat().st_mtime < md_path.stat().st_mtime:
            return (
                f"recap 比正文旧：{recap.name} 的 mtime 早于 {md_path.name}；"
                "改过正文后需重生成 recap 并复核 quote 一致性（P2-1 硬门禁）"
            )
    except OSError:
        return None
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="四连快速门禁（v5.16 · P0-1）")
    ap.add_argument("--md", required=True, help="待检 Markdown")
    ap.add_argument("--spec", default=None, help="图元 spec JSON（启用 V8 标签依据）")
    ap.add_argument("--html", default=None, help="最终 HTML（verify_all --html + 视觉多样性）")
    ap.add_argument("--raw-md", default=None, help="原始转写（verify_all --raw-md）")
    ap.add_argument("--fig-md", default=None, help="渲染后的 figure md（代替 --html 做视觉多样性）")
    ap.add_argument("--recap", default=None, help="recap.html（mtime 提示用）")
    ap.add_argument("--patch", default=None, help="补丁 JSON（写盘前禁词扫描）")
    ap.add_argument("--json", dest="json_out", default=None, help="汇总 JSON 输出路径")
    args = ap.parse_args(argv)

    md = Path(args.md).resolve()
    if not md.exists():
        print(f"ERROR: md 不存在: {md}", file=sys.stderr)
        return 2

    py = sys.executable
    results: list[dict] = []
    outputs: list[tuple[str, str]] = []

    def record(name: str, rc: int, out: str, detail: str = "") -> None:
        passed = rc == 0
        results.append({"name": name, "passed": passed, "rc": rc, "detail": detail})
        outputs.append((name, out))

    # 0. 补丁禁词预扫（写盘前）
    if args.patch:
        patch_path = Path(args.patch).resolve()
        if not patch_path.exists():
            print(f"ERROR: 补丁 JSON 不存在: {patch_path}", file=sys.stderr)
            return 2
        blocking, warnings = _scan_patch_forbidden(patch_path)
        lines = ["禁词扫描（references/forbidden-lexicon.yaml）："]
        lines += [f"[阻断] {b}" for b in blocking]
        lines += [f"[提示] {w}" for w in warnings]
        if not blocking and not warnings:
            lines.append("[OK] 补丁 new 未命中禁词")
        out = "\n".join(lines)
        record("patch_forbidden_scan", 0 if not blocking else 1, out)

    # 1. G20–G24 质量门禁
    rc, out = _run([py, str(SCRIPTS / "check_quality_gates.py"), str(md)])
    record("check_quality_gates", rc, out)

    # 2. 长段落（>120 字散文段）
    rc, out = _run([py, str(SCRIPTS / "check_long_paragraphs.py"), "--src", str(md)])
    record("check_long_paragraphs", rc, out)

    # 3. verify_all（可带 --raw-md / --html）
    cmd = [py, str(SCRIPTS / "verify_all.py"), str(md)]
    if args.raw_md:
        raw = Path(args.raw_md).resolve()
        if not raw.exists():
            print(f"ERROR: raw-md 不存在: {raw}", file=sys.stderr)
            return 2
        cmd += ["--raw-md", str(raw)]
    if args.html:
        html = Path(args.html).resolve()
        if not html.exists():
            print(f"ERROR: html 不存在: {html}", file=sys.stderr)
            return 2
        cmd += ["--html", str(html)]
    rc, out = _run(cmd)
    record("verify_all", rc, out)

    # 4. spec V8 标签依据 + 视觉多样性
    rendered = None
    if args.fig_md:
        rendered = Path(args.fig_md).resolve()
    elif args.html:
        rendered = Path(args.html).resolve()

    if args.spec or args.fig_md:
        if rendered is not None and recorded_visual_needed(args):
            rc, out = _run([py, str(SCRIPTS / "check_visual_diversity.py"),
                            str(rendered), "--source", str(md)])
            record("check_visual_diversity", rc, out)

    if args.spec:
        spec = Path(args.spec).resolve()
        if not spec.exists():
            print(f"ERROR: spec 不存在: {spec}", file=sys.stderr)
            return 2
        origin_text = md.read_text(encoding="utf-8", errors="replace")
        try:
            hits, n_figs = spec_label_v8_hits(spec, origin_text)
        except Exception as exc:  # noqa: BLE001 — 解析失败要报出来判红
            record("spec_v8_labels", 1, f"[FAIL] spec 解析失败: {exc}")
        else:
            if hits:
                out = "\n".join(f"[FAIL] V8: {h}" for h in hits)
            else:
                out = f"[OK] V8 spec labels: {n_figs}/{n_figs} figure(s) 标签逐字有据"
            record("spec_v8_labels", 0 if not hits else 1, out)

    # 5. recap 同步硬门禁（v5.18 · P2-1）：recap 比正文旧 ⇒ 记一条 FAIL
    hint = _recap_hint(md, args.recap)
    if hint:
        record("recap_sync", 1, f"[FAIL] {hint}")
    else:
        recap_path = _find_recap(md, args.recap)
        if recap_path is not None:
            record("recap_sync", 0, f"[OK] recap 同步：{recap_path.name} 不旧于 {md.name}")

    # 输出
    print("=" * 60)
    print(f"quick_gate · md={md}")
    print("=" * 60)
    for name, out in outputs:
        print(f"\n----- {name} -----")
        print(out.rstrip())
        print()
    overall = all(r["passed"] for r in results)
    print("\n" + "=" * 60)
    print("SUMMARY")
    for r in results:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f"  [{mark}] {r['name']} (rc={r['rc']})")
    print(f"OVERALL: {'PASS' if overall else 'FAIL'}")
    print("=" * 60)

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"md": str(md), "overall": overall, "results": results,
                        "recap_hint": hint}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return 0 if overall else 1


def recorded_visual_needed(args) -> bool:
    """视觉多样性只在给了 --spec 或 --fig-md 且有渲染产物时跑。"""
    if args.fig_md:
        return True
    return bool(args.spec and args.html)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
