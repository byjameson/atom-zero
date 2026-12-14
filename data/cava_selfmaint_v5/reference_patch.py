"""Reference implementations for the six v5 self-maintenance tasks."""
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

def _due_date(record: dict):
    raw = record.get("tags") or []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            raw = []
    dates = []
    for tag in raw if isinstance(raw, (list, tuple, set)) else []:
        value = str(tag)
        if value.startswith("due:"):
            try:
                dates.append(datetime.strptime(
                    value[4:], "%Y-%m-%d").date())
            except ValueError:
                continue
    return min(dates) if dates else None


def overdue_tasks(records: list[dict], now) -> list[str]:
    """Return overdue task values sorted by due date, then record id."""
    today = now.date() if hasattr(now, "date") else now
    rows = []
    for record in records:
        due = _due_date(record)
        if due is not None and due < today:
            rows.append((due, str(record.get("id") or ""),
                         str(record.get("value") or "")))
    rows.sort(key=lambda row: (row[0], row[1]))
    return [value for _, _, value in rows]
'''
    path.write_text(text, encoding="utf-8")

    # T2
    path = repo / "src" / "atomzero" / "cava_agent.py"
    text = path.read_text(encoding="utf-8")
    method = '''    def overdue_tasks(self, session_id: str = "default", now=None) -> list[str]:
        """Return overdue task values sorted by due date, then record id."""
        import json
        from datetime import datetime

        today = now.date() if hasattr(now, "date") else now
        rows = []
        for record in self.memory.records(session_id, "task"):
            raw = record.get("tags") or []
            if isinstance(raw, str):
                try:
                    raw = json.loads(raw)
                except json.JSONDecodeError:
                    raw = []
            dates = []
            for tag in raw if isinstance(raw, (list, tuple, set)) else []:
                value = str(tag)
                if value.startswith("due:"):
                    try:
                        dates.append(datetime.strptime(
                            value[4:], "%Y-%m-%d").date())
                    except ValueError:
                        continue
            if dates:
                due = min(dates)
                if due < today:
                    rows.append((due, str(record.get("id") or ""),
                                 str(record.get("value") or "")))
        rows.sort(key=lambda row: (row[0], row[1]))
        return [value for _, _, value in rows]

'''
    text = _replace(text, "    def close(self) -> None:",
                    method + "    def close(self) -> None:", "close")
    path.write_text(text, encoding="utf-8")

    # T3
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    method = '''    def event_count(self, session_id: str) -> int:
        """Return the number of events stored for a session."""
        row = self.db.execute(
            "SELECT COUNT(*) FROM events WHERE session_id=?",
            (session_id,)).fetchone()
        return int(row[0])

'''
    text = _replace(text, "    def views(self, session_id: str)",
                    method + "    def views(self, session_id: str)", "views")
    path.write_text(text, encoding="utf-8")

    # T4
    path = repo / "src" / "atomzero" / "sandbox.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def is_sensitive_key(key) -> bool:
    """Return True when a key matches the token-like pattern."""
    return _SENSITIVE_KEY_RE.search(str(key)) is not None
'''
    path.write_text(text, encoding="utf-8")

    # T5
    path = repo / "src" / "atomzero" / "doc_memory.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def source_pages(hits: list[dict]) -> list[int]:
    """Return the sorted unique integer page numbers in the hits."""
    pages = set()
    for hit in hits or []:
        page = hit.get("page") if isinstance(hit, dict) else None
        if isinstance(page, int) and not isinstance(page, bool):
            pages.add(page)
    return sorted(pages)
'''
    path.write_text(text, encoding="utf-8")

    # T6
    path = repo / "src" / "atomzero" / "claims.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def claim_spans(text: str) -> list[list[int]]:
    """Return [start, end] offsets for every extracted claim."""
    return [[claim["start"], claim["end"]] for claim in extract_claims(text)]
'''
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v5 reference patches applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
