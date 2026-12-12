"""Evaluate a v24 skill adapter with final-answer extraction from traces."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for path in (ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from atomzero.verifier_pipeline import _generate, _load  # noqa: E402

INTEGER_RE = re.compile(r"\s*[\"']?(-?\d+)[\"']?\s*\.?\s*")
DATE_RE = re.compile(r"\s*[\"']?(\d{4}-\d{2}-\d{2})[\"']?\s*\.?\s*")


def extract_final(text: str) -> str:
    text = (text or "").strip()
    marker = text.lower().rfind("answer:")
    if marker >= 0:
        text = text[marker + len("answer:"):].strip()
    else:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        text = lines[-1] if lines else ""
    return text.strip().strip("\"'")


def extract_ok(row: dict, output: str) -> bool:
    """Whether a final answer of the expected shape can be extracted."""
    final = extract_final(output)
    kind = row["check"]["kind"]
    if kind == "integer":
        return bool(INTEGER_RE.fullmatch(final))
    if kind == "iso_date":
        return bool(DATE_RE.fullmatch(final))
    return False


def score(row: dict, output: str) -> bool:
    final = extract_final(output)
    kind = row["check"]["kind"]
    if kind == "integer":
        match = INTEGER_RE.fullmatch(final)
        return bool(match and int(match.group(1)) == row["check"]["value"])
    if kind == "iso_date":
        match = DATE_RE.fullmatch(final)
        return bool(match and match.group(1) == row["check"]["value"])
    return False


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "skills_v24"))
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--skills", default="arith,date")
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=96)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    data = Path(args.data_dir)
    skills = [name.strip() for name in args.skills.split(",") if name.strip()]
    rows = {name: load(data / f"{name}_holdout.jsonl") for name in skills}
    if args.limit:
        rows = {name: values[:args.limit] for name, values in rows.items()}

    print(f"loading {args.adapter} ...", flush=True)
    started = time.time()
    model, tokenizer = _load(args.base, {"base": args.adapter},
                             args.device, False)
    print(f"loaded in {time.time() - started:.1f}s", flush=True)

    report = {"adapter": args.adapter, "skills": {}}
    for name, skill_rows in rows.items():
        results = []
        for index, row in enumerate(skill_rows):
            output = _generate(model, tokenizer, "base", row["prompt"],
                               args.max_new)
            ok = score(row, output)
            results.append({
                "id": row["id"], "template": row["template"],
                "prompt": row["prompt"], "output": output,
                "final": extract_final(output), "expected": row["final"],
                "passed": bool(ok), "extracted": extract_ok(row, output),
            })
            print(f"[{name} {index + 1}/{len(skill_rows)}] "
                  f"{'PASS' if ok else 'fail'} {row['id']} "
                  f"final={results[-1]['final']!r} expected={row['final']}",
                  flush=True)
        passed = sum(item["passed"] for item in results)
        extracted = sum(item["extracted"] for item in results)
        by_template = {}
        for item in results:
            bucket = by_template.setdefault(item["template"],
                                            {"passed": 0, "total": 0})
            bucket["total"] += 1
            bucket["passed"] += int(item["passed"])
        report["skills"][name] = {
            "passed": passed, "total": len(results),
            "rate": round(passed / len(results), 4) if results else 0.0,
            "extracted": extracted,
            "extraction_rate": (round(extracted / len(results), 4)
                                if results else 0.0),
            "by_template": by_template, "rows": results}
    report["elapsed_seconds"] = round(time.time() - started, 1)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({name: {k: value[k] for k in
                             ("passed", "total", "rate", "extraction_rate",
                              "by_template")}
                      for name, value in report["skills"].items()},
                     indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
