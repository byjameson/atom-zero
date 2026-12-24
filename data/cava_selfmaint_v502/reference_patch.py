"""Reference patch v502: plan_audit converts deep JSON RecursionError."""
from pathlib import Path
import sys

TARGET = Path("src/atomzero/plan_audit.py")
OLD = """    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
"""
NEW = """    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except RecursionError as exc:
        raise ValueError("session memory is not valid JSON") from exc
    if not isinstance(data, dict):
"""


def main(repo):
    path = Path(repo) / TARGET
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        print("reference patch 3: OLD block not found in", path)
        return 1
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print("reference patch 3: applied", path)
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--repo" in argv:
        repo = argv[argv.index("--repo") + 1]
    else:
        repo = argv[0] if argv and not argv[0].startswith("-") else "."
    sys.exit(main(repo))
