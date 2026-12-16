"""Reference fix for prepared ml_safety import fallback."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    try:
        head = ModerationHead(head_path, model_path, encoder=encoder)
        head.load_head()
        if preflight:
            head._embed("warmup")
        return HybridSafetyFilter(rules, head)
    except (ModerationModelError, OSError, RuntimeError, ValueError):
        return rules
"""

NEW = """    try:
        head = ModerationHead(head_path, model_path, encoder=encoder)
        head.load_head()
        if preflight:
            head._embed("warmup")
        return HybridSafetyFilter(rules, head)
    except (ImportError, ModerationModelError, OSError, RuntimeError,
            ValueError):
        return rules
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/ml_safety.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: build_safety_filter fallback block")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: build_safety_filter fallback block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("ml_safety_import_fallback reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
