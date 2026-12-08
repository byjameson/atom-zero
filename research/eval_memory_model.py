"""Compare flat transcripts with typed memory in a real model loop.

Each case is a short conversation with a state transition (cancel, revoke,
permit). The same final question is asked twice: once with the full flat
transcript and once with the compiled ``ConversationMemory`` context. A local
1.5B model answers greedily; the score checks that the expected current value
is present and the stale value is absent.

    python research/eval_memory_model.py --dry-run
    python research/eval_memory_model.py --model <local-snapshot> \
        --out research/results/memory_model_compare.json
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from atomzero.conversation_memory import ConversationMemory

CASES = [
    {
        "name": "cancelled_task",
        "turns": [
            "Please upload the dataset.",
            "Please check the training logs.",
            "Cancel the training logs check.",
        ],
        "question": "Which tasks are open right now? Answer with the task names only.",
        "expected": ["upload the dataset", "dataset"],
        "forbidden": ["logs"],
    },
    {
        "name": "cancelled_then_new_task",
        "turns": [
            "Send the report.",
            "Cancel the report.",
            "Send the invoice.",
        ],
        "question": "Which tasks are open right now? Name the task only.",
        "expected": ["invoice"],
        "forbidden": ["report"],
    },
    {
        "name": "permitted_constraint",
        "turns": [
            "Never use paid GPUs.",
            "You can now use paid GPUs.",
        ],
        "question": "Are paid GPUs allowed now? Answer yes or no.",
        "expected": ["yes"],
        "forbidden": ["no", "not allowed"],
    },
    {
        "name": "revoked_rule",
        "turns": [
            "Always run the tests before publishing.",
            "Cancel that rule.",
        ],
        "question": "Which rules are active now? If none, say none.",
        "expected": ["none", "no active", "no rules"],
        "forbidden": ["tests", "always"],
    },
    {
        "name": "permit_then_new_constraint",
        "turns": [
            "Never use paid GPUs.",
            "You can now use paid GPUs.",
            "Never use more than one GPU at a time.",
        ],
        "question": "Which constraint is active now? Answer with the constraint only.",
        "expected": ["more than one gpu"],
        "forbidden": ["paid gpu"],
    },
    {
        "name": "two_tasks_one_cancelled",
        "turns": [
            "Upload the dataset.",
            "Check the logs.",
            "Cancel the logs check.",
        ],
        "question": "Which task is still open? Name it only.",
        "expected": ["upload the dataset", "dataset"],
        "forbidden": ["logs"],
    },
]


def flat_transcript(case: dict) -> str:
    return "\n".join(f"User: {turn}" for turn in case["turns"])


def typed_context(case: dict) -> tuple[str, ConversationMemory]:
    memory = ConversationMemory(":memory:")
    for turn in case["turns"]:
        memory.add_turn("bench", "user", turn)
    return memory.context("bench", query=case["question"], max_chars=1200,
                          include_ids=False), memory


def prompt(system: str, context: str, question: str) -> str:
    return (f"{system}\n\n{context}\n\nQuestion: {question}\nAnswer:")


def score(text: str, expected: list[str], forbidden: list[str]) -> bool:
    low = text.lower()
    has_expected = any(item in low for item in expected)
    has_forbidden = any(item in low for item in forbidden)
    return has_expected and not has_forbidden


def run_dry() -> dict:
    rows = []
    for case in CASES:
        context, memory = typed_context(case)
        rows.append({
            "name": case["name"],
            "flat": flat_transcript(case),
            "typed": context,
            "transitions": len(memory.export("bench")["events"]),
        })
        memory.close()
    return {"cases": rows}


def run_model(model_path: str, out: Path) -> dict:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForCausalLM.from_pretrained(
        model_path, torch_dtype=torch.float16,
        device_map={"": 0})
    model.eval()
    system = ("You answer questions about the current state. Use the provided "
              "memory. Reply with the requested value only. Do not repeat "
              "headings, labels, record IDs, the question, or the transcript.")
    rows = []
    for case in CASES:
        typed, memory = typed_context(case)
        memory.close()
        variants = {"flat": flat_transcript(case), "typed": typed}
        for mode, context in variants.items():
            shown = context or "(none)"
            text = prompt(system, f"Memory:\n{shown}", case["question"])
            messages = [{"role": "user", "content": text}]
            inputs = tokenizer.apply_chat_template(
                messages, add_generation_prompt=True,
                return_tensors="pt", return_dict=True).to(model.device)
            started = time.perf_counter()
            with torch.inference_mode():
                generated = model.generate(
                    **inputs, max_new_tokens=48, do_sample=False,
                    pad_token_id=tokenizer.eos_token_id)
            elapsed = time.perf_counter() - started
            answer = tokenizer.decode(
                generated[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True).strip()
            rows.append({
                "case": case["name"],
                "mode": mode,
                "prompt_tokens": int(inputs["input_ids"].shape[1]),
                "answer": answer,
                "passed": score(answer, case["expected"],
                                case["forbidden"]),
                "elapsed_s": round(elapsed, 2),
            })
            print(case["name"], mode, "PASS" if rows[-1]["passed"] else "FAIL",
                  repr(answer[:120]), flush=True)
    summary = {}
    for mode in ("flat", "typed"):
        selected = [row for row in rows if row["mode"] == mode]
        summary[mode] = {
            "passed": sum(1 for row in selected if row["passed"]),
            "total": len(selected),
            "mean_prompt_tokens": round(
                sum(row["prompt_tokens"] for row in selected) / len(selected), 1),
        }
    data = {"model": model_path, "summary": summary, "rows": rows}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return data


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="")
    parser.add_argument("--out", default="research/results/memory_model_compare.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(run_dry(), indent=2, ensure_ascii=False))
        return 0
    if not args.model:
        raise SystemExit("--model is required unless --dry-run")
    run_model(args.model, Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
