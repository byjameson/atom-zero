"""Reference fix for the v22 adapter-promotion datetime stamp issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '    stamp = now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())\n'

NEW = '''    stamp = (now.strftime("%Y-%m-%dT%H:%M:%SZ")
             if hasattr(now, "strftime")
             else str(now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
'''


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "adapter_candidates.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: promote_candidate stamp")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v22 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
