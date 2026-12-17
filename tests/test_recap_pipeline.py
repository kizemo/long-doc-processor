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
    for tag in ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"):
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
    # v4.31：P3 交互层只存在于 recap 路径，长文输出不得带任何交互残留
    assert 'id="rc-theme"' not in text
    assert "fig-fold" not in text
    assert ":has(" not in text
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


# ---------------------------------------------------------------------------
# v4.31 · P3 纯 CSS 交互层
# ---------------------------------------------------------------------------

FOLD_MD = """\
> 线下分享 · 实录整理

# 样例标题

这是一段导语。

<!-- chips: 甲 | 乙 -->

## PART A · 第一部分

### 可折叠模块
<!-- fold -->

正文甲。

### 默认收起模块
<!-- fold closed -->

正文乙。
"""

TOGGLE_MD = """\
> 线下分享 · 实录整理

# 样例标题

这是一段导语。

## PART A · 第一部分

### 巡检方式对照

<figure class="fig-toggle" data-visual-id="tg-1" data-visual-type="切换" \
data-visual-title="巡检方式对照" data-visual-relation="传统做法|新做法" \
data-visual-source="靠人力巡检">
<input type="checkbox" id="tg-1-input">
<label for="tg-1-input">切换到「新做法」</label>
<div class="tg-off"><p>靠人力巡检</p></div>
<div class="tg-on"><p>机器人自主巡检</p></div>
<figcaption>巡检方式：传统 vs 新做法</figcaption>
</figure>
"""


def render_recap(md_text: str, out: Path) -> str:
    """把 recap Markdown 渲染成 HTML 并返回文本。"""
    md = out.with_suffix(".md")
    md.write_text(md_text, encoding="utf-8")
    r = run("markdown_to_html.py", str(md), str(out), "--recap")
    assert r.returncode == 0, r.stdout + r.stderr
    return out.read_text(encoding="utf-8")


def test_fold_directive_wraps_section_in_details(tmp_path: Path) -> None:
    text = render_recap(FOLD_MD, tmp_path / "fold.html")

    # 折叠块：默认展开 / 默认收起两种形态
    assert '<details class="fig-fold" open>' in text
    assert '<details class="fig-fold">' in text
    # 标题进 <summary> ⇒ 点标题即折叠
    assert "<summary><h3 class=\"module\"" in text
    # 折叠指令本身不得渲染成可见文本
    assert "<!-- fold" not in text
    # 正文进了折叠块
    assert "<p>正文甲。</p>" in text and "<p>正文乙。</p>" in text


def test_toc_is_collapsible_and_keeps_toc_div(tmp_path: Path) -> None:
    text = render_recap(FOLD_MD, tmp_path / "toc.html")
    assert '<details class="toc-fold" open>' in text
    assert '<div class="toc">' in text  # R4 的正则仍命中内层 div
    assert "目录" in text


def test_theme_toggle_is_css_only(tmp_path: Path) -> None:
    text = render_recap(FOLD_MD, tmp_path / "theme.html")
    assert 'id="rc-theme"' in text
    assert 'class="rc-theme-btn"' in text
    assert ':has(.rc-theme-input:checked)' in text  # 暗色靠 :has() 切变量
    assert "<script" not in text.lower()  # 零脚本
    assert "onclick" not in text.lower()


def test_toggle_family_block_is_passed_through(tmp_path: Path) -> None:
    text = render_recap(TOGGLE_MD, tmp_path / "toggle.html")
    assert 'class="fig-toggle"' in text
    assert 'data-visual-type="切换"' in text
    assert ".fig-toggle:has(> input:checked) .tg-on" in text
    assert "<figcaption>" in text


def test_check_recap_rejects_inline_event_and_js_url(tmp_path: Path) -> None:
    html = tmp_path / "evil.html"
    html.write_text(
        "<html><body>"
        '<div class="hero"><div class="kicker">k</div><h1 id="t">t</h1>'
        '<p class="lede">l</p></div>'
        '<h2 class="part" id="p"><span class="part-no">PART A</span></h2>'
        '<h3 class="module" id="m">m</h3>'
        '<button onclick="alert(1)">点我</button>'
        '<a href="javascript:alert(2)">链接</a>'
        "</body></html>",
        encoding="utf-8",
    )
    r = run("check_recap.py", str(html))
    assert r.returncode == 1
    assert "R8" in r.stdout, r.stdout
