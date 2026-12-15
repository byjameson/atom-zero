"""Reference fix for the v14 grounded_answer empty-hits issue."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "doc_memory.py"
    text = path.read_text(encoding="utf-8")
    old = '''    budget = None
    if max_context_chars and hits:
'''
    new = '''    if not hits:
        return {
            "text": ("Yeterli güvenilir yerel kaynak bulamadım. "
                     "(No source was retrieved.)"),
            "sources": [],
            "evidence": [],
            "confidence": retrieval_confidence(query, []),
            "refused": True,
            "reason": "no_hits",
            "gate": {},
        }
    budget = None
    if max_context_chars and hits:
'''
    text = _replace(text, old, new, "grounded_answer empty hits")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v14 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
