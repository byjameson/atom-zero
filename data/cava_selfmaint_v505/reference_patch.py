"""Reference patch v505: recall_router._facts ignores determiner switch candidates."""
from pathlib import Path
import sys

TARGET = Path("src/atomzero/recall_router.py")
OLD = """        for pattern in _LANG_SWITCH:
            match = pattern.search(turn)
            if match:
                language_switched = _clean(match.group(1))
                break
"""
NEW = """        for pattern in _LANG_SWITCH:
            match = pattern.search(turn)
            if match:
                candidate = _clean(match.group(1))
                if candidate.lower() in _NOT_A_LANGUAGE:
                    continue
                language_switched = candidate
                break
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
