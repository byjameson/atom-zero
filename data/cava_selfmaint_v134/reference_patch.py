"""Reference fix for NeuralReranker.embed on an empty text list."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        return torch.cat(rows, dim=0)
"""

NEW = """        return torch.cat(rows, dim=0) if rows else torch.empty((0, 0))
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/neural_embedder.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: embed cat")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: embed cat")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("neural_embedder_embed_empty reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
