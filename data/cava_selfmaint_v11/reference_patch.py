"""Reference fix for the v11 context max-chars task."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    old = '''        text = "\\n".join(lines).strip()
        if len(text) <= max_chars:
            return text
        return text[:max_chars].rsplit("\\n", 1)[0] + "\\n[truncated]"
'''
    new = '''        text = "\\n".join(lines).strip()
        marker = "\\n[truncated]"
        if len(text) <= max_chars:
            return text
        if max_chars <= len(marker):
            return marker[:max_chars]
        prefix = text[:max_chars - len(marker)]
        return prefix.rsplit("\\n", 1)[0] + marker
'''
    text = _replace(text, old, new, "context truncation")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v11 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
