"""Build the self-contained Kaggle T4 teacher kernel for the frozen v37 tasks.

The generated ``kaggle/terminal_v37_teacher/teacher.py`` embeds all frozen task
files (buggy.py, test_buggy.py, fixed.py) directly, so the kernel has no
dataset dependency.  ``fixed.py`` is embedded for provenance only; it is never
written into the teacher sandbox.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = Path(__file__).resolve().parent / "terminal_v37_teacher"
TASKS_ROOT = ROOT / "data" / "terminal_tool_v37" / "tasks"
TEMPLATE = Path(__file__).with_name("build_terminal_v37_teacher_template.py")
MARKER = "TASKS = {}  # injected"

META = {
    "id": "gkhanava/atom-zero-v37-teacher-7b-inspect",
    "title": "atom-zero-v37-teacher-7b-inspect",
    "code_file": "teacher.py",
    "language": "python",
    "kernel_type": "script",
    "is_private": True,
    "enable_gpu": True,
    "enable_internet": True,
    "dataset_sources": [],
    "competition_sources": [],
    "kernel_sources": [],
}


def main() -> int:
    tasks: dict[str, dict[str, str]] = {}
    for directory in sorted(TASKS_ROOT.iterdir()):
        if not directory.is_dir():
            continue
        files = {}
        for filename in ("buggy.py", "test_buggy.py", "fixed.py"):
            path = directory / filename
            if not path.is_file():
                raise SystemExit(f"missing {path}")
            files[filename] = path.read_text(encoding="utf-8")
        tasks[directory.name] = files
    if not tasks:
        raise SystemExit(f"no tasks under {TASKS_ROOT}")

    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count(MARKER) != 1:
        raise SystemExit(f"expected exactly one {MARKER!r} marker")
    embedded = json.dumps(tasks, indent=2, ensure_ascii=False)
    source = template.replace(MARKER, "TASKS = " + embedded)

    bundle = hashlib.sha256(
        json.dumps(tasks, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    KERNEL.mkdir(parents=True, exist_ok=True)
    (KERNEL / "teacher.py").write_text(
        source, encoding="utf-8", newline="\n")
    (KERNEL / "kernel-metadata.json").write_text(
        json.dumps(META, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"tasks: {sorted(tasks)}")
    print(f"bundle_sha256: {bundle}")
    print(f"wrote: {KERNEL / 'teacher.py'}")
    print(f"wrote: {KERNEL / 'kernel-metadata.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
