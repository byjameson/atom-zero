"""Analyze the fresh 4.8 R48 candidate (absolute every-seed gate)."""
from __future__ import annotations

import json
from pathlib import Path

from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
REPO = "byjameson/atom-zero-48-results"
SEEDS = ("29", "31", "37")
TOKEN = (ROOT / "tmp" / "hf_token.txt").read_text(
    encoding="utf-8", errors="replace").strip()
DEST = ROOT / "research" / "results" / "atomzero_48"


def load(seed: str) -> dict:
    name = f"summary_r48_s{seed}.json"
    path = hf_hub_download(REPO, name, repo_type="model",
                           local_dir=str(DEST), token=TOKEN,
                           force_download=True)
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main() -> int:
    data = {seed: load(seed) for seed in SEEDS}
    rows = []
    for seed in SEEDS:
        item = data[seed]
        checks = {
            "raw_ood_a": int(item["ood_a_raw_passed"]) >= 9,
            "clean_ood_b": int(item["ood_b_clean_passed"]) >= 10,
            "authored": int(item["authored_passed"]) >= 12,
            "tool_gate": bool(item["tool_gate"]["pass"]),
        }
        rows.append({
            "seed": seed,
            "raw_ood_a": f"{item['ood_a_raw_passed']}/"
                         f"{item['ood_a_raw_examples']}",
            "clean_ood_a": f"{item['ood_a_clean_passed']}/"
                           f"{item['ood_a_clean_examples']}",
            "clean_ood_b": f"{item['ood_b_clean_passed']}/"
                           f"{item['ood_b_clean_examples']}",
            "authored": f"{item['authored_passed']}/"
                        f"{item['authored_examples']}",
            "fresh": f"{item['fresh_passed']}/{item['fresh_examples']}",
            "tool_gate": bool(item["tool_gate"]["pass"]),
            "checks": checks,
            "pass": all(checks.values()),
        })
    passed = sum(1 for row in rows if row["pass"])
    payload = {
        "suite": "code-4.8-r48",
        "preregistration": "docs/PLAN_4.8.0.md",
        "seeds": rows,
        "passed": passed,
        "total": len(rows),
        "all_pass": passed == len(rows),
        "verdict": ("4.8 passes; release candidate" if passed == len(rows)
                    else "4.8 rejected; no seed or step tuning"),
        "caveat": "Narrow code-repair result, not a general capability or "
                  "ASI/RSI claim.",
    }
    DEST.mkdir(parents=True, exist_ok=True)
    out = DEST / "analysis.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
