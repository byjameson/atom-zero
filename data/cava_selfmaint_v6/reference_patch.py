"""Reference implementations for the six v6 self-maintenance tasks."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    # T1
    path = repo / "src" / "atomzero" / "priority.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def due_dates(record: dict) -> list[str]:
    """Return sorted unique valid due dates from a record's tags."""
    raw = record.get("tags") or []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            raw = []
    if not isinstance(raw, (list, tuple, set)):
        return []
    dates = set()
    for tag in raw:
        value = str(tag)
        if not value.startswith("due:"):
            continue
        text = value[4:]
        try:
            datetime.strptime(text, "%Y-%m-%d")
        except ValueError:
            continue
        dates.add(text)
    return sorted(dates)
'''
    path.write_text(text, encoding="utf-8")

    # T2
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    method = '''    def all_tags(self, session_id: str) -> list[str]:
        """Return sorted unique tags across all records in a session."""
        tags = set()
        for row in self.records(session_id):
            try:
                values = json.loads(row["tags"])
            except (json.JSONDecodeError, TypeError):
                continue
            for tag in values:
                tags.add(str(tag))
        return sorted(tags)

'''
    text = _replace(text, "    def views(self, session_id: str)",
                    method + "    def views(self, session_id: str)", "views")
    path.write_text(text, encoding="utf-8")

    # T3
    path = repo / "src" / "atomzero" / "scoreboard.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def green_commits(runs) -> list[str]:
    """Return commits of runs with no failed tests, ordered by time."""
    errors, _ = _validate(runs)
    if errors:
        raise ValueError("invalid scoreboard: " + "; ".join(errors))
    rows = [entry for entry in runs if entry["tests_failed"] == 0]
    rows.sort(key=lambda entry: (entry["at"], entry["commit"]))
    return [entry["commit"] for entry in rows]
'''
    path.write_text(text, encoding="utf-8")

    # T4
    path = repo / "src" / "atomzero" / "tool_registry.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def status_counts(registry) -> dict[str, int]:
    """Return accepted and rejected tool counts."""
    counts = {"accepted": 0, "rejected": 0}
    for item in registry.tools:
        status = str(item.get("status") or "accepted")
        if status in counts:
            counts[status] += 1
    return counts
'''
    path.write_text(text, encoding="utf-8")

    # T5
    path = repo / "src" / "atomzero" / "doc_memory.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def hit_sources(hits: list[dict]) -> list[str]:
    """Return the sorted unique non-empty source names in the hits."""
    sources = set()
    for hit in hits or []:
        source = hit.get("source") if isinstance(hit, dict) else None
        if isinstance(source, str) and source.strip():
            sources.add(source)
    return sorted(sources)
'''
    path.write_text(text, encoding="utf-8")

    # T6
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    method = '''    def last_event_text(self, session_id: str) -> str | None:
        """Return the text of the most recently inserted event."""
        row = self.db.execute(
            "SELECT text FROM events WHERE session_id=?"
            " ORDER BY rowid DESC LIMIT 1", (session_id,)).fetchone()
        return row[0] if row is not None else None

'''
    text = _replace(text, "    def views(self, session_id: str)",
                    method + "    def views(self, session_id: str)", "views")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v6 reference patches applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
