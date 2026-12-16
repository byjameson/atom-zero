"""Reference fix for prepared version_diff changed-count rendering."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '    lines = [\n'
    '        f"Document diff: {report[\'old_label\']} -> {report[\'new_label\']}",\n'
    '        f"similarity {summary[\'similarity\']:.3f}; "\n'
    '        f"+{summary[\'added\']} -{summary[\'removed\']} "\n'
    '        f"~{summary[\'changed\']} = {summary[\'unchanged\']}",\n'
    '    ]\n'
)

NEW = (
    '    lines = [\n'
    '        f"Document diff: {report[\'old_label\']} -> {report[\'new_label\']}",\n'
    '        f"similarity {summary[\'similarity\']:.3f}; "\n'
    '        f"+{summary[\'added\']} -{summary[\'removed\']} "\n'
    '        f"~{len(report[\'changes\'][\'changed\'])} = "\n'
    '        f"{summary[\'unchanged\']}",\n'
    '    ]\n'
)


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/version_diff.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: _render changed summary line")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: _render changed summary line")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("version_diff_render_changed_count reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
