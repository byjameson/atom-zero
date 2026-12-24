"""Reference fix for v499: chat_human._normalize_tags malformed containers."""
import argparse
from pathlib import Path

OLD = '''    if values is None:
        return []
    if isinstance(values, str):
        values = values.split(",")
    tags = []
'''

NEW = '''    if values is None:
        return []
    if isinstance(values, str):
        values = values.split(",")
    elif isinstance(values, (dict, bytes, bytearray)):
        raise ValueError(
            "tags must use letters, numbers, - or _ (max 24 chars)")
    try:
        values = list(values)
    except TypeError as exc:
        raise ValueError(
            "tags must use letters, numbers, - or _ (max 24 chars)") from exc
    tags = []
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    args = parser.parse_args()
    path = Path(args.repo) / "src" / "atomzero" / "chat_human.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found in chat_human.py")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print("patched chat_human.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
