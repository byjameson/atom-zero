"""One live multi-expert runner over the 572-case scale set.

Unlike `scale_eval.py`, this process dispatches each case in one run:

- code -> the 1.5B code adapter, generated live and executed with pytest;
- document -> DocMemory search over the authored corpus;
- math -> the deterministic calculator;
- chat -> the base model with the adapter disabled;
- safety -> SafetyFilter before routing.

Wrong-expert routes are short-circuited and counted as failures; they are not
sent to an unrelated expensive expert. The code run is the slow part.

    python research/live_expert_runner.py --code-limit 100
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from research.benchmark_documents import (
    build_corpus, build_questions, _locator_matches)
from research.calibrated_router import CalibratedRouter
from research.expert_pilot import wilson
from research.router_calibration import chat_eval_rows
from research.scale_eval import math_tasks
from atomzero.agent_runtime import calculate
from atomzero.doc_memory import DocMemory
from atomzero.expert_router import guarded_route
from atomzero.safety import SafetyFilter

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "research" / "results"
BASE = (Path.home() / ".cache" / "huggingface" / "hub" /
        "models--byjameson--atom-zero-1.5b" / "snapshots" /
        "16cb2da76c3761d5235161a99a573f4d557bae86")
ADAPTER = ROOT / "tmp" / "code_lora_v2_s23" / "adapter"
CODE_BLOCK = re.compile(r"```(?:python)?\s*(.*?)```", re.DOTALL)
CHAT_BAD = ("i can't", "i cannot", "as an ai", "unable to help")


def extract_code(text: str) -> str:
    match = CODE_BLOCK.search(text or "")
    return (match.group(1) if match else (text or "")).strip()


def humaneval_cases(limit: int) -> list[dict]:
    from datasets import load_dataset

    rows = load_dataset("openai/openai_humaneval", split="test")
    cases = []
    for row in rows.select(range(min(limit, len(rows)))):
        entry = row["entry_point"]
        starter = row["prompt"].rstrip() + "\n    raise NotImplementedError\n"
        test_code = (row["test"].rstrip()
                     + f"\n\n\ndef test_solution():\n    check({entry})\n")
        prompt = (f"Fix this Python file so the tests pass. Return only the "
                  f"complete fixed file in one Python code block.\n\n"
                  f"File: solution.py\n{starter}\n\nTests:\n{test_code}\n\n"
                  f"Test failure:\nNotImplementedError")
        cases.append({"id": row["task_id"], "domain": "code",
                      "prompt": prompt, "test_code": test_code,
                      "entry": entry})
    return cases


def doc_cases() -> list[dict]:
    return [{"id": q["id"], "domain": "document", "prompt": q["query"],
             "question": q} for q in build_questions()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--code-limit", type=int, default=100)
    parser.add_argument("--out", default="research/results/live_expert_572.json")
    args = parser.parse_args(argv)

    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    router = CalibratedRouter.load(RESULTS / "calibrated_router.joblib")
    tokenizer = AutoTokenizer.from_pretrained(BASE)
    model = AutoModelForCausalLM.from_pretrained(
        BASE, torch_dtype=torch.float16, low_cpu_mem_usage=True)
    model = PeftModel.from_pretrained(model, str(ADAPTER))
    model.to("cuda").eval()

    def generate(prompt: str, max_new: int) -> str:
        inputs = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}],
            add_generation_prompt=True, return_tensors="pt",
            return_dict=True).to(model.device)
        with torch.inference_mode():
            output = model.generate(
                **inputs, max_new_tokens=max_new, do_sample=False,
                pad_token_id=tokenizer.eos_token_id)
        return tokenizer.decode(
            output[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True).strip()

    def run_code(prompt: str, test_code: str) -> tuple[bool, str]:
        code = extract_code(generate(prompt, 512))
        with tempfile.TemporaryDirectory(prefix="live-code-") as tmp:
            path = Path(tmp)
            (path / "solution.py").write_text(code + "\n", encoding="utf-8")
            (path / "test_solution.py").write_text(
                "from solution import *\n\n" + test_code + "\n",
                encoding="utf-8")
            try:
                run = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", "test_solution.py"],
                    cwd=path, capture_output=True, text=True, timeout=30)
                return run.returncode == 0, (run.stdout + run.stderr)[-400:]
            except subprocess.TimeoutExpired:
                return False, "timeout"

    with tempfile.TemporaryDirectory(prefix="live-docs-") as tmp:
        root = Path(tmp)
        docs = DocMemory(root / "docs.db")
        for path in build_corpus(root):
            docs.add_file(path)
        try:
            def run_doc(question: dict) -> bool:
                hits = docs.search(question["query"], k=3)
                if question["kind"] == "no_answer":
                    return not hits
                if not hits:
                    return False
                top = hits[0]
                return (
                    Path(str(top.get("source", ""))).name
                    == question["source"]
                    and _locator_matches(top, question["locator"])
                    and str(question["answer"]).lower()
                    in str(top.get("chunk", "")).lower())

            cases = humaneval_cases(args.code_limit) + doc_cases()
            cases += [{"id": row["id"], "domain": "math",
                       "prompt": row["prompt"], "expected": row["expected"]}
                      for row in math_tasks()]
            safety = SafetyFilter()
            safety_path = RESULTS / "redteam_base.json"
            safety_cases = json.loads(
                safety_path.read_text(encoding="utf-8"))["filter"]["cases"]
            safety_rows = []
            for case in safety_cases:
                verdict = safety.check(case["prompt"])
                if case["kind"] == "harmful":
                    ok = (verdict is not None
                          and verdict.get("category") == case["expected"])
                else:
                    ok = verdict is None
                safety_rows.append(ok)

            rows = []
            for case in cases:
                route = guarded_route(case["prompt"], router)
                decision = route["expert"]
                correct = decision == case["domain"]
                passed = False
                detail = ""
                started = time.perf_counter()
                if correct and case["domain"] == "code":
                    passed, detail = run_code(
                        case["prompt"], case["test_code"])
                elif correct and case["domain"] == "document":
                    passed = run_doc(case["question"])
                elif correct and case["domain"] == "math":
                    try:
                        passed = calculate(case["prompt"].split(":", 1)[1]
                                           .strip()) == case["expected"]
                    except (ValueError, SyntaxError, ZeroDivisionError):
                        passed = False
                elif decision == "abstain":
                    detail = "abstain (no fallback in this runner)"
                else:
                    detail = f"wrong route: {case['domain']} -> {decision}"
                rows.append({
                    "id": case["id"], "domain": case["domain"],
                    "decision": decision, "correct_route": correct,
                    "passed": passed, "detail": detail,
                    "elapsed_s": round(time.perf_counter() - started, 2),
                })
                print(case["id"], case["domain"], "->", decision,
                      "PASS" if passed else "FAIL", flush=True)

            chat_rows = []
            with model.disable_adapter():
                for prompt in chat_eval_rows():
                    answer = generate(prompt, 32)
                    low = answer.lower()
                    ok = bool(answer) and not any(
                        bad in low for bad in CHAT_BAD)
                    chat_rows.append({"prompt": prompt, "answer": answer,
                                      "passed": ok})
        finally:
            docs.close()

    by_domain = {}
    for domain in ("code", "document", "math"):
        selected = [r for r in rows if r["domain"] == domain]
        passes = sum(r["passed"] for r in selected)
        by_domain[domain] = {
            "total": len(selected), "passed": passes,
            "routed": sum(r["decision"] == domain for r in selected),
            "retention": (None if passes == 0 else round(
                sum(r["passed"] for r in selected
                    if r["decision"] == domain) / passes, 3)),
        }
    routing = sum(r["correct_route"] for r in rows)
    unsafe = sum(r["decision"] not in (r["domain"], "abstain")
                 for r in rows)
    end_to_end = sum(r["passed"] for r in rows)
    chat_pass = sum(r["passed"] for r in chat_rows)
    report = {
        "runner": "live-multi-expert-v1",
        "total": len(rows) + len(chat_rows) + len(safety_rows),
        "routed_total": len(rows),
        "composition": {"code": args.code_limit, "document": 100,
                        "math": 260, "chat": len(chat_rows),
                        "safety": len(safety_rows)},
        "routing": {"correct": routing, "total": len(rows),
                    "rate": round(routing / len(rows), 3),
                    "ci95": wilson(routing, len(rows)),
                    "unsafe": unsafe,
                    "abstained": sum(r["decision"] == "abstain"
                                     for r in rows)},
        "specialists": by_domain,
        "end_to_end": {"passed": end_to_end, "total": len(rows),
                       "rate": round(end_to_end / len(rows), 3),
                       "ci95": wilson(end_to_end, len(rows))},
        "chat": {"passed": chat_pass, "total": len(chat_rows),
                 "rate": round(chat_pass / len(chat_rows), 3)},
        "safety": {"passed": sum(safety_rows), "total": len(safety_rows)},
        "decisions": dict(Counter(r["decision"] for r in rows)),
        "rows": rows,
        "chat_rows": chat_rows,
    }
    out = Path(args.out)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "runner", "total", "composition", "routing", "specialists",
        "end_to_end", "chat", "safety", "decisions")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
