#!/usr/bin/env python3
"""test_recap_pipeline.py — v4.30：recap 双产物流水线回归。

覆盖三件事：
1. recap 流水线端到端可跑通，且 `check_recap.py` 的 R1–R7 全过；
2. `markdown_to_html.py` **不带** `--recap` 时，长文默认渲染路径与旧行为一致
   （recap 是开关隔离的独立路径，不得污染 `_final.html`）；
3. `check_recap.py` 对**坏样本**判红（位图 / 死锚点 / 骨架缺失 / 溯源失效）。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "scripts"
CASES = REPO / "tests" / "regression_cases"
RECAP_MD = CASES / "sample_recap.md"
SOURCE_MD = CASES / "sample_recap_source.md"


def run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(REPO),
    )


def test_recap_pipeline_passes_all_gates(tmp_path: Path) -> None:
    fig_md = tmp_path / "recap_fig.md"
    html = tmp_path / "recap.html"

    r = run("render_figures.py", str(RECAP_MD), str(fig_md), "--replace")
    assert r.returncode == 0, r.stdout + r.stderr

    r = run("markdown_to_html.py", str(fig_md), str(html), "--recap")
    assert r.returncode == 0, r.stdout + r.stderr

    r = run("check_recap.py", str(html), "--source", str(SOURCE_MD))
    assert r.returncode == 0, r.stdout + r.stderr
    for tag in ("R1", "R2", "R3", "R4", "R5", "R6", "R7"):
        assert f"[OK] {tag}" in r.stdout, f"{tag} 未通过:\n{r.stdout}"


def test_longform_path_unchanged_by_recap_flag(tmp_path: Path) -> None:
    """不带 --recap 时，渲染结果不得含任何 recap 骨架类。"""
    html = tmp_path / "plain.html"
    r = run("markdown_to_html.py", str(RECAP_MD), str(html))
    assert r.returncode == 0, r.stdout + r.stderr
    text = html.read_text(encoding="utf-8")
    assert 'class="hero"' not in text
    assert 'class="kicker"' not in text
    assert 'class="lede"' not in text
    assert 'class="part"' not in text
    assert 'class="module"' not in text
    # 长文路径仍按旧规则渲染：kicker 仍是普通 blockquote
    assert "<blockquote>" in text


def test_check_recap_rejects_bitmap_and_dead_anchor(tmp_path: Path) -> None:
    html = tmp_path / "bad.html"
    html.write_text(
        "<html><body>"
        '<div class="hero"><div class="kicker">k</div><h1 id="t">t</h1>'
        '<p class="lede">l</p></div>'
        '<div class="toc"><ul><li><a href="#nope">x</a></li></ul></div>'
        '<h2 class="part" id="p"><span class="part-no">PART A</span></h2>'
        '<h3 class="module" id="m">m</h3>'
        '<img src="x.jpg">'
        "</body></html>",
        encoding="utf-8",
    )
    r = run("check_recap.py", str(html))
    assert r.returncode == 1
    assert "R1" in r.stdout and "R4" in r.stdout and "R2" in r.stdout
