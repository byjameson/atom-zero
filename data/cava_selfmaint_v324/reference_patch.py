"""Reference fix for evaluation._command check target escape.

Target: src/atomzero/evaluation.py:_command lines 47:58.
pytest/aisc targets are joined to project_root without a containment check,
so a target such as "../escape.py" or an absolute path outside project_root
runs a test/spec file outside the allowlisted project tree. The fix resolves
both targets and rejects anything not relative to the resolved root.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    if kind == "pytest":
        target = Path(check["target"])
        if not target.is_absolute():
            target = root / target
        return ([sys.executable, "-m", "pytest", str(target), "-q"], root)
    if kind == "aisc":
        base = Path(aisc_path).expanduser().resolve() if aisc_path else root
        target = Path(check["target"])
        if not target.is_absolute():
            target = root / target
        return ([sys.executable, "-m", "aisc", "check",
                 str(target.resolve()), "--strict"], base)
'''

NEW_BLOCK = r'''    if kind == "pytest":
        target = Path(check["target"])
        if not target.is_absolute():
            target = root / target
        target = target.resolve()
        if not target.is_relative_to(root):
            raise ValueError(
                f"check target escapes project root: {check['target']}")
        return ([sys.executable, "-m", "pytest", str(target), "-q"], root)
    if kind == "aisc":
        base = Path(aisc_path).expanduser().resolve() if aisc_path else root
        target = Path(check["target"])
        if not target.is_absolute():
            target = root / target
        target = target.resolve()
        if not target.is_relative_to(root):
            raise ValueError(
                f"check target escapes project root: {check['target']}")
        return ([sys.executable, "-m", "aisc", "check",
                 str(target), "--strict"], base)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/evaluation.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: evaluation._command count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("evaluation._command target containment fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
