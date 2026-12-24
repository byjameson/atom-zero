"""Reference patch v507: teacher_provider catches nonfinite timeout OverflowError."""
from pathlib import Path
import sys

TARGET = Path("src/atomzero/teacher_provider.py")
OLD = """        try:
            self.timeout = max(1, min(int(timeout), 300))
        except (TypeError, ValueError) as exc:
            raise TeacherProviderError(
                "teacher timeout must be an integer") from exc
"""
NEW = """        try:
            self.timeout = max(1, min(int(timeout), 300))
        except (TypeError, ValueError, OverflowError) as exc:
            raise TeacherProviderError(
                "teacher timeout must be an integer") from exc
"""


def main(repo):
    path = Path(repo) / TARGET
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        print("reference patch 4: OLD block not found in", path)
        return 1
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print("reference patch 4: applied", path)
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--repo" in argv:
        repo = argv[argv.index("--repo") + 1]
    else:
        repo = argv[0] if argv and not argv[0].startswith("-") else "."
    sys.exit(main(repo))
