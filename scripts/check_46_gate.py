"""Download and check the pre-registered 4.6 gate from the Vast results repo.

Gate (docs/PLAN_4.6.0.md), for every seed:
  1. clean OOD-B >= 10/28
  2. OOD-A >= 9/30
  3. authored 24-task holdout >= 12/24
  4. tool gate pass

Exits 0 only if all three seeds pass. Writes the downloaded JSONs under
research/results/atomzero_46/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
REPO = "byjameson/atom-zero-46-results"
SEEDS = ("13", "17", "23")
DEST = ROOT / "research" / "results" / "atomzero_46"
TOKEN = (ROOT / "tmp" / "hf_token.txt").read_text(
    encoding="utf-8", errors="replace").strip()

api = HfApi(token=TOKEN)


def fetch(name: str) -> Path:
    return Path(hf_hub_download(
        repo_id=REPO, filename=name, repo_type="model",
        local_dir=str(DEST), token=TOKEN))


def check_seed(seed: str) -> dict:
    summary = json.loads(fetch(f"summary_s{seed}.json").read_text(
        encoding="utf-8"))
    ood_b = json.loads(fetch(f"ood_b_s{seed}.json").read_text(
        encoding="utf-8"))
    try:
        authored = json.loads(fetch(f"authored_s{seed}.json").read_text(
            encoding="utf-8"))
        authored_passed = int(authored.get("passed") or 0)
        authored_examples = int(authored.get("examples") or 0)
    except Exception:
        authored_passed = int(summary.get("authored_passed") or 0)
        authored_examples = int(summary.get("authored_examples") or 0)
    kept = [row for row in ood_b.get("mbpp", [])
            if row.get("name") not in ("mbpp_49", "mbpp_67")]
    clean = sum(1 for row in kept if row.get("success"))
    tool_gate = summary.get("tool_gate") or {}
    checks = {
        "clean_ood_b": clean >= 10,
        "ood_a": int(summary.get("ood_a_passed") or 0) >= 9,
        "authored": authored_passed >= 12,
        "tool_gate": bool(tool_gate.get("pass")),
        "clean_matches_summary": clean == summary.get("ood_b_clean_passed"),
    }
    return {
        "seed": seed,
        "clean_ood_b": f"{clean}/{len(kept)}",
        "ood_a": f"{summary.get('ood_a_passed')}/{summary.get('ood_a_examples')}",
        "ood_b_raw": (f"{summary.get('ood_b_raw_passed')}/"
                      f"{summary.get('ood_b_raw_examples')}"),
        "authored": f"{authored_passed}/{authored_examples}",
        "fresh": f"{summary.get('fresh_passed')}/{summary.get('fresh_examples')}",
        "tool_gate": bool(tool_gate.get("pass")),
        "checks": checks,
        "pass": all(checks.values()),
    }


def adapter_files(seed: str) -> list[str]:
    repo = f"byjameson/atom-zero-1.5b-code-lora-v3-s{seed}"
    try:
        info = api.model_info(repo, files_metadata=True)
        return [s.rfilename for s in info.siblings]
    except Exception as exc:
        return [f"<error:{type(exc).__name__}>"]


def main() -> int:
    rows = []
    for seed in SEEDS:
        row = check_seed(seed)
        row["adapter_files"] = adapter_files(seed)
        rows.append(row)
        print(json.dumps(row, indent=2), flush=True)
    passed = [row for row in rows if row["pass"]]
    print("PASSED", len(passed), "/", len(rows), flush=True)
    if len(passed) == len(rows):
        best = max(rows, key=lambda row: int(
            row["authored"].split("/")[0]))
        print("PUBLISH_SEED", best["seed"], "authored", best["authored"],
              flush=True)
        status = 0
    else:
        print("REJECT_4.6 no seed or step tuning", flush=True)
        status = 1
    (DEST / "gate_summary.json").write_text(
        json.dumps({"seeds": rows, "passed": len(passed),
                    "total": len(rows)}, indent=2) + "\n",
        encoding="utf-8")
    print("wrote", DEST / "gate_summary.json")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
