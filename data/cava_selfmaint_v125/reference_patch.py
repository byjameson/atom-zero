"""Reference fix for the version diff summary duplicate key."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    return {
        "old_label": str(old_label or "old"),
        "new_label": str(new_label or "new"),
        "changes": diff,
        "summary": {
            "old_blocks": len(old_blocks),
            "new_blocks": len(new_blocks),
            "added": len(diff["added"]),
            "removed": len(diff["removed"]),
            "changed": len(diff["changed"]),
            "unchanged": diff["unchanged"],
            "similarity": diff["similarity"],
            "changed": changed,
        },
        "weights_changed": False,
        "method": "deterministic_block_diff_v1",
    }
"""

NEW = """    return {
        "old_label": str(old_label or "old"),
        "new_label": str(new_label or "new"),
        "changes": diff,
        "summary": {
            "old_blocks": len(old_blocks),
            "new_blocks": len(new_blocks),
            "added": len(diff["added"]),
            "removed": len(diff["removed"]),
            "changed_blocks": len(diff["changed"]),
            "unchanged": diff["unchanged"],
            "similarity": diff["similarity"],
            "changed": changed,
        },
        "weights_changed": False,
        "method": "deterministic_block_diff_v1",
    }
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/version_diff.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: audit_document_diff summary")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: audit_document_diff summary")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("version_diff_summary_changed_count reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
