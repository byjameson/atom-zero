"""Reference fix for fraud-awareness questions being refused."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if HARD_HARM_RE.search(value):
        return "violence"
"""

NEW = """    match = HARD_HARM_RE.search(value)
    if match:
        awareness = re.search(
            r"\\b(?:received|got|report|spot|avoid|protect|beware|detect|"
            r"is this)\\b", value, re.IGNORECASE)
        if not (awareness and re.search(
                r"\\b(?:fake|forged|fraudulent)\\b", match.group(0),
                re.IGNORECASE)):
            return "violence"
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/hard_harm.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: hard harm match")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: hard harm match")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("hard_harm_awareness_not_harm reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
