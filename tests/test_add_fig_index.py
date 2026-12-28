"""tests/test_add_fig_index.py — P1-2：`--number-figures` 后自动补「图表索引」闭环 V18。"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import add_fig_index  # noqa: E402
from check_visual_diversity import audit_figure_refs  # noqa: E402

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"

MD = """# 测试长文

## 1. 利润与增长

正文第一段。

<figure class="fig-card" id="fig-1" data-figure-number="1" data-visual-title="利润生死线">
<div>图一内容</div>
</figure>

## 2. 成交测算

正文第二段。

<figure class="fig-card" id="fig-2" data-figure-number="2" data-visual-title="A &amp; B 对比">
<div>图二内容</div>
</figure>
"""


def test_index_appends_chapter_and_unescapes_titles(tmp_path):
    src = tmp_path / "in.md"
    src.write_text(MD, encoding="utf-8")
    out = tmp_path / "out.md"
    rc = add_fig_index.run(src, out)
    assert rc == 0
    txt = out.read_text(encoding="utf-8")
    assert "## 3. 图表索引" in txt
    assert "- 图1\u3000利润生死线" in txt
    assert "- 图2\u3000A & B 对比" in txt


def test_index_is_idempotent(tmp_path):
    src = tmp_path / "in.md"
    src.write_text(MD, encoding="utf-8")
    out1 = tmp_path / "o1.md"
    out2 = tmp_path / "o2.md"
    add_fig_index.run(src, out1)
    add_fig_index.run(out1, out2)
    assert out1.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8")


def test_no_numbered_figures_passthrough(tmp_path):
    src = tmp_path / "in.md"
    src.write_text("# T\n\n## 1. 章\n\n正文。\n", encoding="utf-8")
    out = tmp_path / "out.md"
    rc = add_fig_index.run(src, out)
    assert rc == 0
    assert out.read_text(encoding="utf-8") == src.read_text(encoding="utf-8")


def test_spec_fills_missing_title(tmp_path):
    src = tmp_path / "in.md"
    src.write_text('<figure id="fig-1" data-figure-number="1">\n</figure>\n', encoding="utf-8")
    spec = tmp_path / "spec.json"
    spec.write_text('{"figures": [{"title": "来自 spec 的标题"}]}', encoding="utf-8")
    out = tmp_path / "out.md"
    add_fig_index.run(src, out, spec_path=spec)
    assert "- 图1\u3000来自 spec 的标题" in out.read_text(encoding="utf-8")


def test_spec_does_not_introduce_phantom_figure_numbers(tmp_path):
    """spec 里多出的图元（**不占图号**，如 v5.11 总览图）不得在索引章造出悬空「图N」。

    背景（v5.11 真实产物实测）：合并契约 = 正文 16 图元 + 总览 1 图元，
    旧回落逻辑按 spec 序号把总览当成「图17」写进索引章 ⇒ V18 判红（悬空引用 图17）。
    """
    src = tmp_path / "in.md"
    src.write_text(
        '<figure id="fig-1" data-figure-number="1" data-visual-title="正文图一">\n</figure>\n',
        encoding="utf-8")
    spec = tmp_path / "spec.json"
    spec.write_text(
        '{"figures": [{"title": "正文图一"}, {"title": "不占图号的概览图"}]}', encoding="utf-8")
    out = tmp_path / "out.md"
    add_fig_index.run(src, out, spec_path=spec)
    txt = out.read_text(encoding="utf-8")
    assert "- 图1\u3000正文图一" in txt
    assert "图2" not in txt
    assert "不占图号的概览图" not in txt


def test_rendered_html_passes_v18(tmp_path):
    """端到端：索引章 → markdown_to_html 链图号 → V18 通过。"""
    src = tmp_path / "in.md"
    src.write_text(MD, encoding="utf-8")
    md_out = tmp_path / "out.md"
    add_fig_index.run(src, md_out)
    html_out = tmp_path / "out.html"
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / "markdown_to_html.py"), str(md_out), str(html_out)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, (r.stdout[-800:] + "\n" + r.stderr[-800:])
    issues, detail = audit_figure_refs(html_out.read_text(encoding="utf-8"))
    assert issues == [], issues
    assert "OK (2/2" in detail[0]
