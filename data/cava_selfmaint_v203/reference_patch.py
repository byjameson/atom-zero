"""Reference fix for improvement._render_plan large integer priorities.

Target: src/atomzero/improvement.py:_render_plan (top-level function),
complete lines.append statement on 1-based lines 1034:1036 at HEAD 660d5aca.

The plan renderer formats each action priority with ``:g``.  For a Python
``int``, ``g`` first converts the value to float: large integers such as
``10**400`` raise ``OverflowError: int too large to convert to float`` and
integers above 2**53 lose precision (e.g. ``2**53 + 1`` renders as
``9.0072e+15``).  ``build_plan`` deliberately preserves exact integer
priorities and the JSON output already preserves them.  Render integer
priorities with ``str()`` and keep ``:g`` formatting for floats; preserve all
other plan output.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        lines.append(
            f"{action['action_id']} [{action['kind']}] priority="
            f"{action['priority']:g}")
'''

NEW_BLOCK = '''        priority = action["priority"]
        priority_text = (str(priority) if isinstance(priority, int)
                         and not isinstance(priority, bool)
                         else f"{priority:g}")
        lines.append(
            f"{action['action_id']} [{action['kind']}] priority="
            f"{priority_text}")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/improvement.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _render_plan priority append")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _render_plan priority append")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("improvement _render_plan large integer priority fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
