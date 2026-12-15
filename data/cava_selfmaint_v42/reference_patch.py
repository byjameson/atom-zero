"""Reference fix for the v42 selector-echo issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = ('    body = textwrap.dedent(_fenced_body(raw).replace("\\ufeff", "")'
       ').strip()\n')
NEW = ('    lines = [line for line in _fenced_body(raw).splitlines()\n'
       '             if not line.strip().startswith("find:")]\n'
       '    body = textwrap.dedent("\\n".join(lines).replace("\\ufeff", ""))'
       '.strip()\n')


def apply(repo: Path) -> None:
    path = repo / "research" / "cava_function_agent.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: extract_region_block body")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v42 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
