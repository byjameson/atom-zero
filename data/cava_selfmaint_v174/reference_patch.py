"""Reference fix for long-number formatting in contradictions."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def _plain_number(value: Decimal) -> str:
    if value == value.to_integral_value():
        return str(value.quantize(Decimal(1)))
    return format(value.normalize(), "f")
'''

NEW_FUNCTION = '''def _plain_number(value: Decimal) -> str:
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/contradictions.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: _plain_number")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: _plain_number")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("contradictions_long_number reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
