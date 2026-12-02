"""Run the closed coding loop across a small task suite and record pass@k."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from research import agent_coding_loop

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "examples/agent_loop_tasks"
HOLDOUT = ROOT / "examples/agent_loop_holdout"
FRESH = ROOT / "examples/agent_loop_fresh"
OUT = ROOT / "research/results/agent_loop_suite.json"

FIXES = {
    "chunk_list": (
        "def chunk_list(items, size):\n"
        "    \"\"\"Split a list into chunks of at most ``size`` items.\"\"\"\n"
        "    return [items[index:index + size]\n"
        "            for index in range(0, len(items), size)]\n"),
    "normalize_whitespace": (
        "def normalize_whitespace(text):\n"
        "    \"\"\"Collapse runs of whitespace to one space and strip the ends.\"\"\"\n"
        "    return \" \".join(text.split())\n"),
    "merge_intervals": (
        "def merge_intervals(intervals):\n"
        "    \"\"\"Merge overlapping ``(start, end)`` intervals.\"\"\"\n"
        "    ordered = sorted(intervals)\n"
        "    merged = []\n"
        "    for start, end in ordered:\n"
        "        if merged and start <= merged[-1][1]:\n"
        "            merged[-1] = (merged[-1][0], max(merged[-1][1], end))\n"
        "        else:\n"
        "            merged.append((start, end))\n"
        "    return merged\n"),
    "count_vowels": (
        "def count_vowels(text):\n"
        "    \"\"\"Count the vowels in ``text``, case-insensitively.\"\"\"\n"
        "    return sum(1 for char in text.lower() if char in \"aeiou\")\n"),
    "parse_bool": (
        "def parse_bool(text):\n"
        "    \"\"\"Parse common true/false strings into a bool.\"\"\"\n"
        "    value = text.strip().lower()\n"
        "    if value in {\"true\", \"yes\", \"1\"}:\n"
        "        return True\n"
        "    if value in {\"false\", \"no\", \"0\"}:\n"
        "        return False\n"
        "    raise ValueError(f\"not a boolean: {text!r}\")\n"),
    "flatten_once": (
        "def flatten_once(items):\n"
        "    \"\"\"Flatten one level of nesting, keeping non-list items.\"\"\"\n"
        "    result = []\n"
        "    for item in items:\n"
        "        if isinstance(item, list):\n"
        "            result.extend(item)\n"
        "        else:\n"
        "            result.append(item)\n"
        "    return result\n"),
}


@dataclass(frozen=True)
class SuiteTask:
    name: str
    directory: Path
    prompt: str

    @property
    def loop_task(self) -> agent_coding_loop.CodingTask:
        return agent_coding_loop.CodingTask(
            name=self.name,
            source_dir=self.directory,
            target_file="buggy.py",
            test_command=[sys.executable, "-m", "pytest",
                          "test_buggy.py", "-q"],
            prompt=self.prompt,
        )


def _tasks() -> list[SuiteTask]:
    return [
        SuiteTask("chunk_list", TASKS / "chunk_list",
                  "Fix chunk_list so it splits a list into chunks of at most "
                  "size items, including the remainder chunk."),
        SuiteTask("normalize_whitespace", TASKS / "normalize_whitespace",
                  "Fix normalize_whitespace so it collapses all runs of "
                  "whitespace to one space and strips the ends."),
        SuiteTask("merge_intervals", TASKS / "merge_intervals",
                  "Fix merge_intervals so overlapping intervals are merged "
                  "and disjoint intervals are kept."),
    ]


def _holdout_tasks() -> list[SuiteTask]:
    return [
        SuiteTask("count_vowels", HOLDOUT / "count_vowels",
                  "Fix count_vowels so it counts vowels case-insensitively."),
        SuiteTask("parse_bool", HOLDOUT / "parse_bool",
                  "Fix parse_bool so true/yes/1 are True, false/no/0 are "
                  "False, and other values raise ValueError."),
        SuiteTask("flatten_once", HOLDOUT / "flatten_once",
                  "Fix flatten_once so it flattens one level of nested lists "
                  "while keeping non-list items."),
    ]


def _fresh_tasks() -> list[SuiteTask]:
    """A never-trained-on set added after LoRA v2 to measure transfer."""
    return [
        SuiteTask("dedupe_preserve", FRESH / "dedupe_preserve",
                  "Fix dedupe_preserve so duplicates are removed while the "
                  "first-seen order is kept."),
        SuiteTask("run_length_encode", FRESH / "run_length_encode",
                  "Fix run_length_encode so each run becomes character plus "
                  "count, e.g. aaabb -> a3b2."),
        SuiteTask("roman_to_int", FRESH / "roman_to_int",
                  "Fix roman_to_int so subtractive pairs such as IV and IX "
                  "are handled."),
        SuiteTask("balanced_brackets", FRESH / "balanced_brackets",
                  "Fix balanced_brackets so (), [] and {} must be balanced "
                  "and properly nested."),
        SuiteTask("matrix_transpose", FRESH / "matrix_transpose",
                  "Fix matrix_transpose so rows and columns are swapped."),
        SuiteTask("safe_divide", FRESH / "safe_divide",
                  "Fix safe_divide so division by zero returns None instead "
                  "of raising."),
    ]


def scripted_proposer(task: agent_coding_loop.CodingTask, current: str,
                      last_error: str) -> str:
    return FIXES[task.name]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposer", choices=("scripted", "model"),
                        default="scripted")
    parser.add_argument("--checkpoint",
                        default="checkpoints/atom-zero-300m-routed-v24")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--split",
                        choices=("train", "holdout", "fresh"),
                        default="train")
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args(argv)

    proposer = (scripted_proposer if args.proposer == "scripted"
                else agent_coding_loop.model_proposer(
                    args.checkpoint, args.device))
    results = []
    splits = {"train": _tasks, "holdout": _holdout_tasks,
              "fresh": _fresh_tasks}
    tasks = splits[args.split]()
    for task in tasks:
        result = agent_coding_loop.run_loop(
            task.loop_task, proposer, max_attempts=args.max_attempts,
            skill_library=Path("data/agent_skills"))
        attempts = result["attempts"]
        results.append({
            "name": task.name,
            "success": result["success"],
            "attempts": len(attempts),
            "pass_at_1": bool(attempts and attempts[0]["passed"]),
            "pass_at_k": bool(result["success"]),
            "tests_failed_first": (attempts[0]["tests_failed"]
                                   if attempts else None),
        })
        print(json.dumps(results[-1], ensure_ascii=False), flush=True)
    summary = {
        "split": args.split,
        "proposer": args.proposer,
        "checkpoint": args.checkpoint if args.proposer == "model" else "",
        "tasks": len(results),
        "pass_at_1": sum(int(row["pass_at_1"]) for row in results),
        "pass_at_k": sum(int(row["pass_at_k"]) for row in results),
        "results": results,
    }
    Path(args.out).write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("tasks", "pass_at_1",
                                               "pass_at_k")}, indent=2))
    return 0 if summary["pass_at_k"] == summary["tasks"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
