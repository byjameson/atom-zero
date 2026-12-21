"""Reference fix for audit.main invalid --aisc-path SystemExit handling.

Target: src/atomzero/audit.py:main
(lines 116:191 at base; bug lines 140:146 and 153:158).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_COVERAGE = '''        try:
            from atomzero.aisc_coverage import coverage_report
            report = coverage_report(specs, args.aisc_path)
        except RuntimeError as exc:
            print(str(exc), file=sys.stderr)
            return 2
'''

NEW_COVERAGE = '''        try:
            from atomzero.aisc_coverage import coverage_report
            report = coverage_report(specs, args.aisc_path)
        except (RuntimeError, SystemExit) as exc:
            print(str(exc), file=sys.stderr)
            return 2
'''

OLD_AUDIT = '''    try:
        results = run_audit(
            specs, args.aisc_path, args.strict, args.require_calibration)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
'''

NEW_AUDIT = '''    try:
        results = run_audit(
            specs, args.aisc_path, args.strict, args.require_calibration)
    except (RuntimeError, SystemExit) as exc:
        print(str(exc), file=sys.stderr)
        return 2
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/audit.py"
    text = path.read_text(encoding="utf-8-sig")
    for old, new, label in (
            (OLD_COVERAGE, NEW_COVERAGE, "audit main coverage branch"),
            (OLD_AUDIT, NEW_AUDIT, "audit main run_audit branch")):
        if old not in text:
            raise SystemExit(f"anchor not found: {label}")
        if text.count(old) != 1:
            raise SystemExit(f"anchor not unique: {label}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("audit main invalid aisc path SystemExit handling fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
