"""Measure Atom Zero's unfixed day-of-week failure cluster.

The raw s23 instruction adapter answers the 20 frozen discovery prompts. A row
passes only when the final line is exactly 'Answer: <correct weekday>'.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.verifier_pipeline import _generate, _load  # noqa: E402

MODEL = "byjameson/atom-zero-1.5b-instruction-v11b-s23"
WEEKDAY_RE = re.compile(
    r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b")


def main() -> int:
    rows = [json.loads(line) for line in
            (ROOT / "data" / "skills_v26" / "date_discovery.jsonl")
            .read_text(encoding="utf-8").splitlines() if line.strip()]
    print("loading model ...", flush=True)
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b", {"base": MODEL}, "cuda", False)
    results = []
    for row in rows:
        output = _generate(model, tokenizer, "base", row["prompt"], 48)
        match = re.search(r"Answer:\s*([A-Za-z]+)", output)
        final = match.group(1) if match else None
        lenient_match = WEEKDAY_RE.search(output)
        lenient = lenient_match.group(1) if lenient_match else None
        expected = row["check"]["value"]
        results.append({"id": row["id"], "prompt": row["prompt"],
                        "output": output, "final": final,
                        "lenient": lenient,
                        "expected": expected,
                        "passed": final == expected,
                        "lenient_passed": lenient == expected})
    passed = sum(1 for item in results if item["passed"])
    lenient_passed = sum(1 for item in results if item["lenient_passed"])
    payload = {
        "model": MODEL,
        "split": "date_discovery",
        "total": len(results),
        "passed": passed,
        "rate": round(passed / len(results), 4),
        "strict_passed": passed,
        "strict_rate": round(passed / len(results), 4),
        "lenient_passed": lenient_passed,
        "lenient_rate": round(lenient_passed / len(results), 4),
        "rows": results,
    }
    out = ROOT / "research" / "results" / "skill_v26_date_baseline.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({"total": len(results), "passed": passed,
                      "rate": payload["rate"]}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
