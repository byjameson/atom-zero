"""Reference fix for prepared recall_router city sentence boundary."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '                facts["city"] = _clean(match.group(1))\n'
)

NEW = r'''                facts["city"] = _clean(
                    re.split(r"\.\s+", match.group(1), maxsplit=1)[0])
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/recall_router.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: _facts city assignment")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: _facts city assignment")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("recall_city_sentence_boundary reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
