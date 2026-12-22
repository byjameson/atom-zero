"""Reference fix for expert_router._score substring marker matching.

Target: src/atomzero/expert_router.py:_score lines 45:53.
_score used plain ``marker in low`` substring checks, so document markers
matched inside longer words ("manual" inside "manually"/"policy" inside
"policyholder") and code weak markers matched inside longer words ("file"
inside "profile", "bug" inside "debug"/"functional"). Those false markers
could route unrelated prose to the document expert. The fix matches each
marker with word boundaries on alphanumeric ends while keeping punctuation
markers such as ".py", "tests:" and "import " working.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    low = (text or "").lower()
    code = sum(3 for marker in CODE_STRONG if marker in low)
    code += sum(1 for marker in CODE_WEAK if marker in low)
    doc = sum(3 for marker in DOC_STRONG if marker in low)
    doc += sum(1 for marker in DOC_WEAK if marker in low)
    math = sum(3 for marker in MATH_STRONG if marker in low)
    if MATH_EXPR.search(low):
        math += 3
    return code, doc, math
'''

NEW_BLOCK = r'''    low = (text or "").lower()
    hit = lambda marker: re.search(
        (r"(?<!\w)" if marker[0].isalnum() else "")
        + re.escape(marker)
        + (r"(?!\w)" if marker[-1].isalnum() else ""), low) is not None
    code = sum(3 for marker in CODE_STRONG if hit(marker))
    code += sum(1 for marker in CODE_WEAK if hit(marker))
    doc = sum(3 for marker in DOC_STRONG if hit(marker))
    doc += sum(1 for marker in DOC_WEAK if hit(marker))
    math = sum(3 for marker in MATH_STRONG if hit(marker))
    if MATH_EXPR.search(low):
        math += 3
    return code, doc, math
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/expert_router.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(f"anchor not unique: _score count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("expert_router._score word-boundary marker fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
