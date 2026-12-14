"""Reference implementations for the six v3 self-maintenance tasks."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    # T1
    path = repo / "src" / "atomzero" / "accepted_tools.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def tool_versions(tools: dict[str, dict] | None = None) -> dict[int, int]:
    """Return a version -> count mapping for the selected tools."""
    if tools is None:
        tools = _default_tools()
    payload = json.loads(_default_path().read_text(encoding="utf-8"))
    by_function = {str(item.get("function", "")): item
                   for item in payload.get("tools", [])}
    counts: dict[int, int] = {}
    for function in tools:
        item = by_function.get(function)
        if item is None:
            continue
        version = int(item.get("version", 1))
        counts[version] = counts.get(version, 0) + 1
    return dict(sorted(counts.items()))
'''
    path.write_text(text, encoding="utf-8")

    # T2
    path = repo / "src" / "atomzero" / "agent_bridge.py"
    text = path.read_text(encoding="utf-8")
    kinds = '''def check_kinds(packet: dict) -> list[str]:
    """Return the sorted unique check kinds in a packet."""
    checks = packet.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("packet.checks must be a non-empty list")
    kinds = set()
    for value in checks:
        _check_entry(value)
        kinds.add(str(value).partition(":")[0])
    return sorted(kinds)


'''
    text = _replace(text, "def render_markdown(packet: dict) -> str:",
                    kinds + "def render_markdown(packet: dict) -> str:",
                    "render_markdown")
    text = _replace(
        text,
        '    lines.extend(f"- `{check}`" for check in packet["checks"])\n',
        '    lines.extend(f"- `{check}`" for check in packet["checks"])\n'
        '    kinds = check_kinds(packet)\n'
        '    kinds_text = ", ".join(kinds)\n'
        '    lines.append(f"- Check kinds: {kinds_text}")\n',
        "checks extend")
    path.write_text(text, encoding="utf-8")

    # T3
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    pending = '''    def pending_constraints(self, session_id: str) -> list[str]:
        """Return active constraint values sorted by record id."""
        rows = self.records(session_id, "constraint", "active")
        return [row["value"] for row in sorted(rows, key=lambda row: row["id"])]

'''
    text = _replace(text, "    def views(self, session_id: str)",
                    pending + "    def views(self, session_id: str)",
                    "views")
    path.write_text(text, encoding="utf-8")

    path = repo / "src" / "atomzero" / "cava_agent.py"
    text = path.read_text(encoding="utf-8")
    method = '''        return rank_tasks(tasks)

    def pending_constraints(self, session_id: str = "default") -> list[str]:
        """Return active constraint values for the session."""
        return self.memory.pending_constraints(session_id)
'''
    text = _replace(text, "        return rank_tasks(tasks)\n",
                    method, "rank_tasks return")
    path.write_text(text, encoding="utf-8")

    # T4
    path = repo / "src" / "atomzero" / "sandbox.py"
    text = path.read_text(encoding="utf-8")
    old = '            "elapsed_seconds": round(elapsed, 3),\n'
    new = ('            "elapsed_seconds": round(elapsed, 3),\n'
           '            "duration_ms": int(round(elapsed * 1000)),\n')
    if text.count(old) != 2:
        raise SystemExit("expected two elapsed_seconds anchors")
    text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")

    # T5
    path = repo / "src" / "atomzero" / "priority.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def blocked_tasks(records: list[dict]) -> list[str]:
    """Return blocked task values sorted by record id."""
    rows = [record for record in records
            if str(record.get("state") or "") == "blocked"]
    rows.sort(key=lambda record: str(record.get("id") or ""))
    return [str(record.get("value") or "") for record in rows]
'''
    path.write_text(text, encoding="utf-8")

    # T6
    path = repo / "src" / "atomzero" / "claims.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def claim_sentences(text: str) -> list[str]:
    """Return the claim texts from a document in source order."""
    return [claim["text"] for claim in extract_claims(text)]
'''
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v3 reference patches applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
