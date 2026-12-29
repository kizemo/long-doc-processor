#!/usr/bin/env python3
"""forbidden_lexicon.py — 禁词单一数据源加载器（v5.16 · P0-4）。

唯一数据源：`references/forbidden-lexicon.yaml`，三组：
  * role_persona   — NO_ROLE_PERSONA_EXTENDED 的 keywords / phrases；
  * course_lexicon — NO_COURSE_LEXICON 的 hard / soft；
  * v19            — 图注/结论段去过程化（fig_note_policy / V19）的 patterns / prefixes / regexes。

本模块**不依赖 PyYAML**（CI 只装 pytest）：自带的解析器只支持该 YAML 文件的语法子集
（两段缩进 + `- 条目` 列表 / 顶层 `key: value` / 行首 `#` 注释 / 双引号字符串）。
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LEXICON_PATH = REPO_ROOT / "references" / "forbidden-lexicon.yaml"


def _parse_scalar(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    return s


def parse_lexicon_text(text: str) -> dict:
    """解析本仓库 forbidden-lexicon.yaml 的语法子集。"""
    data: dict = {}
    cur_group: str | None = None
    cur_key: str | None = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent == 0:
            if stripped.endswith(":"):
                group = stripped[:-1].strip()
                data[group] = {}
                cur_group, cur_key = group, None
            elif ":" in stripped:
                key, _, val = stripped.partition(":")
                data[key.strip()] = _parse_scalar(val)
            else:
                raise ValueError(f"forbidden-lexicon.yaml:{lineno}: 无法解析: {raw!r}")
            continue
        if cur_group is None:
            raise ValueError(f"forbidden-lexicon.yaml:{lineno}: 缩进条目不属于任何分组")
        if indent == 2 and stripped.endswith(":"):
            cur_key = stripped[:-1].strip()
            data[cur_group][cur_key] = []
            continue
        if stripped.startswith("- ") and cur_key is not None:
            data[cur_group][cur_key].append(_parse_scalar(stripped[2:]))
            continue
        raise ValueError(f"forbidden-lexicon.yaml:{lineno}: 无法解析: {raw!r}")
    return data


def load_lexicon(path: str | Path | None = None) -> dict:
    p = Path(path) if path else DEFAULT_LEXICON_PATH
    if not p.exists():
        raise FileNotFoundError(f"禁词数据源不存在: {p}")
    return parse_lexicon_text(p.read_text(encoding="utf-8"))


def _group_list(lex: dict, group: str, key: str) -> list[str]:
    try:
        values = lex[group][key]
    except KeyError as exc:
        raise KeyError(f"forbidden-lexicon.yaml 缺少 {group}.{key}") from exc
    if not isinstance(values, list):
        raise TypeError(f"forbidden-lexicon.yaml 中 {group}.{key} 应为列表")
    return [str(v) for v in values]


def role_persona_keywords(lex: dict | None = None) -> list[str]:
    return _group_list(lex if lex is not None else load_lexicon(), "role_persona", "keywords")


def role_persona_phrases(lex: dict | None = None) -> list[str]:
    return _group_list(lex if lex is not None else load_lexicon(), "role_persona", "phrases")


def course_hard(lex: dict | None = None) -> list[str]:
    return _group_list(lex if lex is not None else load_lexicon(), "course_lexicon", "hard")


def course_soft(lex: dict | None = None) -> list[str]:
    return _group_list(lex if lex is not None else load_lexicon(), "course_lexicon", "soft")


def v19_patterns(lex: dict | None = None) -> list[str]:
    return _group_list(lex if lex is not None else load_lexicon(), "v19", "patterns")


def v19_prefixes(lex: dict | None = None) -> list[str]:
    return _group_list(lex if lex is not None else load_lexicon(), "v19", "prefixes")


def v19_regexes(lex: dict | None = None) -> list[str]:
    return _group_list(lex if lex is not None else load_lexicon(), "v19", "regexes")


# 与 verify_all.verify_no_role_persona_extended 相同的「引号内整段豁免」判定
_QUOTE_EXEMPT_RE = re.compile(
    r'["\u201c\u201d「][^"\u201c\u201d」]*?'
    r'(讲师|学员|主讲导师|大力老师|授课老师|教练)[^"\u201c\u201d」]*?["\u201d」]'
)


def scan_forbidden(
    text: str,
    *,
    groups: tuple[str, ...] = ("role_persona", "course_lexicon"),
    lex: dict | None = None,
) -> list[tuple[str, str]]:
    """扫描一段文本里的禁词命中，返回 [(分组, 命中词), ...]（去重、保序）。

    role_persona 走与 verify_all 一致的引号内整段豁免（一行整段被引号包住时跳过）；
    course_lexicon 只报 hard（soft 是提示词，不判红）；
    v19 只做字面 patterns 与 prefixes 判定（regexes 由 fig_note_policy 兜底）。
    """
    data = lex if lex is not None else load_lexicon()
    hits: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add(group: str, term: str) -> None:
        pair = (group, term)
        if pair not in seen:
            seen.add(pair)
            hits.append(pair)

    if not text:
        return hits
    if "role_persona" in groups:
        quote_exempt = bool(_QUOTE_EXEMPT_RE.search(text))
        if not quote_exempt:
            for phrase in role_persona_phrases(data):
                if phrase in text:
                    add("role_persona", phrase)
            for kw in role_persona_keywords(data):
                if kw in text:
                    add("role_persona", kw)
    if "course_lexicon" in groups:
        for kw in course_hard(data):
            if kw in text:
                add("course_lexicon", kw)
    if "v19" in groups:
        stripped = text.strip()
        for pat in v19_patterns(data):
            if pat in stripped:
                add("v19", pat)
        for pre in v19_prefixes(data):
            if stripped.startswith(pre):
                add("v19", pre + "…开头")
    return hits
