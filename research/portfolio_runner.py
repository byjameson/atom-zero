"""Run the six-model 1.5B coding portfolio on one buggy file.

Each candidate proposes a fix; the tests decide. The first candidate whose
patch passes wins. This is the release-candidate runner behind the measured
portfolio results; it does not change any weights.
"""
from __future__ import annotations

import argparse
import gc
import json
import shlex
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from research import agent_coding_loop  # noqa: E402

DEFAULT_CANDIDATES = [
    ("base", ""),
    ("lora_v1", "/models/atom-zero-mbpp-lora-15b"),
    ("lora_v2", "/models/atom-zero-mbpp-lora-15b-v2"),
    ("distill_v3", "/models/atom-zero-distill-v3"),
    ("distill_v4_pilot", "/models/atom-zero-selfdistill-v4"),
    ("distill_v4_full", "/models/atom-zero-selfdistill-v4-374"),
]


def _parse_candidate(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("expected LABEL=PATH")
    label, path = value.split("=", 1)
    return label.strip(), path.strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", required=True,
                        help="directory containing the buggy file and tests")
    parser.add_argument("--target-file", default="buggy.py")
    parser.add_argument("--test-command", required=True,
                        help="shell command run inside the copied task dir")
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument("--adapter", action="append", type=_parse_candidate,
                        default=[], help="LABEL=PATH; repeatable")
    parser.add_argument("--attempts", type=int, default=2)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--out", default="portfolio_fix.py")
    parser.add_argument("--report", default="portfolio_run.json")
    parser.add_argument("--max-new", type=int, default=256)
    parser.add_argument("--prompt-mode", choices=["repair", "generate"],
                        default="generate",
                        help="generate uses the task docstring/signature; "
                             "repair uses the current file and test failure")
    args = parser.parse_args(argv)

    source = Path(args.source_dir).resolve()
    if not (source / args.target_file).is_file():
        raise SystemExit(f"missing {args.target_file} in {source}")
    candidates = args.adapter or DEFAULT_CANDIDATES
    if not any(label == "base" for label, _ in candidates):
        candidates = [("base", "")] + candidates

    import torch

    report = {"source": str(source), "base": args.base,
              "test_command": args.test_command, "candidates": []}
    winner = None
    for label, adapter in candidates:
        if adapter and not Path(adapter).exists():
            print(f"skip {label}: missing {adapter}", flush=True)
            report["candidates"].append(
                {"label": label, "adapter": adapter, "status": "missing"})
            continue
        proposer = agent_coding_loop.hf_proposer(
            args.base, args.device, max_new=args.max_new, adapter=adapter,
            prompt_mode=args.prompt_mode)
        task = agent_coding_loop.CodingTask(
            name=source.name,
            source_dir=source,
            target_file=args.target_file,
            test_command=shlex.split(args.test_command),
            prompt="",
        )
        loop = agent_coding_loop.run_loop(
            task, proposer, max_attempts=args.attempts, keep=True,
            skill_library=None)
        attempts = loop["attempts"]
        row = {
            "label": label,
            "adapter": adapter,
            "pass_at_1": bool(attempts and attempts[0]["passed"]),
            "pass_at_k": bool(loop["success"]),
            "attempts": [
                {"attempt": item["attempt"], "passed": item["passed"],
                 "tests_passed": item["tests_passed"],
                 "tests_failed": item["tests_failed"]}
                for item in attempts
            ],
        }
        report["candidates"].append(row)
        print("candidate", label, row["pass_at_1"], row["pass_at_k"],
              flush=True)
        if loop["success"] and winner is None:
            workdir = Path(loop["workdir"])
            shutil.copyfile(workdir / args.target_file, args.out)
            winner = label
            report["winner"] = label
            shutil.rmtree(workdir, ignore_errors=True)
        elif loop["workdir"]:
            shutil.rmtree(loop["workdir"], ignore_errors=True)
        del proposer
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        if winner:
            break

    Path(args.report).write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"winner": winner, "report": args.report,
                      "out": args.out}, indent=2))
    return 0 if winner else 1


if __name__ == "__main__":
    raise SystemExit(main())
