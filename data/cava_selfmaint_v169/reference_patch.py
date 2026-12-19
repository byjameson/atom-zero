"""Reference fix for year-only mentions beside a full date."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        for sentence in _sentences(item.get("chunk", "")):
            matches = date_matches(sentence)
            if matches:
                for match in matches:
                    events.append(_event(item, match["date"], "day",
                                         sentence))
                continue
            for year in sorted(set(YEAR_RE.findall(sentence))):
                events.append(_event(item, year, "year", sentence))
"""

NEW = """        for sentence in _sentences(item.get("chunk", "")):
            matches = date_matches(sentence)
            spans = [(match["start"], match["end"]) for match in matches]
            for match in matches:
                events.append(_event(item, match["date"], "day", sentence))
            for found in YEAR_RE.finditer(sentence):
                if any(start <= found.start() < end
                       for start, end in spans):
                    continue
                events.append(_event(item, found.group(0), "year",
                                     sentence))
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/timeline.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: sentence event loop")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: sentence event loop")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("timeline_year_with_full_date reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
