"""Reference fix for _has prefix-matching very short stems."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return any(token.startswith(stem) for token in tokens
               for stem in stems)
"""

NEW = """    return any(token == stem or (len(stem) >= 3 and token.startswith(stem))
               for token in tokens
               for stem in stems)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/safety.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: _has return")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: _has return")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("safety_has_short_stem_prefix reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
