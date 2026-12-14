"""Reference implementations for the six v4 self-maintenance tasks."""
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

def tool_functions(tools: dict[str, dict] | None = None) -> list[str]:
    """Return the sorted function names for the selected tools."""
    if tools is None:
        tools = _default_tools()
    return sorted(str(name) for name in tools)
'''
    path.write_text(text, encoding="utf-8")

    # T2
    path = repo / "src" / "atomzero" / "agent_bridge.py"
    text = path.read_text(encoding="utf-8")
    targets = '''def check_targets(packet: dict) -> list[str]:
    """Return the sorted unique target strings in a packet."""
    checks = packet.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("packet.checks must be a non-empty list")
    targets = set()
    for check in checks:
        _check_entry(check)
        targets.add(check.partition(":")[2].strip())
    return sorted(targets)


'''
    text = _replace(text, "def render_markdown(packet: dict) -> str:",
                    targets + "def render_markdown(packet: dict) -> str:",
                    "render_markdown")
    path.write_text(text, encoding="utf-8")

    # T3
    path = repo / "src" / "atomzero" / "conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    facts = '''    def active_facts(self, session_id: str) -> list[str]:
        """Return active fact values sorted by record id."""
        rows = self.records(session_id, "fact", "active")
        return [row["value"] for row in sorted(rows, key=lambda row: row["id"])]

'''
    text = _replace(text, "    def views(self, session_id: str)",
                    facts + "    def views(self, session_id: str)",
                    "views")
    path.write_text(text, encoding="utf-8")

    path = repo / "src" / "atomzero" / "cava_agent.py"
    text = path.read_text(encoding="utf-8")
    facade = '''    def active_facts(self, session_id: str = "default") -> list[str]:
        """Return active fact values for the session."""
        return self.memory.active_facts(session_id)

'''
    text = _replace(text, "    def views(self, session_id: str = \"default\")",
                    facade + "    def views(self, session_id: str = \"default\")",
                    "views facade")
    path.write_text(text, encoding="utf-8")

    # T4
    path = repo / "src" / "atomzero" / "sandbox.py"
    text = path.read_text(encoding="utf-8")
    old = '''    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                "http_proxy", "https_proxy", "all_proxy"):
        cleaned.pop(key, None)
    return cleaned
'''
    new = '''    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                "http_proxy", "https_proxy", "all_proxy"):
        cleaned.pop(key, None)
    for key in ("HF_HOME", "TRANSFORMERS_CACHE", "TORCH_HOME",
                "XDG_CACHE_HOME"):
        cleaned.pop(key, None)
    return cleaned
'''
    text = _replace(text, old, new, "cleaned_env")
    path.write_text(text, encoding="utf-8")

    # T5
    path = repo / "src" / "atomzero" / "priority.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def in_progress_tasks(records: list[dict]) -> list[str]:
    """Return in-progress task values sorted by record id."""
    rows = [record for record in records
            if str(record.get("state") or "") == "in_progress"]
    rows.sort(key=lambda record: str(record.get("id") or ""))
    return [str(record.get("value") or "") for record in rows]
'''
    path.write_text(text, encoding="utf-8")

    # T6
    path = repo / "src" / "atomzero" / "claims.py"
    text = path.read_text(encoding="utf-8")
    text += '''

def shortest_claim(text: str) -> str | None:
    """Return the shortest claim text, keeping the earlier one on ties."""
    claims = extract_claims(text)
    if not claims:
        return None
    return min(claims, key=lambda claim: len(claim["text"]))["text"]
'''
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v4 reference patches applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
