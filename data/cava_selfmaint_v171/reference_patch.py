"""Reference fix for the proactive ack reason after a transient config."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_REGION = '''    if ack and decision["due"]:
        _record_ack(session, proactive_id=candidate["proactive_id"],
                    action="shown", now=moment, config=cfg)
        result["acked"] = True
'''

NEW_REGION = '''    if decision["due"]:
        pending = state.get("pending")
        if not isinstance(pending, dict):
            pending = {}
        pending[candidate["proactive_id"]] = str(
            decision["reason"] or "")[:80]
        state["pending"] = pending
        _save(session)
    if ack and decision["due"]:
        _record_ack(session, proactive_id=candidate["proactive_id"],
                    action="shown", now=moment, config=cfg)
        result["acked"] = True
'''

OLD_FUNCTION = '''def _reason_for_ack(session, state: dict, proactive_id: str,
                    candidate: dict) -> str:
    if not proactive_id or proactive_id == candidate.get("proactive_id"):
        return str(candidate.get("reason") or "")
    for row in reversed(_history(state)):
        if str(row.get("proactive_id", "")) == proactive_id:
            return str(row.get("reason", ""))
    # Unknown message: do not claim a reason that was never shown.
    return ""
'''

NEW_FUNCTION = '''def _reason_for_ack(session, state: dict, proactive_id: str,
                    candidate: dict) -> str:
    if not proactive_id or proactive_id == candidate.get("proactive_id"):
        reason = str(candidate.get("reason") or "")
        if reason:
            return reason
    for row in reversed(_history(state)):
        if str(row.get("proactive_id", "")) == proactive_id:
            return str(row.get("reason", ""))
    pending = state.get("pending")
    if isinstance(pending, dict):
        reason = str(pending.get(proactive_id, "") or "")
        if reason:
            return reason
    # Unknown message: do not claim a reason that was never shown.
    return ""
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/proactive.py"
    text = path.read_text(encoding="utf-8")
    if OLD_REGION not in text:
        raise SystemExit("anchor not found: next_tick ack branch")
    if text.count(OLD_REGION) != 1:
        raise SystemExit("anchor not unique: next_tick ack branch")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: _reason_for_ack")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: _reason_for_ack")
    text = text.replace(OLD_REGION, NEW_REGION, 1)
    text = text.replace(OLD_FUNCTION, NEW_FUNCTION, 1)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("proactive_ack_pending_reason reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
