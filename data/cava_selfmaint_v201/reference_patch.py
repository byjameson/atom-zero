"""Reference fix for skills execute_skill empty-message provider failure.

Target: src/atomzero/skills.py:execute_skill (top-level function),
complete return statement on 1-based lines 228:229 at HEAD 2f7a4c05.

``execute_skill`` stored ``provider_error = str(exc)``.  For exceptions whose
``str()`` is empty (``RuntimeError()``, ``ValueError()``, ``TimeoutError()``),
the result still says ``Skill provider failed:`` in ``reply`` but carries an
empty ``provider_error``.  ``_emit`` therefore reports ``ok: true`` and exit
code 0, and ``execute_chain`` drops the failure from its summary.  Use the
exception class name as a non-empty fallback for both the reply and the error
field; successful, template, missing-provider and no-answer results are
unchanged.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        return {"reply": f"Skill provider failed: {exc}", "provider_error":
                str(exc), **base}
'''

NEW_BLOCK = '''        failure = str(exc) or type(exc).__name__
        return {"reply": f"Skill provider failed: {failure}",
                "provider_error": failure, **base}
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/skills.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: execute_skill provider failure")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: execute_skill provider failure")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("skills execute_skill empty-message provider fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
