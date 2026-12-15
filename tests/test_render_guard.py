#!/usr/bin/env python3
"""test_render_guard.py — v4.29 回归：渲染不得静默挂死。

背景（v4.28 P1 实测复现）：
`render()` 主循环遇到「只有一行的伪表格」（行首 `|` 但不是真表格）时，
`render_table()` 原样返回 `start`，`i` 不推进 ⇒ 主循环**死循环** ⇒
进程被外部杀死时只留下 `EXIT=-1`，看起来像"莫名失败"，实为**挂死**。

本文件把该类故障变成**可检测的测试失败**：
- 每条子进程调用都带硬超时（`timeout=20`），挂死 ⇒ pytest 失败而非会话卡住；
- 断言伪表格退化为段落（`<p>`）而非 `<table>`；
- 断言图元密集文档在超时内渲染完成。
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"

TIMEOUT = 20  # 秒；任何渲染超过即判挂死


def run_render(src: Path, dst: Path, *args: str) -> tuple[subprocess.CompletedProcess, float]:
    t0 = time.monotonic()
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "markdown_to_html.py"), str(src), str(dst), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(REPO),
        timeout=TIMEOUT,
    )
    return proc, time.monotonic() - t0


def test_pseudo_table_does_not_hang(tmp_path: Path) -> None:
    """单行伪表格：必须前进一行并退化为段落，绝不死循环。"""
    md = tmp_path / "pseudo.md"
    md.write_text(
        "# 标题\n\n"
        "| 这是一个伪表格，不是表格 |\n\n"
        "正常段落。\n",
        encoding="utf-8",
    )
    html = tmp_path / "pseudo.html"
    proc, elapsed = run_render(md, html)

    assert proc.returncode == 0, f"退出码 {proc.returncode}\n{proc.stdout}\n{proc.stderr}"
    assert elapsed < TIMEOUT, f"渲染耗时 {elapsed:.1f}s，疑似挂死"
    text = html.read_text(encoding="utf-8")
    assert "<table>" not in text, "伪表格不应渲染成 <table>"
    assert "这是一个伪表格，不是表格" in text


def test_figure_heavy_doc_renders_within_timeout(tmp_path: Path) -> None:
    """图元密集文档（含 SVG）必须能在超时内渲染完。"""
    md = tmp_path / "fig.md"
    md.write_text(
        "# 图元密集\n\n"
        "## 一、账本\n\n"
        "<figure data-visual-type=\"ledger\" data-visual-id=\"f1\">\n"
        "<svg viewBox=\"0 0 100 40\"><rect x=\"1\" y=\"1\" width=\"98\" height=\"38\"/></svg>\n"
        "<figcaption>图注</figcaption>\n"
        "</figure>\n\n"
        "| 列 A | 列 B |\n| --- | --- |\n| 1 | 2 |\n",
        encoding="utf-8",
    )
    html = tmp_path / "fig.html"
    proc, elapsed = run_render(md, html)

    assert proc.returncode == 0, f"退出码 {proc.returncode}\n{proc.stdout}\n{proc.stderr}"
    assert elapsed < TIMEOUT, f"渲染耗时 {elapsed:.1f}s，疑似挂死"
    text = html.read_text(encoding="utf-8")
    assert "<svg" in text, "inline SVG 必须原样透传"
    assert "<table>" in text
