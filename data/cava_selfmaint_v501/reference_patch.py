"""Reference patch v501: calibrate bound conversion catches OverflowError."""
from pathlib import Path
import sys

TARGET = Path("src/atomzero/calibrate.py")
OLD = """        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid {name}: {value!r}") from exc
"""
NEW = """        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"invalid {name}: {value!r}") from exc
"""


def main(repo):
    path = Path(repo) / TARGET
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        print("reference patch 2: OLD block not found in", path)
        return 1
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print("reference patch 2: applied", path)
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--repo" in argv:
        repo = argv[argv.index("--repo") + 1]
    else:
        repo = argv[0] if argv and not argv[0].startswith("-") else "."
    sys.exit(main(repo))
