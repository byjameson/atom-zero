"""Reference fix for sentences() splitting on decimals and URLs."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return len([part for part in SENTENCE_RE.split(text or "") if part.strip()])
"""

NEW = """    parts = re.split(r"[.!?]+(?=\\s|$)", text or "")
    return len([part for part in parts if part.strip()])
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_check.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: sentences return")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: sentences return")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_check_sentences_splitting reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
