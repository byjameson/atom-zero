"""Reference fix for CitationGate.__init__ explicit calibration overflow.

Target: src/atomzero/citation_gate.py:CitationGate.__init__ (lines 97-137 at
current HEAD; bug region lines 116-121). An explicit calibration object with a
huge integer threshold (valid JSON-derived Python int, e.g. 10**400) makes
_normalize_calibration's tuple(float(value) ...) raise OverflowError. The
constructor only catches ValueError/TypeError, so the whole gate construction
crashes instead of treating the explicit calibration as invalid and falling
back to the env calibration/default profile like other invalid explicit
calibrations. Catch OverflowError too.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        if calibration_data is not None:
            try:
                self.x, self.y = _normalize_calibration(calibration_data)
                profile_label = "custom"
            except (ValueError, TypeError):
                calibration_data = None
'''

NEW_BLOCK = '''        if calibration_data is not None:
            try:
                self.x, self.y = _normalize_calibration(calibration_data)
                profile_label = "custom"
            except (ValueError, TypeError, OverflowError):
                calibration_data = None
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/citation_gate.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: CitationGate.__init__ except tuple")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: CitationGate.__init__ except tuple")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("CitationGate.__init__ OverflowError calibration fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
