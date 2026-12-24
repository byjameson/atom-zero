"""Reference patch v504: skill_tools.date_offset catches boundary OverflowError."""
from pathlib import Path
import sys

TARGET = Path("src/atomzero/skill_tools.py")
OLD = """    result = base + timedelta(days=max(-100000, min(100000, days + 7 * weeks)))
    if not (MIN_DATE <= result <= MAX_DATE):
        raise SkillToolError("date out of range")
"""
NEW = """    try:
        result = base + timedelta(days=max(-100000, min(100000, days + 7 * weeks)))
    except OverflowError as exc:
        raise SkillToolError("date out of range") from exc
    if not (MIN_DATE <= result <= MAX_DATE):
        raise SkillToolError("date out of range")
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
