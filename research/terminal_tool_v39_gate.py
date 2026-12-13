"""Gate the v39 full tool-call adapter on the frozen 20 next-command rows."""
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


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_fenced(text: str) -> str | None:
    matches = FENCE.findall(text)
    if len(matches) != 1:
        return None
    stripped = text.strip()
    if not stripped.startswith("```") or not stripped.endswith("```"):
        return None
    command = matches[0].strip()
    return command or None


def check_split(manifest: dict, split: str, reasons: list[str]) -> dict:
    info = manifest.get(split) or {}
    path = ROOT / info.get("path", "")
    if not path.is_file():
        reasons.append(f"{split}_missing")
        return {"rows": 0, "terminal_rows": 0, "bad_rows": 0,
                "sha256": None}
    sha = sha256(path)
    if sha != info.get("sha256"):
        reasons.append(f"{split}_sha_mismatch")
    values = rows(path)
    if len(values) != info.get("rows"):
        reasons.append(f"{split}_row_count")
    checked = [row for row in values
               if row.get("source") in ("terminal_tool", "teacher_setup")]
    bad = 0
    for row in checked:
        assistant = row["messages"][1]["content"]
        command = parse_fenced(assistant)
        serialized = json.dumps(row).lower()
        if command is None or any(marker in serialized for marker in
                                  ("terminal-bench", "terminal_bench",
                                   "tbench")):
            bad += 1
    if bad:
        reasons.append(f"{split}_bad_rows:{bad}")
    terminal = [row for row in values
                if row.get("source") == "terminal_tool"]
    setup = [row for row in values if row.get("source") == "teacher_setup"]
    expected_terminal = manifest.get("train", {}).get("terminal_rows")
    if split == "train" and expected_terminal is not None:
        if len(terminal) != expected_terminal:
            reasons.append(f"{split}_terminal_rows:{len(terminal)}")
        expected_setup = manifest.get("train", {}).get("setup_rows")
        if expected_setup is not None and len(setup) != expected_setup:
            reasons.append(f"{split}_setup_rows:{len(setup)}")
    return {"rows": len(values), "terminal_rows": len(terminal),
            "setup_rows": len(setup), "bad_rows": bad, "sha256": sha}


def check_provenance(manifest: dict, reasons: list[str]) -> dict:
    transcripts = manifest.get("transcripts") or {}
    path = ROOT / transcripts.get("path", "")
    result = {"path": transcripts.get("path"),
              "sha256": None, "passed": None}
    if not path.is_file():
        reasons.append("transcripts_missing")
    else:
        result["sha256"] = sha256(path)
        if result["sha256"] != transcripts.get("sha256"):
            reasons.append("transcripts_sha_mismatch")
        values = rows(path)
        if len(values) != transcripts.get("rows"):
            reasons.append("transcripts_row_count")
        result["passed"] = sum(1 for row in values
                               if row.get("tests_passed"))
        if result["passed"] != 11:
            reasons.append("transcripts_passed_not_11")
    validation = manifest.get("validation") or {}
    frozen = ROOT / validation.get("frozen_source", "")
    result["frozen_source_sha256"] = None
    if not frozen.is_file():
        reasons.append("frozen_validation_missing")
    else:
        result["frozen_source_sha256"] = sha256(frozen)
        if result["frozen_source_sha256"] != validation.get(
                "frozen_source_sha256"):
            reasons.append("frozen_validation_sha_mismatch")
    return result


def check_metrics(manifest: dict, baseline_v37: dict, baseline_v38: dict,
                  candidate: dict, reasons: list[str]) -> dict:
    gate = manifest.get("gate") or {}
    total = int(gate.get("total", 0))
    fence_min = int(gate.get("fence_min", 0))
    exact_min = int(gate.get("exact_min", 0))
    baseline_fence_min = int(gate.get("baseline_fence_min", 0))
    for label, payload in (("v37", baseline_v37), ("v38", baseline_v38),
                           ("candidate", candidate)):
        if payload.get("total") != total:
            reasons.append(f"{label}_total_not_{total}")
        for key in ("fenced", "exact", "fence_rate", "exact_rate"):
            if key not in payload:
                reasons.append(f"{label}_{key}_missing")
    base_fence = max(int(baseline_v37.get("fenced", 0)),
                     int(baseline_v38.get("fenced", 0)))
    base_exact = max(int(baseline_v37.get("exact", 0)),
                     int(baseline_v38.get("exact", 0)))
    cand_fence = int(candidate.get("fenced", 0))
    cand_exact = int(candidate.get("exact", 0))
    if cand_fence < fence_min:
        reasons.append(f"candidate_fence_below_{fence_min}")
    if cand_fence < baseline_fence_min:
        reasons.append(f"candidate_fence_below_baseline_{baseline_fence_min}")
    if cand_fence < base_fence:
        reasons.append("candidate_fence_below_best_baseline")
    if cand_exact < exact_min:
        reasons.append(f"candidate_exact_below_{exact_min}")
    if cand_exact <= base_exact:
        reasons.append("candidate_exact_not_better_than_best_baseline")
    failures = []
    for index, item in enumerate(candidate.get("results", [])):
        if not item.get("exact"):
            failures.append({
                "index": index,
                "expected": item.get("expected"),
                "got": item.get("got"),
                "fenced": bool(item.get("fenced")),
            })
    return {
        "v37": {"fenced": int(baseline_v37.get("fenced", 0)),
                "exact": int(baseline_v37.get("exact", 0))},
        "v38": {"fenced": int(baseline_v38.get("fenced", 0)),
                "exact": int(baseline_v38.get("exact", 0))},
        "candidate": {"fenced": cand_fence, "exact": cand_exact,
                      "fence_rate": candidate.get("fence_rate"),
                      "exact_rate": candidate.get("exact_rate")},
        "thresholds": {"fence_min": fence_min, "exact_min": exact_min,
                       "baseline_fence_min": baseline_fence_min,
                       "baseline_exact": base_exact, "total": total},
        "candidate_failing_examples": failures,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-v37", default=str(
        ROOT / "research" / "results" / "terminal_tool_v39_baseline_v37.json"))
    parser.add_argument("--baseline-v38", default=str(
        ROOT / "research" / "results" / "terminal_tool_v39_baseline_v38.json"))
    parser.add_argument("--candidate", default=str(
        ROOT / "research" / "results" / "terminal_tool_v39_candidate.json"))
    parser.add_argument("--manifest", default=str(
        ROOT / "data" / "terminal_tool_v39" / "train_mix_manifest.json"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    reasons: list[str] = []
    baseline_v37 = load(Path(args.baseline_v37))
    baseline_v38 = load(Path(args.baseline_v38))
    candidate = load(Path(args.candidate))
    manifest = load(Path(args.manifest))
    data = {
        "train": check_split(manifest, "train", reasons),
        "validation": check_split(manifest, "validation", reasons),
        "provenance": check_provenance(manifest, reasons),
    }
    metrics = check_metrics(manifest, baseline_v37, baseline_v38, candidate,
                            reasons)
    payload = {
        "branch": "v39 full tool-call adapter (inspection-aware mix)",
        "all_passed": not reasons,
        "reasons": reasons,
        "data": data,
        "metrics": metrics,
        "gate": manifest.get("gate"),
        "verdict": ("v39 format gate passed" if not reasons
                    else "v39 format gate rejected or incomplete"),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if not reasons else 1


if __name__ == "__main__":
    raise SystemExit(main())
