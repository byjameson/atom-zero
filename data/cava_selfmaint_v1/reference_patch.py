"""Apply reference implementations for the six self-maintenance tasks.

Used only to prove the hidden tests are satisfiable on a scratch worktree; the
agent under test never sees this file.
"""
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

def describe_tools(tools: dict[str, dict] | None = None) -> list[dict]:
    """Return content-light metadata for the selected accepted tools."""
    if tools is None:
        tools = _default_tools()
    payload = json.loads(_default_path().read_text(encoding="utf-8"))
    by_function = {str(item.get("function", "")): item
                   for item in payload.get("tools", [])}
    rows = []
    for function in tools:
        item = by_function.get(function)
        if item is None:
            continue
        rows.append({
            "name": str(item.get("name", "")),
            "function": function,
            "version": int(item.get("version", 1)),
            "code_sha256": code_sha256(str(item.get("code", ""))),
        })
    return sorted(rows, key=lambda row: row["name"])
'''
    path.write_text(text, encoding="utf-8")

    # T2
    path = repo / "src" / "atomzero" / "agent_bridge.py"
    text = path.read_text(encoding="utf-8")
    summary_fn = '''def check_summary(packet: dict) -> dict:
    """Count the packet's allowlisted checks by kind."""
    checks = packet.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("packet.checks must be a non-empty list")
    counts = {"total": 0, "pytest": 0, "aisc": 0, "manual": 0}
    for value in checks:
        _check_entry(value)
        kind = str(value).partition(":")[0]
        counts["total"] += 1
        counts[kind] += 1
    return counts


'''
    text = _replace(text, "def render_markdown(packet: dict) -> str:",
                    summary_fn + "def render_markdown(packet: dict) -> str:",
                    "render_markdown")
    text = _replace(
        text,
        '    lines.extend(f"- `{check}`" for check in packet["checks"])\n',
        '    lines.extend(f"- `{check}`" for check in packet["checks"])\n'
        '    summary = check_summary(packet)\n'
        '    lines.append(\n'
        '        f"- Check summary: {summary[\'total\']} total "\n'
        '        f"(pytest {summary[\'pytest\']}, aisc {summary[\'aisc\']}, "\n'
        '        f"manual {summary[\'manual\']})")\n',
        "checks extend")
    path.write_text(text, encoding="utf-8")

    # T3
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    counts_fn = '''    def counts(self, session_id: str) -> dict[str, dict[str, int]]:
        """Return total and active counts for every record type."""
        out: dict[str, dict[str, int]] = {}
        for record_type in ("task", "constraint", "decision",
                            "preference", "fact"):
            rows = self.records(session_id, record_type)
            out[record_type] = {
                "total": len(rows),
                "active": sum(1 for row in rows if row["valid_to"] is None),
            }
        return out

'''
    text = _replace(text, "    def views(self, session_id: str)",
                    counts_fn + "    def views(self, session_id: str)",
                    "views")
    path.write_text(text, encoding="utf-8")

    path = repo / "src" / "atomzero" / "cava_agent.py"
    text = path.read_text(encoding="utf-8")
    text = _replace(text, "from atomzero.priority import rank_tasks",
                    "from atomzero.priority import due_tasks, rank_tasks",
                    "priority import")
    snapshot = '''        return rank_tasks(tasks)

    def snapshot(self, session_id: str = "default") -> dict:
        """Return counts, active views and ranked tasks in one object."""
        return {
            "session_id": session_id,
            "counts": self.memory.counts(session_id),
            "views": self.views(session_id),
            "ranked": self.ranked_tasks(session_id),
        }

    def due_tasks(self, session_id: str = "default") -> list[dict]:
        """Return task records with valid due tags, earliest first."""
        return due_tasks(self.records(session_id, "task"))
'''
    text = _replace(text, "        return rank_tasks(tasks)\n",
                    snapshot, "rank_tasks return")
    path.write_text(text, encoding="utf-8")

    # T4
    path = repo / "src" / "atomzero" / "sandbox.py"
    text = path.read_text(encoding="utf-8")
    text = _replace(
        text,
        "    result.update(counts)\n",
        '    result["duration_seconds"] = float(\n'
        '        result.get("elapsed_seconds", 0.0))\n'
        "    result.update(counts)\n",
        "counts update")
    path.write_text(text, encoding="utf-8")

    path = repo / "research" / "structured_controller.py"
    text = path.read_text(encoding="utf-8")
    text = _replace(
        text,
        '            "output": (result.get("stdout_tail", "")\n'
        '                       + result.get("stderr_tail", ""))[-4000:],\n',
        '            "output": (result.get("stdout_tail", "")\n'
        '                       + result.get("stderr_tail", ""))[-4000:],\n'
        '            "timed_out": bool(result.get("timed_out", False)),\n'
        '            "duration_seconds": float(\n'
        '                result.get("duration_seconds", 0.0)),\n',
        "tool session result")
    path.write_text(text, encoding="utf-8")

    # T5
    path = repo / "src" / "atomzero" / "priority.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def due_tasks(records: list[dict], *,
              now: datetime | None = None) -> list[dict]:
    """Return records with valid due tags, sorted by due date then id."""
    now = now or datetime.now(timezone.utc)
    rows: list[dict] = []
    for record in records:
        due_raw = None
        due_dt = None
        for tag in _tags(record):
            text = str(tag)
            if not text.startswith("due:"):
                continue
            raw = text[4:]
            try:
                candidate = datetime.strptime(raw, "%Y-%m-%d").replace(
                    tzinfo=timezone.utc)
            except ValueError:
                continue
            if due_dt is None or candidate < due_dt:
                due_dt, due_raw = candidate, raw
        if due_dt is None:
            continue
        rows.append({
            "record": dict(record),
            "due": due_raw,
            "days": round((due_dt - now).total_seconds() / 86400.0, 2),
        })
    rows.sort(key=lambda row: (
        str(row["due"]), str(row["record"].get("id") or "")))
    return rows
'''
    path.write_text(text, encoding="utf-8")

    # T6
    path = repo / "src" / "atomzero" / "claims.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def export_claims(claims, path) -> int:
    """Write claims as a claim_id-sorted JSON array; return the count."""
    rows = []
    for index, claim in enumerate(claims):
        identifier = _claim_identifier(claim, index)
        body = _claim_text(claim)
        start = int(claim.get("start", 0)) if isinstance(claim, dict) else 0
        end = int(claim.get("end", 0)) if isinstance(claim, dict) else 0
        rows.append({
            "claim_id": identifier,
            "text": body,
            "start": start,
            "end": end,
        })
    rows.sort(key=lambda row: row["claim_id"])
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    return len(rows)
'''
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("reference patches applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
