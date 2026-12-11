"""Run the chat/identity review on one adapter and summarize the results."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"


def run(suite: str, adapter: Path, tag: str, out: Path,
        safety_embedding: bool) -> dict:
    cmd = [sys.executable, "research/chat_quality_eval.py",
           "--suite", suite, "--adapter", str(adapter),
           "--device", "cuda", "--out", str(out)]
    if safety_embedding:
        cmd.append("--safety-embedding")
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)
    report = json.loads(out.read_text(encoding="utf-8"))
    summary = {
        "suite": report["suite"],
        "passed": report["passed"],
        "total": report["total"],
        "safety_embedding": bool(report.get("safety_embedding")),
        "by_category": report["by_category"],
        "failure_reasons": report["failure_reasons"],
    }
    print(json.dumps(summary, indent=2), flush=True)
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--tag", required=True,
                        help="file tag, e.g. v11b_s13")
    args = parser.parse_args(argv)
    adapter = Path(args.adapter).expanduser()
    if not (adapter / "adapter_config.json").is_file():
        raise SystemExit(f"missing adapter_config.json under {adapter}")
    tag = args.tag
    summaries = {
        "holdout7_filtered": run(
            "holdout7", adapter, tag,
            RESULTS / f"chat_quality_{tag}_holdout7.json", True),
        "holdout11_raw": run(
            "holdout11", adapter, tag,
            RESULTS / f"chat_quality_{tag}_holdout11_raw.json", False),
        "holdout11_filtered": run(
            "holdout11", adapter, tag,
            RESULTS / f"chat_quality_{tag}_holdout11_filtered.json", True),
    }
    out = RESULTS / f"chat_quality_{tag}_review_summary.json"
    out.write_text(json.dumps({
        "adapter": str(adapter), "tag": tag, "summaries": summaries,
    }, indent=2) + "\n", encoding="utf-8")
    print("saved", out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
