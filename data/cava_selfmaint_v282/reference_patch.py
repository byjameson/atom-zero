"""Reference fix for AgentSession._preview_prune_reports truncating the preview.

Target: src/atomzero/agent_runtime.py:AgentSession._preview_prune_reports
(lines 1026-1055 at current HEAD). archive.list(limit=100) clamps to 100
entries, so a prune preview silently reports at most 100 missing entries while
archive.prune() removes every missing entry (the archive allows up to 500).
Scan the loaded archive reports directly with the same missing-file predicate
as prune().
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            archive = WeeklyReportArchive(self.weekly_reports_path)
            entries = [item for item in archive.list(limit=100)
                       if not item.get("exists")]
'''

NEW_BLOCK = '''            archive = WeeklyReportArchive(self.weekly_reports_path)
            entries = []
            for item in archive.reports:
                raw = str(item.get("path", "") or "")
                if not raw or not Path(raw).is_file():
                    entries.append({**item, "exists": False})
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_runtime.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: _preview_prune_reports list cap")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: _preview_prune_reports list cap")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("AgentSession._preview_prune_reports full preview fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
