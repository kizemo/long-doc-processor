#!/usr/bin/env python3
"""validate_skill.py — 静态校验 skill 内部一致性。

Usage:
    python validate_skill.py <skill_root>

校验项（对应 qa-gates.md 第 10.4 节）：
1. frontmatter 可解析
2. name 与目录名一致（小写、连字符）
3. description 以 'Use when' / 'Load when' 开头（skill-forge 路由触发器前缀）
4. 根 SKILL.md 正文加载层 ≤ MAX_SKILL_BODY_TOKENS（v5.19.0 skill-forge 标准：
   CJK 约 1 token/字、其余 3.5 字符/token，加载层预算 5000，与 skill-forge 同口径）
5. 所有 references/ 中的 markdown 内部链接在文件树中存在（代码围栏与行内代码里的示例链接豁免）
6. evals/*.json 可解析
7. scripts/*.py 可编译（SyntaxWarning 也判失败，如非法转义序列）
8. 报告 Codex 与 Claude 部署副本是否一致（若两者均存在；只比技能载荷：
   SKILL.md/README.md/task.md + references/ + scripts/ + tests/，
   排除 docs/ history/ handoff-* 等仓库级文件；换行 CRLF/LF 视为相同）
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import warnings
from pathlib import Path

MAX_SKILL_BODY_TOKENS = 5000

# 部署点也带的技能载荷（v5.20：--compare 只比这些，仓库级文件不参与对比）
SKILL_PAYLOAD_FILES = ("SKILL.md", "README.md", "task.md")
SKILL_PAYLOAD_DIRS = ("references", "scripts", "tests")


def _skill_payload_files(root: Path) -> list[Path]:
    """返回 root 下技能载荷的相对路径（排除 __pycache__ / .pytest_cache）。"""
    out: list[Path] = []
    for name in SKILL_PAYLOAD_FILES:
        p = root / name
        if p.is_file():
            out.append(Path(name))
    for d in SKILL_PAYLOAD_DIRS:
        base = root / d
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            if "__pycache__" in p.parts or ".pytest_cache" in p.parts:
                continue
            out.append(p.relative_to(root))
    return sorted(out)


def _norm_newlines(data: bytes) -> bytes:
    """换行归一：部署点可能是 CRLF（Windows 拷贝），内容同源即视为一致。"""
    return data.replace(b"\r\n", b"\n")


def estimate_body_tokens(text: str) -> int:
    """与 skill-forge 一致的粗估：CJK ≈ 1 token/字，其余 ≈ 3.5 字符/token。"""
    cjk = sum(1 for c in text if "\u2e80" <= c <= "\u9fff" or "\uff00" <= c <= "\uffef")
    other = len(text) - cjk
    return round(cjk + other / 3.5)


def strip_code_for_links(text: str) -> str:
    """去掉围栏代码块与行内代码，避免把示例 `[text](url)` 当死链（v5.16）。"""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"~~~.*?~~~", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    return text


def parse_frontmatter(text: str) -> dict[str, str] | None:
    m = re.match(r"^---\n(.+?)\n---\n", text, re.S)
    if not m:
        return None
    block = m.group(1)
    result: dict[str, str] = {}
    current_key: str | None = None
    current_list: list[str] | None = None
    for line in block.splitlines():
        if line.startswith("  - ") and current_key is not None:
            if current_list is None:
                current_list = []
            current_list.append(line[4:].strip())
            result[current_key] = "\n".join(current_list)
            continue
        if ":" in line and not line.startswith(" "):
            key, _, value = line.partition(":")
            current_key = key.strip()
            current_list = None
            result[current_key] = value.strip()
    return result


def check_skill(root: Path) -> list[str]:
    issues: list[str] = []
    skill_md = root / "SKILL.md"
    if not skill_md.exists():
        return [f"SKILL.md not found in {root}"]
    text = skill_md.read_text(encoding="utf-8")
    fm = parse_frontmatter(text)
    if not fm:
        issues.append("frontmatter not parseable")
        return issues
    name = fm.get("name", "")
    desc = fm.get("description", "")
    dir_name = root.name

    # 2
    if name != dir_name:
        issues.append(f"name '{name}' != directory '{dir_name}'")
    if not re.match(r"^[a-z][a-z0-9\-]*$", name):
        issues.append(f"name '{name}' not lowercase-hyphen")

    # 3
    if not desc.lower().startswith(("load when", "use when")):
        issues.append("description does not start with 'Use when' or 'Load when'")

    # 4
    body = text.split("---", 2)[-1] if text.count("---") >= 2 else text
    approx_tokens = estimate_body_tokens(body)
    if approx_tokens > MAX_SKILL_BODY_TOKENS:
        issues.append(
            f"SKILL.md body ~{approx_tokens} tokens exceeds {MAX_SKILL_BODY_TOKENS}"
        )

    # 5
    refs_dir = root / "references"
    md_files = list(refs_dir.rglob("*.md"))
    for md in md_files:
        body = strip_code_for_links(md.read_text(encoding="utf-8", errors="ignore"))
        for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", body):
            if link.startswith(("http://", "https://", "#", "data:")):
                continue
            target = (md.parent / link).resolve()
            if not target.exists():
                issues.append(f"{md.relative_to(root)}: broken link {link}")

    # 6
    evals_dir = root / "evals"
    for json_file in evals_dir.glob("*.json"):
        try:
            json.loads(json_file.read_text(encoding="utf-8"))
        except Exception as exc:
            issues.append(f"{json_file.relative_to(root)}: invalid JSON: {exc}")

    # 7（v5.20：SyntaxWarning 也判失败，非法转义序列属语法级问题）
    scripts_dir = root / "scripts"
    for py in scripts_dir.glob("*.py"):
        try:
            # 用 utf-8-sig 剥离 BOM，与 Python 运行时行为一致
            src_text = py.read_text(encoding="utf-8-sig")
            with warnings.catch_warnings():
                warnings.simplefilter("error", SyntaxWarning)
                compile(src_text, str(py), "exec")
        except (SyntaxError, SyntaxWarning) as exc:
            issues.append(f"{py.relative_to(root)}: {type(exc).__name__}: {exc}")

    return issues


def check_deployment_consistency(codex: Path, claude: Path) -> list[str]:
    issues: list[str] = []
    if not codex.exists():
        return [f"Codex deployment missing: {codex}"]
    if not claude.exists():
        return [f"Claude deployment missing: {claude}"]
    # v5.20：只比技能载荷（仓库根含 docs/history/handoff/.git 等仓库级文件，
    # 全量 rglob 会报几百条 "Claude missing" 的历史假 FAIL）
    rel_files = _skill_payload_files(codex)
    claude_files = set(_skill_payload_files(claude))
    for rel in rel_files:
        cp = codex / rel
        lp = claude / rel
        if rel not in claude_files:
            issues.append(f"Claude missing: {rel.as_posix()}")
            continue
        if _norm_newlines(cp.read_bytes()) != _norm_newlines(lp.read_bytes()):
            issues.append(f"content differs: {rel.as_posix()}")
    return issues


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python validate_skill.py <skill_root> [--compare <other_root>]", file=sys.stderr)
        return 2
    root = Path(argv[1]).resolve()
    issues = check_skill(root)
    if "--compare" in argv:
        idx = argv.index("--compare")
        if idx + 1 < len(argv):
            other = Path(argv[idx + 1]).resolve()
            issues.extend(check_deployment_consistency(root, other))
    if issues:
        for i in issues:
            print(f"FAIL: {i}")
        return 1
    print(f"OK: {root} passed all checks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))