"""Reference implementations for the six v7 self-maintenance tasks."""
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

def ranked_values(records: list[dict]) -> list[str]:
    """Return task values in rank_tasks order."""
    return [row["value"] for row in rank_tasks(records)]
'''
    path.write_text(text, encoding="utf-8")

    # T2
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    method = '''    def superseded_values(self, session_id: str) -> list[str]:
        """Return superseded record values sorted by record id."""
        rows = self.records(session_id, state="superseded")
        return [row["value"]
                for row in sorted(rows, key=lambda row: row["id"])]

'''
    text = _replace(text, "    def views(self, session_id: str)",
                    method + "    def views(self, session_id: str)", "views")
    path.write_text(text, encoding="utf-8")

    # T3
    path = repo / "src" / "atomzero" / "doc_memory.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def hit_titles(hits: list[dict]) -> list[str]:
    """Return the sorted unique non-empty titles in the hits."""
    titles = set()
    for hit in hits or []:
        title = hit.get("title") if isinstance(hit, dict) else None
        if isinstance(title, str) and title.strip():
            titles.add(title)
    return sorted(titles)
'''
    path.write_text(text, encoding="utf-8")

    # T4
    path = repo / "src" / "atomzero" / "claims.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def claim_count(text: str) -> int:
    """Return the number of extracted claims."""
    return len(extract_claims(text))
'''
    path.write_text(text, encoding="utf-8")

    # T5
    path = repo / "src" / "atomzero" / "tool_registry.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def names_by_status(registry, status: str) -> list[str]:
    """Return tool names with the requested status, sorted."""
    names = []
    for item in registry.tools:
        value = str(item.get("status") or "accepted")
        if value == status:
            names.append(str(item.get("name") or ""))
    return sorted(names)
'''
    path.write_text(text, encoding="utf-8")

    # T6
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    method = '''    def event_texts(self, session_id: str) -> list[str]:
        """Return event texts in insertion order."""
        rows = self.db.execute(
            "SELECT text FROM events WHERE session_id=? ORDER BY rowid",
            (session_id,)).fetchall()
        return [row[0] for row in rows]

'''
    text = _replace(text, "    def views(self, session_id: str)",
                    method + "    def views(self, session_id: str)", "views")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v7 reference patches applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
