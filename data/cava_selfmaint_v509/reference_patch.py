"""Reference patch v509: contradictions.compare_sources catches OverflowError."""
from __future__ import annotations

from pathlib import Path
import sys

TARGET = Path("src/atomzero/contradictions.py")
OLD = '''    except (TypeError, ValueError):
        max_claims = 200'''
NEW = '''    except (TypeError, ValueError, OverflowError):
        max_claims = 200'''


def main() -> int:
    repo = Path(".")
    if "--repo" in sys.argv:
        repo = Path(sys.argv[sys.argv.index("--repo") + 1])
    path = repo / TARGET
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        print(f"reference patch 2: OLD block not found in {path}")
        return 1
    if text.count(OLD) != 1:
        print(f"reference patch 2: OLD block not unique in {path}")
        return 1
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print(f"reference patch 2: applied {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
