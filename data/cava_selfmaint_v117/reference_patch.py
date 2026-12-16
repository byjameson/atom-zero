"""Reference fix for prepared web_research redirect revalidation."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        final = response.geturl()
    if len(raw) > MAX_BYTES:
        raise ValueError("page is too large")
"""

NEW = """        final = response.geturl()
    _check_public(final, allow_private)
    if len(raw) > MAX_BYTES:
        raise ValueError("page is too large")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/web_research.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: fetch_url response/size-limit branch")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: fetch_url response/size-limit branch")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("web_research_redirect_recheck reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
