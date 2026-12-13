"""Build the self-contained v38 Kaggle 7B forced-inspection teacher kernel."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = Path(__file__).resolve().parent / "terminal_v38_teacher"
TASKS_ROOT = ROOT / "data" / "terminal_tool_v38" / "tasks"
TEMPLATE = Path(__file__).with_name("build_terminal_v37_teacher_template.py")
MARKER = "TASKS = {}  # injected"

DOCSTRING = '''"""Kaggle T4 teacher run for the frozen v38 terminal tasks.

Sixteen fresh code-repair tasks are embedded directly. The stronger teacher is
Qwen/Qwen2.5-Coder-7B-Instruct loaded in 4-bit nf4 (fallback:
Qwen/Qwen2.5-Coder-3B-Instruct only if the 7B cannot load).  Each task starts as
a disposable directory containing only buggy.py and test_buggy.py, and
``cat buggy.py`` plus ``cat test_buggy.py`` are executed as the seeded setup
observations before the first teacher turn.  Every turn must be exactly one
fenced bash command, commands run locally with a 30 second timeout, and a hidden
pytest run after every turn records whether the tests pass.  Every trajectory,
including failures, is kept.  The kernel needs no dataset.
"""'''

META = {
    "id": "gkhanava/atom-zero-v38-teacher-7b-inspect",
    "title": "atom-zero-v38-teacher-7b-inspect",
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
    if len(tasks) != 16:
        raise SystemExit(f"expected 16 tasks, found {len(tasks)}")

    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count(MARKER) != 1:
        raise SystemExit(f"expected exactly one {MARKER!r} marker")
    if not template.startswith('"""'):
        raise SystemExit("template does not start with a docstring")
    source = re.sub(r'^""".*?"""', DOCSTRING, template, count=1, flags=re.S)
    embedded = json.dumps(tasks, indent=2, ensure_ascii=False)
    source = source.replace(MARKER, "TASKS = " + embedded)
    if "TASKS = {}  # injected" in source:
        raise SystemExit("task marker was not replaced")
    if "SEED_INSPECT" not in source:
        raise SystemExit("seeded inspection is missing from the template")

    bundle = hashlib.sha256(
        json.dumps(tasks, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    KERNEL.mkdir(parents=True, exist_ok=True)
    (KERNEL / "teacher.py").write_text(
        source, encoding="utf-8", newline="\n")
    (KERNEL / "kernel-metadata.json").write_text(
        json.dumps(META, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"tasks: {len(tasks)}")
    print(f"names: {sorted(tasks)}")
    print(f"bundle_sha256: {bundle}")
    print(f"wrote: {KERNEL / 'teacher.py'}")
    print(f"wrote: {KERNEL / 'kernel-metadata.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
