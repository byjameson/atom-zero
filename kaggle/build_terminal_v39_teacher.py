"""Build the self-contained v39 Kaggle teacher kernel from the v38 source."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = Path(__file__).resolve().parent / "terminal_v39_teacher"
TASKS_ROOT = ROOT / "data" / "terminal_tool_v39" / "tasks"
SOURCE = Path(__file__).with_name("terminal_v38_teacher") / "teacher.py"

DOCSTRING = '''"""Kaggle T4 teacher run for the frozen v39 terminal tasks.

Sixteen fresh code-repair tasks are embedded directly. The proven v38
forced-inspection harness is reused: Qwen/Qwen2.5-Coder-7B-Instruct in 4-bit
nf4 (fallback: Qwen/Qwen2.5-Coder-3B-Instruct only if the 7B cannot load),
``cat buggy.py`` plus ``cat test_buggy.py`` as seeded setup observations, one
fenced bash command per turn, an 8-turn limit, a 30 second command timeout and
a hidden pytest run after every turn. Every trajectory, including failures, is
kept. The kernel needs no dataset.
"""'''

META = {
    "id": "gkhanava/atom-zero-v39-teacher-7b-inspect",
    "title": "atom-zero-v39-teacher-7b-inspect",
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

    source = SOURCE.read_text(encoding="utf-8")
    if not source.startswith('"""'):
        raise SystemExit("v38 source does not start with a docstring")
    source = re.sub(r'^""".*?"""', DOCSTRING, source, count=1, flags=re.S)
    embedded = json.dumps(tasks, indent=2, ensure_ascii=False)
    pattern = r"TASKS = \{.*?\n\}\nTASK_BUNDLE_SHA256"
    replacement = "TASKS = " + embedded + "\nTASK_BUNDLE_SHA256"
    source, count = re.subn(pattern, lambda _: replacement, source, count=1,
                            flags=re.S)
    if count != 1:
        raise SystemExit("could not replace the embedded TASKS block")
    for required in ("SEED_INSPECT", "MAX_TURNS = 8",
                     "COMMAND_TIMEOUT = 30",
                     "Qwen/Qwen2.5-Coder-7B-Instruct"):
        if required not in source:
            raise SystemExit(f"missing required harness piece: {required}")

    bundle = hashlib.sha256(
        json.dumps(tasks, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    KERNEL.mkdir(parents=True, exist_ok=True)
    (KERNEL / "teacher.py").write_text(
        source, encoding="utf-8", newline="\n")
    (KERNEL / "kernel-metadata.json").write_text(
        json.dumps(META, indent=2) + "\n", encoding="utf-8", newline="\n")
    size = (KERNEL / "teacher.py").stat().st_size
    print(f"tasks: {len(tasks)}")
    print(f"names: {sorted(tasks)}")
    print(f"bundle_sha256: {bundle}")
    print(f"teacher.py bytes: {size}")
    print(f"wrote: {KERNEL / 'teacher.py'}")
    print(f"wrote: {KERNEL / 'kernel-metadata.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
