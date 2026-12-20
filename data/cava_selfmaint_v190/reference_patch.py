"""Reference fix: packet allowed_files must reject empty/blank/tilde entries.

Target: src/atomzero/agent_runner.py:_packet (top-level function, --replace)
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def _packet(packet: dict) -> dict:
    if not isinstance(packet, dict):
        raise RunnerError("packet must be an object")
    if packet.get("requires_human") is not True:
        raise RunnerError("packet is not human-gated")
    if packet.get("auto_start") is not False:
        raise RunnerError("packet must have auto_start false")
    if packet.get("handoff") != "external_agent_harness_only":
        raise RunnerError("packet handoff must be external_agent_harness_only")
    action_id = str(packet.get("action_id") or "").strip()
    if not action_id:
        raise RunnerError("packet.action_id is required")
    files = packet.get("allowed_files")
    checks = packet.get("checks")
    if not isinstance(files, list) or not files:
        raise RunnerError("packet.allowed_files must be a non-empty list")
    if not isinstance(checks, list) or not checks:
        raise RunnerError("packet.checks must be a non-empty list")
    for value in files:
        path = Path(str(value))
        if path.is_absolute() or ".." in path.parts or not str(path).strip():
            raise RunnerError(f"allowed file is not repository-relative: {value}")
    for value in checks:
        _check_entry(value)
    return packet
'''

NEW_FUNCTION = '''def _packet(packet: dict) -> dict:
    if not isinstance(packet, dict):
        raise RunnerError("packet must be an object")
    if packet.get("requires_human") is not True:
        raise RunnerError("packet is not human-gated")
    if packet.get("auto_start") is not False:
        raise RunnerError("packet must have auto_start false")
    if packet.get("handoff") != "external_agent_harness_only":
        raise RunnerError("packet handoff must be external_agent_harness_only")
    action_id = str(packet.get("action_id") or "").strip()
    if not action_id:
        raise RunnerError("packet.action_id is required")
    files = packet.get("allowed_files")
    checks = packet.get("checks")
    if not isinstance(files, list) or not files:
        raise RunnerError("packet.allowed_files must be a non-empty list")
    if not isinstance(checks, list) or not checks:
        raise RunnerError("packet.checks must be a non-empty list")
    for value in files:
        if not str(value).strip():
            raise RunnerError(
                f"allowed file is not repository-relative: {value}")
        _repository_relative(str(value), "allowed file")
    for value in checks:
        _check_entry(value)
    return packet
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_runner.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: _packet")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: _packet")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_runner _packet allowed_files reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
