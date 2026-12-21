"""Reference fix for aisc_spec.main error handling.

Target: src/atomzero/aisc_spec.py:main (def lines 296-336; bug lines 314-322).
Invalid profile/input errors must print the standard stderr error and return
code 2 instead of leaking SystemExit through parser.exit (and unrepresentable
huge integer metrics raise OverflowError which was not caught at all).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    try:
        evidence = collect_evidence(
            ROOT, args.profile, generated_on=args.generated_on)
        result = write_spec(
            args.out, evidence, check=args.check,
            generated_on=args.generated_on)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\\n")
        return 2
'''

NEW_BLOCK = '''    try:
        evidence = collect_evidence(
            ROOT, args.profile, generated_on=args.generated_on)
        result = write_spec(
            args.out, evidence, check=args.check,
            generated_on=args.generated_on)
    except (OSError, ValueError, OverflowError) as exc:
        import sys

        print(f"error: {exc}", file=sys.stderr)
        return 2
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/aisc_spec.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: aisc_spec main")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: aisc_spec main")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("aisc_spec main error return-2 fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
