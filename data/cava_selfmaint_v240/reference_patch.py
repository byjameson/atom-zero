"""Reference fix for reliability.summarize rounded status consistency.

Target: src/atomzero/reliability.py:summarize (lines 285:302 at HEAD 9b15e2b8).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        ratio = _support_ratio(row["supported"], row["weak"], row["claims"])
        row["support_ratio"] = round(ratio, 4)
        row["status"] = _status(ratio)
        sources.append(row)

    totals = {
        "sources": len(sources),
        "observations": sum(row["observations"] for row in sources),
        "supported": sum(row["supported"] for row in sources),
        "weak": sum(row["weak"] for row in sources),
        "unsupported": sum(row["unsupported"] for row in sources),
        "claims": sum(row["claims"] for row in sources),
        "conflicts": sum(row["conflicts"] for row in sources),
    }
    total_ratio = _support_ratio(
        totals["supported"], totals["weak"], totals["claims"])
    totals["support_ratio"] = round(total_ratio, 4)
    totals["status"] = _status(total_ratio)
'''

NEW_BLOCK = '''        ratio = _support_ratio(row["supported"], row["weak"], row["claims"])
        row["support_ratio"] = round(ratio, 4)
        row["status"] = _status(row["support_ratio"])
        sources.append(row)

    totals = {
        "sources": len(sources),
        "observations": sum(row["observations"] for row in sources),
        "supported": sum(row["supported"] for row in sources),
        "weak": sum(row["weak"] for row in sources),
        "unsupported": sum(row["unsupported"] for row in sources),
        "claims": sum(row["claims"] for row in sources),
        "conflicts": sum(row["conflicts"] for row in sources),
    }
    total_ratio = _support_ratio(
        totals["supported"], totals["weak"], totals["claims"])
    totals["support_ratio"] = round(total_ratio, 4)
    totals["status"] = _status(totals["support_ratio"])
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/reliability.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: reliability rounded status")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: reliability rounded status")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("reliability rounded-status fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
