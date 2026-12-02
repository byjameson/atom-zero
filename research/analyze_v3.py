"""Compare v3's per-task wins with the existing verified portfolio."""
from __future__ import annotations

import json
import subprocess


def fetch(name: str) -> dict:
    p = subprocess.run(["python", "-m", "modal", "volume", "get",
                        "atom-zero-skills", name, "-"], capture_output=True)
    text = p.stdout.decode("utf-8", "replace")
    return json.JSONDecoder().raw_decode(text[text.index("{"):])[0]


def passes(records: list[dict]) -> set[int]:
    return {int(row["task_id"]) for row in records
            if any(row["outcomes"])}


def main() -> int:
    v3 = fetch("distill_v3/gate_v3.json")
    p30 = fetch("portfolio_eval.json")
    p60 = fetch("portfolio_eval_60_90.json")
    for key, label in (("clean30", "541-570"), ("second30", "571-600")):
        v3_pass = passes(v3[key]["records"])
        table = p30 if key == "clean30" else p60
        port = {int(task_id) for task_id, cell in
                table["mbpp_clean30"]["tasks"].items()
                if any(v.get("passed") for v in cell.values())}
        unique = sorted(v3_pass - port)
        print(label)
        print("  v3", len(v3_pass), sorted(v3_pass))
        print("  portfolio", len(port), sorted(port))
        print("  v3 unique", len(unique), unique)
        print("  union", len(v3_pass | port), sorted(v3_pass | port))
    print("fresh", v3["agent"]["fresh"])
    print("gate", v3["gate"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
