"""Reference fix for FeedbackStore._load leaking UnicodeDecodeError."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            raise FeedbackError(f"cannot read feedback store: {exc}") from exc
"""

NEW = """        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise FeedbackError(f"cannot read feedback store: {exc}") from exc
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/feedback.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: feedback load")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: feedback load")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("feedback_store_load_non_utf8 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
