"""Reference patch 2: reject malformed owner/name Hub specs."""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()

    path = Path(args.repo) / "src" / "atomzero" / "quickstart.py"
    text = path.read_bytes().decode("utf-8")
    old = "\r\n".join([
        '    if spec.count("/") != 1:',
        "        raise ValueError(",
        '            "--hf-model must be a local directory or owner/name")',
    ])
    new = "\r\n".join([
        '    parts = spec.split("/")',
        "    if (len(parts) != 2 or any(not part for part in parts)",
        "            or any(ch.isspace() for part in parts for ch in part)):",
        "        raise ValueError(",
        '            "--hf-model must be a local directory or owner/name")',
    ])
    assert text.count(old) == 1, f"anchor count {text.count(old)}"
    path.write_bytes(text.replace(old, new, 1).encode("utf-8"))
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
