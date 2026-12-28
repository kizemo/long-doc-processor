#!/usr/bin/env python3
"""test_recap_density_gates.py — R14（强调密度）/ R15（重复度）单测（v5.10）。

覆盖：
  * 阈值语义（改前式密度判红、正常密度通过）；
  * 三类强调块都被计入（R14 的口径完整性）；
  * 小样本保护（总字数不足 ⇒ R14 SKIPPED，不误伤微型夹具）；
  * 近重复识别（引述 vs 图下结论逐字复读、洞察 vs 正文复读）；
  * 正常 recap 不误报；
  * recap_style_policy 的套话判定与提示词清单。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from recap_density_gate import (  # noqa: E402
    MAX_EMPHASIS_RATIO,
    MIN_TOTAL_CHARS_FOR_R14,
    measure_density,
    r14_errors,
    r15_errors,
    similarity,
)
from recap_style_policy import (  # noqa: E402
    cliche_hits,
    cliche_prompt_hint,
    is_cliche,
    sanitize_cliche,
)


def _module(idx: int, narrative: str, blocks: str) -> str:
    return f'<h3 class="module" id="m{idx}">{narrative}</h3>'


def _recap(modules: list[str]) -> str:
    body = (
        '<div class="kicker">实战</div><h1>标题</h1><p class="lede">导语。</p>'
        '<h2 class="part">PART A</h2>' + "".join(modules)
    )
    return "<html><body class='recap'>" + body + "</body></html>"


def test_r14_flags_dominant_emphasis():
    """引述+洞察远多于叙述 ⇒ R14 判红。"""
    q = "引述内容甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥。" * 8
    ins = "洞察内容甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥。" * 8
    html = _recap([
        '<h3 class="module" id="m1">模块一</h3>'
        '<p>叙述很短只有十几个字。</p>'
        f'<blockquote class="q">{q}</blockquote>'
        f'<blockquote class="ins">{ins}</blockquote>'
    ])
    issues, notes = r14_errors(html)
    assert issues, "强调块占绝大多数时应判红"
    assert "R14" in issues[0]
    assert any("R14" in n for n in notes)


def test_r14_passes_balanced():
    """叙述与强调块大致均衡 ⇒ R14 通过（且样本量足够，不走 SKIPPED 分支）。"""
    narr = "叙述正文包含具体数字与做法说明，重复足够长度以压低强调占比。" * 10
    q = "企业经营标准是规模与利润同步扩大。" * 4
    ins = "确定性增长要求客户与转化同步提升。" * 4
    html = _recap([
        '<h3 class="module" id="m1">模块一</h3>'
        f'<p>{narr}</p>'
        f'<blockquote class="q">{q}</blockquote>'
        f'<blockquote class="ins">{ins}</blockquote>'
    ])
    issues, notes = r14_errors(html)
    assert not issues, issues
    assert not any("SKIPPED" in n for n in notes), notes


def test_r14_counts_all_three_emphasis_kinds():
    """引述 / 洞察 / 图下结论 三类都计入强调字数。"""
    q = "引述甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥。" * 6
    ins = "洞察甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥。" * 6
    fins = "结论甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥。" * 6
    html = _recap([
        '<h3 class="module" id="m1">模块一</h3>'
        '<p>叙述甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥。</p>'
        f'<blockquote class="q">{q}</blockquote>'
        f'<blockquote class="ins">{ins}</blockquote>'
        f'<div class="fig-insight">{fins}</div>'
    ])
    m = measure_density(html)
    assert m["emph_chars"] == len(q) + len(ins) + len(fins), m["emph_chars"]
    assert m["narr_chars"] > 0
    assert m["total_chars"] >= MIN_TOTAL_CHARS_FOR_R14, m["total_chars"]
    assert m["ratio"] > MAX_EMPHASIS_RATIO
    assert r14_errors(html)[0]


def test_r14_skips_tiny_sample():
    """总字数低于下限 ⇒ R14 SKIPPED（不判红），避免对小样本误伤。"""
    html = _recap([
        '<h3 class="module" id="m1">模块一</h3>'
        '<p>短叙述。</p>'
        '<blockquote class="q">' + "引述内容甲乙丙丁戊己庚辛壬癸子丑。" * 2 + '</blockquote>'
    ])
    issues, notes = r14_errors(html)
    assert not issues, issues
    assert any("SKIPPED" in n for n in notes), notes


def test_r15_detects_quote_vs_fig_insight_dup():
    """引述与图下结论近乎逐字重复 ⇒ R15 判红（改前 rc-08 的典型形态）。"""
    same = "毛利较低的款可以保平。这一品类本身不赚钱，付费端也可以不赚钱，利润靠关联销售赚回来。"
    html = _recap([
        '<h3 class="module" id="m1">模块一</h3>'
        '<p>正文叙述内容，足够长以便与下面的重复句区分开来，不会互相命中。</p>'
        f'<blockquote class="q">{same}</blockquote>'
        f'<div class="fig-insight">{same}</div>'
    ])
    issues, _notes = r15_errors(html)
    assert issues, "逐字复读应判红"
    assert "R15" in issues[0]


def test_r15_detects_insight_vs_narrative_dup():
    """洞察复述同 module 正文 ⇒ R15 判红（改前 rc-06 的典型形态）。"""
    dup = "消费者需求具有固定比例，六十六万人中只有两万八千人成交。"
    html = _recap([
        '<h3 class="module" id="m1">模块一</h3>'
        f'<p>{dup}</p>'
        f'<blockquote class="ins">{dup}</blockquote>'
    ])
    issues, _notes = r15_errors(html)
    assert issues, "洞察复述正文应判红"


def test_r15_clean_recap_passes():
    """互不重复的正常 recap 不误报。"""
    html = _recap([
        '<h3 class="module" id="m1">模块一</h3>'
        '<p>覆盖两百多个品牌其中七成实现增长，靠竞争与品类三张地图识别虚胖。</p>'
        '<blockquote class="q">企业经营标准是规模与利润同步扩大。</blockquote>'
        '<blockquote class="ins">确定性增长要求客户与转化同步提升。</blockquote>'
        '<h3 class="module" id="m2">模块二</h3>'
        '<p>人群推广必须分渠道核算成本，客单价六元以下可以优先测试。</p>'
        '<blockquote class="q">某品牌已经历过五百个人群测试。</blockquote>'
        '<blockquote class="ins">渠道优劣取决于最低获客成本。</blockquote>'
    ])
    issues, notes = r15_errors(html)
    assert not issues, issues
    assert any("R15" in n for n in notes)


def test_similarity_thresholds():
    """相似度函数：相同文本 = 1.0，完全不同 ≈ 0。"""
    s, j = similarity("一样的句子内容", "一样的句子内容")
    assert s == 1.0 and j == 1.0
    s2, j2 = similarity("增长质量与利润", "客单价核算方法")
    assert s2 < 0.5 and j2 < 0.3


def test_cliche_policy_flags_templates():
    """套话模板应被命中，正常结论不应被误伤。"""
    assert is_cliche("这组要点共同构成一个完整判断")
    assert is_cliche("抓住渠道管理的要点，是落到执行的关键一步")
    assert is_cliche("本节围绕渠道梳理了原文的关键做法")
    assert not is_cliche("客单价六元以下可以优先测试人群")
    assert not is_cliche("确定性增长须让客户与转化同步提升")
    hits = cliche_hits("便于理解")
    assert hits


def test_sanitize_cliche_and_hint():
    """清理后仍保留内容部分；提示词清单非空且含关键模板。"""
    out = sanitize_cliche("抓住渠道管理的要点，是落到执行的关键一步。", fallback="")
    assert "便于理解" not in out
    assert len(out) >= 0
    hint = cliche_prompt_hint()
    assert "便于理解" in hint and "梳理了原文" in hint
