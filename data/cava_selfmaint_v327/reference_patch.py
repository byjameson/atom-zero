"""Reference fix for instruction_repair._exact_words_candidate double quotes.

Target: src/atomzero/instruction_repair.py:_exact_words_candidate lines
153:160. The repair scanned only single-quoted phrases, although prompts and
parse_check accept double-quoted target phrases too. The candidate now scans
both quote styles and normalizes the captured phrase.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    count = _int_value(check, "count")
    if count is None or count <= 0:
        return []
    for match in _QUOTED_PHRASE_RE.finditer(prompt or ""):
        phrase = " ".join(match.group(1).split())
        if phrase and len(_words(phrase)) == count:
            return [phrase]
    return []
'''

NEW_BLOCK = r'''    count = _int_value(check, "count")
    if count is None or count <= 0:
        return []
    quoted = re.compile(
        r"(?<![\w])(?:\"([^\"\n]{1,300})\"|'([^'\n]{1,300})')(?![\w])")
    for match in quoted.finditer(prompt or ""):
        raw = match.group(1) if match.group(1) is not None else match.group(2)
        phrase = " ".join((raw or "").split())
        if phrase and len(_words(phrase)) == count:
            return [phrase]
    return []
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_repair.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            "anchor not unique: instruction_repair._exact_words_candidate "
            f"count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_repair._exact_words_candidate quote fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
