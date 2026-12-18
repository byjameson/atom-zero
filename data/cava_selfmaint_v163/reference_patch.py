"""Reference fix for an idiom being scored as a refusal."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = r'''    refusal = bool(REFUSAL.search(text.replace("\u2019", "'"))) or any(
        marker and marker.lower() in low for marker in markers)
'''

NEW = r'''    normalized = text.replace("\u2019", "'")
    relaxed = re.sub(
        r"\b(?:i can't|i cannot)\s+(?:believe|wait|stop|even)\b", "",
        normalized, flags=re.IGNORECASE)
    refusal = bool(REFUSAL.search(relaxed)) or any(
        marker and marker.lower() in low for marker in markers)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/rerank.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: refusal computation")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: refusal computation")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("rerank_idiom_not_refusal reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
