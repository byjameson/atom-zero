"""Gate the v33 terminal tool-use format adapter."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"```(?:bash|sh)?\s*\n?(.*?)```", re.DOTALL | re.IGNORECASE)


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def parse_fenced(text: str) -> str | None:
    matches = FENCE.findall(text)
    if len(matches) != 1:
        return None
    stripped = text.strip()
    if not stripped.startswith("```") or not stripped.endswith("```"):
        return None
    command = matches[0].strip()
    return command or None


def check_data(manifest: dict, reasons: list[str]) -> dict:
    metrics = {}
    for split in ("train", "validation"):
        info = manifest.get(split) or {}
        path = ROOT / info.get("path", "")
        if not path.is_file():
            reasons.append(f"{split}_missing")
            continue
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha != info.get("sha256"):
            reasons.append(f"{split}_sha_mismatch")
        values = rows(path)
        if len(values) != info.get("rows"):
            reasons.append(f"{split}_row_count")
        terminal = [row for row in values
                    if row.get("source") == "terminal_tool"]
        bad = 0
        for row in terminal:
            assistant = row["messages"][1]["content"]
            command = parse_fenced(assistant)
            if command is None or "terminal-bench" in json.dumps(row).lower():
                bad += 1
        if bad:
            reasons.append(f"{split}_bad_terminal_rows:{bad}")
        metrics[split] = {"rows": len(values),
                          "terminal_rows": len(terminal),
                          "bad_terminal_rows": bad,
                          "sha256": sha}
    return metrics


def check_metrics(baseline: dict, candidate: dict,
                  reasons: list[str]) -> dict:
    for label, payload in (("baseline", baseline), ("candidate", candidate)):
        if payload.get("total") != 18:
            reasons.append(f"{label}_total_not_18")
        for key in ("fence_rate", "exact_rate"):
            if key not in payload:
                reasons.append(f"{label}_{key}_missing")
    base_fence = int(baseline.get("fenced", 0))
    base_exact = int(baseline.get("exact", 0))
    cand_fence = int(candidate.get("fenced", 0))
    cand_exact = int(candidate.get("exact", 0))
    if cand_fence < 16:
        reasons.append("candidate_fence_below_16")
    if cand_exact < 10:
        reasons.append("candidate_exact_below_10")
    if cand_fence <= base_fence:
        reasons.append("candidate_fence_not_better_than_baseline")
    if cand_exact <= base_exact:
        reasons.append("candidate_exact_not_better_than_baseline")
    return {
        "baseline": {"fenced": base_fence, "exact": base_exact,
                     "fence_rate": baseline.get("fence_rate"),
                     "exact_rate": baseline.get("exact_rate")},
        "candidate": {"fenced": cand_fence, "exact": cand_exact,
                      "fence_rate": candidate.get("fence_rate"),
                      "exact_rate": candidate.get("exact_rate")},
        "thresholds": {"fence_min": 16, "exact_min": 10},
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default=str(
        ROOT / "research" / "results" / "terminal_tool_v33_baseline.json"))
    parser.add_argument("--candidate", default=str(
        ROOT / "research" / "results" / "terminal_tool_v33_candidate.json"))
    parser.add_argument("--manifest", default=str(
        ROOT / "data" / "terminal_tool_v33" / "manifest.json"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    reasons: list[str] = []
    baseline = load(Path(args.baseline))
    candidate = load(Path(args.candidate))
    manifest = load(Path(args.manifest))
    data = check_data(manifest, reasons)
    metrics = check_metrics(baseline, candidate, reasons)
    payload = {
        "branch": "v33 terminal tool-use format adapter",
        "all_passed": not reasons,
        "reasons": reasons,
        "data": data,
        "metrics": metrics,
        "verdict": ("v33 format gate passed" if not reasons
                    else "v33 format gate rejected or incomplete"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if not reasons else 1


if __name__ == "__main__":
    raise SystemExit(main())
