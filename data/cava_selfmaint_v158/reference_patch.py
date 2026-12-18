"""Reference fix for non-text teacher content being stringified."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        content = str(content or "").strip()
"""

NEW = """        if isinstance(content, list):
            content = " ".join(
                str(part.get("text", "")) for part in content
                if isinstance(part, dict))
        if not isinstance(content, str):
            raise TeacherProviderError(
                "teacher provider returned invalid message content")
        content = content.strip()
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/teacher_provider.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: content coercion")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: content coercion")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("teacher_provider_content_type reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
