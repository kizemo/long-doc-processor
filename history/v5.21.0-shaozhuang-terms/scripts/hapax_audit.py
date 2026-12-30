#!/usr/bin/env python3
"""hapax_audit.py — P1-1 稀缺词（hapax）审计（v5.16）。

只列不改：从成品 Markdown 中抓「全文仅出现 1 次 + ≥2 字中文串 + 不在术语表/内置词表」
的候选，用可解释打分排序后输出 top-N 候选表，供人工一次性过目。不调用 LLM、不改正文。

打分信号（全部可解释）：
  +3  拼音与文中高频词近邻（复用 asr_context_audit.pinyin_match 的模糊音口径）
  +2  含罕见字（该字在全文字频 ≤2，最多 +2）
  +2  邻接数字/单位（±8 字符内出现数字或 元/万/亿/%/天/年/月/个/次/张/条/项/倍）
  +2  邻接英文缩写（±6 字符内有 ≥2 位大写/英文字母串）
  +1  词长 3–5（更像成词）

用法：
    python scripts/hapax_audit.py --md <file.md> [--terms terms.txt] \
        [--lexicon-lock tmp/lexicon_lock.json] [--out hapax_candidates.md] \
        [--json hapax_candidates.json] [--top 50]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from asr_context_audit import _lev1, pinyin_syllables  # noqa: E402

try:
    from lexicon_lock import COMMON_WORDS  # noqa: E402
except Exception:  # pragma: no cover
    COMMON_WORDS = ""

try:
    from refine_stage import DEFAULT_TERMS  # noqa: E402
except Exception:  # pragma: no cover
    DEFAULT_TERMS = []

CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")
STOP_CHARS = set(
    "的了是在和与有也就都很不这那个一上中下里说会要能对把被给让到为或而但等我你他她它们吗呢吧啊着过之其与及以于将已所"
)
NUM_UNIT_RE = re.compile(
    r"\d[\d,.]*\s*(?:亿元|万元|元|万|亿|%|％|天|年|个月|次|张|条|项|倍|个)"
)
ASCII_LEFT_RE = re.compile(r"[A-Za-z]{2,}\s*$")
ASCII_RIGHT_RE = re.compile(r"^\s*[A-Za-z]{2,}")
DIGIT_LEFT_RE = re.compile(r"\d\s*$")
DIGIT_RIGHT_RE = re.compile(r"^\s*\d")
CORR_BUILTIN = SKILL_ROOT / "references" / "asr_corrections.yaml"
CORR_KV_RE = re.compile(r"""(from|to):\s*(?:"([^"]*)"|'([^']*)'|([^,}]+))""")


def mask_code_fences(text: str) -> str:
    """把围栏代码块内容替换成等长空白（保留换行与偏移）。"""
    out: list[str] = []
    in_fence = False
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        is_fence = stripped.startswith("```") or stripped.startswith("~~~")
        if is_fence:
            in_fence = not in_fence
            out.append("".join("\n" if c == "\n" else " " for c in line))
        elif in_fence:
            out.append("".join("\n" if c == "\n" else " " for c in line))
        else:
            out.append(line)
    return "".join(out)


def load_vocab(corrections_paths: list[str | Path] | None = None,
               terms_files: list[str | Path] | None = None,
               lexicon_lock: dict | None = None) -> set[str]:
    vocab: set[str] = set()
    vocab.update(str(w) for w in COMMON_WORDS.split() if w)
    vocab.update(str(t) for t in DEFAULT_TERMS if t)
    for p in [CORR_BUILTIN] + list(corrections_paths or []):
        path = Path(p)
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "from:" not in line and "to:" not in line:
                continue
            for m in CORR_KV_RE.finditer(line):
                val = m.group(2) if m.group(2) is not None else (
                    m.group(3) if m.group(3) is not None else m.group(4)
                )
                val = (val or "").strip()
                if val and val not in ("true", "false"):
                    vocab.add(val)
    for tf in terms_files or []:
        path = Path(tf)
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if s and not s.startswith("#"):
                vocab.add(s)
    lock = lexicon_lock or {}
    vocab.update(str(k) for k in (lock.get("protected_terms") or {}).keys())
    vocab.update(str(k) for k in (lock.get("wrong_terms") or {}).keys())
    vocab.update(str(v) for v in (lock.get("wrong_terms") or {}).values())
    vocab.update(str(p) for p in (lock.get("paraphrase_ok") or []))
    return vocab


def _high_freq_words(masked: str, max_freq: int = 300) -> list[str]:
    """文中高频 n-gram（2–4 字，出现 ≥5 次），作为拼音近邻的参照词表。"""
    counter: Counter[str] = Counter()
    for m in CJK_RUN_RE.finditer(masked):
        run = m.group(0)
        for L in (2, 3, 4):
            for i in range(len(run) - L + 1):
                g = run[i:i + L]
                if any(ch in STOP_CHARS for ch in g):
                    continue
                counter[g] += 1
    items = [(g, c) for g, c in counter.items() if c >= 5]
    items.sort(key=lambda x: (-x[1] * len(x[0]), -len(x[0]), x[0]))
    return [g for g, _ in items[:max_freq]]


def audit_hapax(text: str, vocab: set[str] | None = None,
                top: int = 50, max_len: int = 6) -> dict:
    vocab = vocab or set()
    masked = mask_code_fences(text)
    char_freq = Counter(ch for ch in masked if "\u4e00" <= ch <= "\u9fff")

    runs: list[tuple[int, str]] = []
    counts: Counter[str] = Counter()
    for m in CJK_RUN_RE.finditer(masked):
        run = m.group(0)
        runs.append((m.start(), run))
        for L in range(2, max_len + 1):
            for i in range(len(run) - L + 1):
                g = run[i:i + L]
                counts[g] += 1

    hapax_pool = []
    for g, c in counts.items():
        if c != 1 or g in vocab or any(ch in STOP_CHARS for ch in g):
            continue
        # 边界碎片过滤：≥3 字候选若首/尾 2 字是全文高频 bigram（≥5 次），
        # 多半是从更长词/句子里切出来的碎片（如「负责承」「落地须」）。
        if len(g) >= 3 and (
            counts.get(g[:2], 0) >= 5 or counts.get(g[-2:], 0) >= 5
        ):
            continue
        hapax_pool.append(g)

    # 记录每个候选的首次出现偏移（同一 run 内取第一个）
    first_span: dict[str, tuple[int, int]] = {}
    for start, run in runs:
        for L in range(2, max_len + 1):
            for i in range(len(run) - L + 1):
                g = run[i:i + L]
                if g in first_span:
                    continue
                if counts.get(g) == 1 and g not in vocab:
                    first_span[g] = (start + i, start + i + L)

    prelim: list[dict] = []
    for g in hapax_pool:
        start, end = first_span.get(g, (-1, -1))
        if start < 0:
            continue
        score = 0
        signals: list[str] = []
        rare = sum(1 for ch in g if char_freq[ch] <= 2)
        if rare:
            add = min(2, rare)
            score += add
            signals.append(f"罕见字×{rare}")
        before = text[max(0, start - 8):start]
        after = text[end:min(len(text), end + 8)]
        window = before + after
        if (DIGIT_LEFT_RE.search(before) or DIGIT_RIGHT_RE.search(after)
                or NUM_UNIT_RE.search(window)):
            score += 2
            signals.append("邻接数字/单位")
        # 英文缩写只认紧贴候选前后（中间可隔空白，但不隔其它汉字）
        if ASCII_LEFT_RE.search(before) or ASCII_RIGHT_RE.search(after):
            score += 2
            signals.append("邻接英文缩写")
        if 3 <= len(g) <= 5:
            score += 1
            signals.append("词长3-5")
        if score > 0:
            prelim.append({"word": g, "start": start, "end": end,
                           "score": score, "signals": signals})

    # 拼音近邻：只对预排序前 1500 个候选计算（控制耗时）
    prelim.sort(key=lambda x: (-x["score"], -len(x["word"]), x["start"]))
    hf_words = _high_freq_words(masked)
    syl_cache: dict[str, list[str] | None] = {}

    def _syl(w: str) -> list[str] | None:
        if w not in syl_cache:
            syl_cache[w] = pinyin_syllables(w)
        return syl_cache[w]

    hf_index: dict[int, list[tuple[str, str]]] = {}
    for hf in hf_words:
        ps = _syl(hf)
        if ps:
            hf_index.setdefault(len(ps), []).append((hf, "".join(ps)))

    for item in prelim[:1500]:
        ps = _syl(item["word"])
        if not ps:
            continue
        joined = "".join(ps)
        for hf, hf_joined in hf_index.get(len(ps), []):
            if hf == item["word"]:
                continue
            if _lev1(joined, hf_joined):
                item["score"] += 3
                item["signals"].append(f"拼音近邻:{hf}")
                break

    prelim.sort(key=lambda x: (-x["score"], -len(x["word"]), x["start"]))
    selected: list[dict] = []
    occupied: list[tuple[int, int]] = []
    for item in prelim:
        s, e = item["start"], item["end"]
        if any(not (e <= os_ or s >= oe_) for os_, oe_ in occupied):
            continue
        line_no = text.count("\n", 0, s) + 1
        line_start = text.rfind("\n", 0, s) + 1
        line_end = text.find("\n", e)
        if line_end < 0:
            line_end = len(text)
        snippet = text[line_start:line_end].strip()
        item = dict(item)
        item["line"] = line_no
        item["context"] = snippet[:100]
        selected.append(item)
        occupied.append((s, e))
        if len(selected) >= top:
            break

    return {
        "hapax_pool": len(hapax_pool),
        "scored": len(prelim),
        "items": selected,
    }


def render_report(result: dict, md_name: str, date_str: str) -> str:
    lines = [
        "# 稀缺词（hapax）候选审计报告",
        "",
        f"- 生成时间：{date_str}",
        f"- 输入：`{md_name}`",
        f"- 全文仅 1 次的中文串候选池：**{result['hapax_pool']}** 个；进入打分 {result['scored']} 个；输出 top {len(result['items'])}",
        "- 性质：**只列不改**（候选表供人工裁决，不做任何替换；不调用 LLM）",
        "- 打分信号：+3 拼音近邻高频词 / +2 罕见字（字频≤2，最多+2） / +2 邻接数字或单位 / +2 邻接英文缩写 / +1 词长3-5",
        "",
        "| # | 候选 | 行号 | 分数 | 命中信号 | 上下文 |",
        "|---|---|---|---|---|---|",
    ]
    if not result["items"]:
        lines.append("| - | 无 | - | - | - | - |")
    for i, it in enumerate(result["items"], 1):
        sig = "；".join(it["signals"]) or "-"
        ctx = (it["context"] or "").replace("|", "\\|")
        lines.append(
            f"| {i} | {it['word']} | {it['line']} | {it['score']} | {sig} | {ctx} |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="P1-1 稀缺词（hapax）审计（只列不改）")
    ap.add_argument("--md", required=True, type=Path)
    ap.add_argument("--terms", action="append", default=[], help="项目术语表（每行一个词）")
    ap.add_argument("--corrections", action="append", default=[], help="额外 asr_corrections.yaml")
    ap.add_argument("--lexicon-lock", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None, help="报告 md 落盘路径")
    ap.add_argument("--json", dest="json_out", type=Path, default=None)
    ap.add_argument("--top", type=int, default=50)
    ap.add_argument("--max-len", type=int, default=6)
    args = ap.parse_args(argv)

    if not args.md.exists():
        print(f"ERROR: 输入不存在: {args.md}", file=sys.stderr)
        return 2
    lock = None
    if args.lexicon_lock and args.lexicon_lock.exists():
        try:
            lock = json.loads(args.lexicon_lock.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR: lexicon_lock 解析失败: {exc}", file=sys.stderr)
            return 2
    vocab = load_vocab(args.corrections, args.terms, lock)
    text = args.md.read_text(encoding="utf-8", errors="replace")
    result = audit_hapax(text, vocab=vocab, top=args.top, max_len=args.max_len)
    report = render_report(result, args.md.name, time.strftime("%Y-%m-%d %H:%M:%S"))
    print(report)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8", newline="\n")
        print(f"[hapax-audit] 报告 → {args.out}")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(f"[hapax-audit] hapax 池 {result['hapax_pool']} / 打分 {result['scored']} / 输出 {len(result['items'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
