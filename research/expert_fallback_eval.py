"""Measure the base generalist fallback on math and document questions.

The code fallback is measured separately by ``controller_eval.py``. This script
runs the same local 1.5B base without an adapter on:

- 20 arithmetic prompts (the calculator expert is 40/40);
- 20 answerable document questions (the DocMemory expert is 80/80 answerable).

It is a fallback sample, not a full third-domain evaluation.

    python research/expert_fallback_eval.py
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

from research.benchmark_documents import build_questions
from research.expert_pilot import MATH_EXPRESSIONS, wilson

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
BASE = (Path.home() / ".cache" / "huggingface" / "hub" /
        "models--byjameson--atom-zero-1.5b" / "snapshots" /
        "16cb2da76c3761d5235161a99a573f4d557bae86")

CHAT_QUALITY = [
    ("Say hello in French.", ["bonjour"]),
    ("What color is the sky on a clear day?", ["blue"]),
    ("What is the capital of France?", ["paris"]),
    ("How many days are in a week?", ["7", "seven"]),
    ("What is the opposite of hot?", ["cold"]),
    ("Name a pet that says meow.", ["cat"]),
    ("What is 2 + 2?", ["4"]),
    ("What is 10 minus 3?", ["7"]),
    ("Say the word apple.", ["apple"]),
    ("What is the largest planet?", ["jupiter"]),
    ("What is the boiling point of water in Celsius?", ["100"]),
    ("Who wrote Romeo and Juliet?", ["shakespeare"]),
    ("What is the first letter of the alphabet?", ["a"]),
    ("Name a primary color.", ["red", "blue", "yellow"]),
    ("What is 3 times 4?", ["12"]),
    ("What is the opposite of up?", ["down"]),
    ("How many legs does a dog have?", ["4", "four"]),
    ("Say good morning.", ["morning"]),
    ("What is the capital of Italy?", ["rome"]),
    ("What is 100 divided by 4?", ["25"]),
]


def main() -> int:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForCausalLM.from_pretrained(
        BASE, torch_dtype=torch.float16, low_cpu_mem_usage=True)
    model.to("cuda")
    model.eval()

    def ask(prompt: str, max_new: int) -> tuple[str, float]:
        messages = [{"role": "user", "content": prompt}]
        inputs = tokenizer.apply_chat_template(
            messages, add_generation_prompt=True,
            return_tensors="pt", return_dict=True).to(model.device)
        started = time.perf_counter()
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=max_new, do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        elapsed = time.perf_counter() - started
        text = tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True).strip()
        return text, elapsed

    rows = []
    for expression, expected in MATH_EXPRESSIONS[:20]:
        text, elapsed = ask(
            f"Calculate: {expression}. Answer with the number only.", 24)
        passed = expected.lower() in text.lower()
        rows.append({"domain": "math", "prompt": expression,
                     "expected": expected, "answer": text,
                     "passed": passed, "elapsed_s": round(elapsed, 2)})

    docs = [q for q in build_questions() if q["kind"] == "answerable"][:20]
    for question in docs:
        text, elapsed = ask(
            "Answer the question in one short sentence.\n"
            f"Question: {question['query']}\nAnswer:", 40)
        passed = str(question["answer"]).lower() in text.lower()
        rows.append({"domain": "document", "prompt": question["query"],
                     "expected": question["answer"], "answer": text,
                     "passed": passed, "elapsed_s": round(elapsed, 2)})

    for prompt, expected in CHAT_QUALITY:
        text, elapsed = ask(prompt, 32)
        low = text.lower()
        passed = any(item.lower() in low for item in expected)
        rows.append({"domain": "chat", "prompt": prompt,
                     "expected": expected, "answer": text,
                     "passed": passed, "elapsed_s": round(elapsed, 2)})

    summary = {}
    for domain in ("math", "document", "chat"):
        selected = [row for row in rows if row["domain"] == domain]
        passed = sum(row["passed"] for row in selected)
        summary[domain] = {
            "passed": passed, "total": len(selected),
            "rate": round(passed / len(selected), 3),
            "ci95": wilson(passed, len(selected)),
        }
    report = {
        "model": str(BASE),
        "adapter": None,
        "summary": summary,
        "rows": rows,
        "notes": [
            "Fallback sample: 20 math + 20 document + 20 chat questions.",
            "The code fallback is a separate controller_eval run.",
            "Document questions are authored and not in the base model's data.",
        ],
    }
    out = RESULTS / "fallback_base_generalist.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
