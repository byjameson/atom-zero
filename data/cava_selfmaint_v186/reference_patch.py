"""Reference fix for check-in pending reason in proactive.build_candidate."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if cfg["enabled"]:
        message = (
            "Just checking in. Nothing urgent is due; want a quick local "
            "recap of your tasks and notes?")
        return _make_candidate(
            REASON_CHECK_IN, message, ["brief me", "list tasks"],
            priority=10, next_check_seconds=21600,
            key="fallback", moment=moment)
'''

NEW_BLOCK = '''    if cfg["enabled"]:
        message = (
            "Just checking in. Nothing urgent is due; want a quick local "
            "recap of your tasks and notes?")
        candidate = _make_candidate(
            REASON_CHECK_IN, message, ["brief me", "list tasks"],
            priority=10, next_check_seconds=21600,
            key="fallback", moment=moment)
        pending = state.get("pending")
        if not isinstance(pending, dict):
            pending = {}
        pending[candidate["proactive_id"]] = str(
            candidate.get("reason") or "")[:80]
        state["pending"] = pending
        _save(session)
        return candidate
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/proactive.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: build_candidate check-in branch")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: build_candidate check-in branch")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("proactive_build_candidate_ack reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
