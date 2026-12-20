"""Reference fix for agent_runtime.AgentSession.plan_runs non-positive limit.

Target: src/atomzero/agent_runtime.py:AgentSession.plan_runs (method),
selected lines 227:232 at HEAD 6a25fecd / 0c9ee158.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        limit = max(1, min(int(limit), 20))
        runs = self.human.data.get("plan_runs") or []
        if not isinstance(runs, list):
            return []
        return [copy.deepcopy(run) for run in runs[-limit:]
                if isinstance(run, dict)]
'''

NEW_BLOCK = '''        limit = int(limit)
        if limit <= 0:
            return []
        limit = min(limit, 20)
        runs = self.human.data.get("plan_runs") or []
        if not isinstance(runs, list):
            return []
        return [copy.deepcopy(run) for run in runs[-limit:]
                if isinstance(run, dict)]
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_runtime.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: plan_runs limit")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: plan_runs limit")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_runtime plan_runs non-positive limit fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
