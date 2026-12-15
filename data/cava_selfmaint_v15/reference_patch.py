"""Reference fix for the v15 extractive summary char-budget issue."""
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
    old = '''    citations = []
    for unit in selected:
        citation = {"source": unit["source"], "page": unit["page"],
                    "section": unit["section"]}
        if citation not in citations:
            citations.append(citation)
    text = " ".join(unit["text"] for unit in selected)
    return {"text": text[:max_chars], "sentences": selected,
            "citations": citations, "method": "extractive",
            "candidates": len(expanded)}
'''
    new = '''    trimmed = []
    used = 0
    for unit in selected:
        piece = str(unit["text"])
        if trimmed:
            if used + 1 + len(piece) > max_chars:
                break
            trimmed.append(unit)
            used += 1 + len(piece)
        else:
            if len(piece) > max_chars:
                item = dict(unit)
                item["text"] = piece[:max_chars]
                trimmed.append(item)
                used = len(item["text"])
                break
            trimmed.append(unit)
            used = len(piece)
    selected = trimmed
    citations = []
    for unit in selected:
        citation = {"source": unit["source"], "page": unit["page"],
                    "section": unit["section"]}
        if citation not in citations:
            citations.append(citation)
    text = " ".join(unit["text"] for unit in selected)
    return {"text": text, "sentences": selected,
            "citations": citations, "method": "extractive",
            "candidates": len(expanded)}
'''
    text = _replace(text, old, new, "extractive_summary_units budget")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v15 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
