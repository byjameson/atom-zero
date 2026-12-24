"""Reference patch v500: curiosity gap_count catches OverflowError."""
from pathlib import Path
import sys

TARGET = Path("src/atomzero/curiosity.py")
OLD = """        try:
            return int(gap.get("count", 1))
        except (TypeError, ValueError):
            return 1
"""
NEW = """        try:
            return int(gap.get("count", 1))
        except (TypeError, ValueError, OverflowError):
            return 1
"""


def main(repo):
    path = Path(repo) / TARGET
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        print("reference patch 1: OLD block not found in", path)
        return 1
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print("reference patch 1: applied", path)
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--repo" in argv:
        repo = argv[argv.index("--repo") + 1]
    else:
        repo = argv[0] if argv and not argv[0].startswith("-") else "."
    sys.exit(main(repo))
