"""post-pass 术语纠错: 基于配套文件驱动的规则级替换

参考 memory:
- feedback_term_context_safe_replace.md: 上下文安全替换
- feedback_lecture_term_correction_workflow.md: 双轨同步范式
- feedback_term_context_safe_replace.md: 规则存 safe_replacements_2.json

v5.3 增量（2026-12-26 三胖_全店布局端到端实测）:
- 默认规则库只放长词 / 带 context 的规则；≤2 字短词且无 context 的规则一律跳过，
  防止「心里→新客」这类无上下文规则把「中心里面」改成「中新客面」
- `--terms <项目词表.json>` 追加项目级词表（显式提供视为人工确认，短词也生效）
- `--no-default-rules` 只加载项目词表，不加载默认库
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, str(Path(__file__).parent))
from utils import read_file_safely, write_file_safely, get_base_dir, log

SHORT_WORD_MAX = 2  # 默认库里 ≤2 字且无 context 的规则视为危险规则


def is_risky_default_rule(rule: dict) -> bool:
    """默认规则库的危险规则：≤2 字且无 context（短词在正常中文中高频出现）。"""
    from_word = str(rule.get('from', '') or '')
    context = str(rule.get('context', '') or '').strip()
    return len(from_word) <= SHORT_WORD_MAX and not context


def _read_rule_file(path: Path) -> list:
    data = json.loads(read_file_safely(path))
    rules = data.get('rules', []) if isinstance(data, dict) else data
    return [r for r in rules
            if isinstance(r, dict) and r.get('from') and r.get('to')]


def load_rules(include_default: bool = True, terms_paths=None,
               default_path: Path | None = None) -> tuple:
    """加载生效规则。返回 (rules, skipped_risky_defaults)。

    - 默认库：跳过 ≤2 字且无 context 的规则（skipped 返回给调用方告警）
    - 项目词表（--terms）：显式提供 ⇒ 视为人工确认，不套用短词过滤
    """
    rules: list = []
    skipped: list = []
    if include_default:
        path = Path(default_path) if default_path else (
            get_base_dir() / 'scripts' / 'safe_replacements_2.json')
        if path.exists():
            for rule in _read_rule_file(path):
                if is_risky_default_rule(rule):
                    skipped.append(rule)
                else:
                    rules.append(rule)
    for tp in (terms_paths or []):
        tp = Path(tp)
        if not tp.exists():
            raise FileNotFoundError(f"项目词表不存在: {tp}")
        rules.extend(_read_rule_file(tp))
    return rules, skipped


def load_safe_replacements() -> list:
    """加载默认规则库（已过滤危险短词规则）。"""
    rules, _ = load_rules(include_default=True)
    return rules


def apply_context_safe_replace(content: str, rules: list) -> tuple:
    """应用上下文安全替换,返回 (新内容, 替换计数)"""
    new_content = content
    counts = {}

    for rule in rules:
        from_word = rule['from']
        to_word = rule['to']
        context = str(rule.get('context', '') or '').strip()

        pattern = re.compile(re.escape(from_word))
        hits = [0]

        def repl(match, _context=context, _to=to_word, _hits=hits):
            # 上下文检查:替换前必须确保 context 关键词在 ±50 字符内
            if _context:
                start = max(0, match.start() - 50)
                end = min(len(match.string), match.end() + 50)
                if _context not in match.string[start:end]:
                    return match.group(0)
            _hits[0] += 1
            return _to

        new_content = pattern.sub(repl, new_content)
        counts[f"{from_word}→{to_word}"] = hits[0]

    return new_content, counts


def post_pass_file(input_path: Path, output_path: Path, rules: list | None = None) -> dict:
    """对单个文件做 post-pass"""
    content = read_file_safely(input_path)
    if rules is None:
        rules = load_safe_replacements()

    new_content, counts = apply_context_safe_replace(content, rules)

    write_file_safely(output_path, new_content)

    log(f"Post-pass: {input_path.name}")
    for k, v in counts.items():
        if v > 0:
            log(f"  {k}: {v} 次替换")

    return counts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='post-pass 术语纠错')
    parser.add_argument('--day', type=int, choices=[1, 2, 3],
                        help='处理技能自带 day{N} 目录下的项目笔记(历史用法)')
    parser.add_argument('--file', type=Path,
                        help='直接处理指定的 md 文件(--day 的通用替代)')
    parser.add_argument('--terms', type=Path, action='append', default=None,
                        help='项目词表 JSON（与 safe_replacements_2.json 同 schema；'
                             '可重复传入，显式提供视为人工确认）')
    parser.add_argument('--no-default-rules', action='store_true',
                        help='不加载默认规则库 safe_replacements_2.json，只用 --terms 项目词表')
    parser.add_argument('--dry-run', action='store_true',
                        help='只报告将要发生的替换,不写文件')
    args = parser.parse_args(argv)

    base = get_base_dir()
    rules, skipped = load_rules(include_default=not args.no_default_rules,
                                terms_paths=args.terms)
    if skipped:
        log("  已跳过默认库危险短词规则 %d 条（≤2 字且无 context）: %s" % (
            len(skipped), ", ".join(f"{r['from']}→{r['to']}" for r in skipped)))

    # ---- 通用模式: 处理任意 md 文件 ----
    if args.file:
        src = Path(args.file)
        if not src.exists():
            log(f"ERROR: 文件不存在: {src}")
            return 1
        content = read_file_safely(src)
        new_content, counts = apply_context_safe_replace(content, rules)
        changed = content != new_content
        log(f"Post-pass: {src.name}  (rules={len(rules)})")
        for k, v in counts.items():
            if v > 0:
                log(f"  {k}: {v} 次替换")
        if not changed:
            log("  无替换发生")
        if args.dry_run:
            log("  [dry-run] 未写文件")
        else:
            write_file_safely(src, new_content)
            log(f"  已写回 {src}")
        return 0

    days = [args.day] if args.day else [1, 2, 3]

    all_counts = {}

    for d in days:
        # 匹配 day{N}/2026-08-XX_天{N}_*.md
        date_str = f"2026-08-{22 + d - 1:02d}"
        pattern = f"{date_str}_天{d}_*.md"
        files = list((base / f'day{d}').glob(pattern))
        if not files:
            log(f"WARNING: day{d} 无笔记文件,跳过")
            continue
        # 取第一个匹配
        f = files[0]
        # 原地更新(写回原文件)
        counts = post_pass_file(f, f, rules=rules)
        all_counts[d] = counts

    log("\n=== Post-pass 总览 ===")
    for d, counts in all_counts.items():
        log(f"Day {d}: {sum(c for c in counts.values() if c > 0)} 处替换")
    return 0


if __name__ == '__main__':
    sys.exit(main())
