"""Sampling-based verifier pipeline diagnostic for the next instruction branch.

For each prompt with a parsed exact-format rule, generate ``k`` samples per
adapter (base, format, hard), verify every candidate with the same checker as
the released pipeline, and keep the first passing answer. Prompts without a
parsed rule use one greedy base answer, matching the 4.9.0 fallback.

This is a development diagnostic, not a release gate. A formal gate needs a
fresh frozen holdout and a pre-registration.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from atomzero.instruction_verifier import parse_check, select_answer  # noqa: E402
from atomzero.verifier_pipeline import _generate, _load  # noqa: E402

TARGETED = ("json_keys", "max_words", "contains_all", "bullet_count",
            "starts_with")


def _load_holdout(module_name: str):
    module = importlib.import_module(module_name)
    return list(module.HOLDOUT)


def _generate_sample(model, tokenizer, adapter: str, prompt: str,
                     max_new: int, seed: int, temperature: float,
                     top_p: float, do_sample: bool = True) -> str:
    import torch

    torch.manual_seed(seed)
    model.set_adapter(adapter)
    inputs = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        add_generation_prompt=True, return_tensors="pt",
        return_dict=True).to(model.device)
    with torch.inference_mode():
        output = model.generate(
            **inputs, max_new_tokens=max_new, do_sample=do_sample,
            temperature=temperature if do_sample else None,
            top_p=top_p if do_sample else None,
            pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True).strip()


def _candidate_seed(prompt: str, adapter: str, sample: int) -> int:
    import hashlib

    digest = hashlib.sha256(
        f"{prompt}|{adapter}|{sample}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % (2 ** 31)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holdout", default="research.instruction_holdout45")
    parser.add_argument("--ids", default="",
                        help="comma-separated prompt ids; default all")
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--include-greedy", action="store_true",
                        help="add one greedy candidate per adapter first")
    parser.add_argument("--seed-mode", choices=("row", "prompt"),
                        default="row")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--top-p", type=float, default=0.9)
    parser.add_argument("--max-new", type=int, default=96)
    parser.add_argument("--seed", type=int, default=1200)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--out", required=True)
    parser.add_argument("--base",
                        default="byjameson/atom-zero-1.5b-instruction-v11b-s23")
    parser.add_argument(
        "--format",
        default=str(ROOT / "dist" / "release_490" /
                    "atom-zero-1.5b-instruction-v14-s13"))
    parser.add_argument(
        "--hard",
        default=str(ROOT / "dist" / "release_490" /
                    "atom-zero-1.5b-instruction-v16-hard-s17"))
    args = parser.parse_args(argv)

    rows = _load_holdout(args.holdout)
    wanted = {item.strip() for item in args.ids.split(",") if item.strip()}
    if wanted:
        rows = [row for row in rows if row[0] in wanted]
    if not rows:
        raise SystemExit("no rows selected")

    print(f"loading model on {args.device} ...", flush=True)
    started = time.time()
    model, tokenizer = _load(
        "byjameson/atom-zero-1.5b",
        {"base": args.base, "format": args.format, "hard": args.hard},
        args.device, False)
    print(f"loaded in {time.time() - started:.1f}s; {len(rows)} rows",
          flush=True)

    out_rows = []
    for row_index, (row_id, gold, prompt, gold_check) in enumerate(rows):
        parsed = parse_check(prompt)
        adapters = ("base", "format", "hard")
        candidates = []
        if parsed is not None:
            for adapter_index, adapter in enumerate(adapters):
                if args.include_greedy:
                    answer = _generate(model, tokenizer, adapter, prompt,
                                       args.max_new)
                    candidates.append({"adapter": adapter,
                                       "sample": "greedy",
                                       "answer": answer})
                for sample_index in range(args.k):
                    if args.seed_mode == "prompt":
                        seed = _candidate_seed(prompt, adapter,
                                               sample_index)
                    else:
                        seed = (args.seed + row_index * 100 +
                                adapter_index * 10 + sample_index)
                    answer = _generate_sample(
                        model, tokenizer, adapter, prompt, args.max_new,
                        seed, args.temperature, args.top_p)
                    candidates.append({"adapter": adapter,
                                       "sample": sample_index,
                                       "answer": answer})
        else:
            answer = _generate(model, tokenizer, "base", prompt, args.max_new)
            candidates.append({"adapter": "base", "sample": 0,
                               "answer": answer})

        answers = [candidate["answer"] for candidate in candidates]
        chosen, kind, check, passed = select_answer(prompt, answers)
        fallback_ok = False
        if chosen is None and parsed is not None:
            # Match 4.9.0 fallback: greedy base answer.
            fallback = _generate(model, tokenizer, "base", prompt,
                                 args.max_new)
            candidates.append({"adapter": "base", "sample": "fallback",
                               "answer": fallback})
            _fb_index, _kind, _check, fb_passed = select_answer(
                prompt, [fallback])
            fallback_ok = bool(fb_passed and fb_passed[0])
        final = candidates[chosen] if chosen is not None else {
            "adapter": "base", "sample": "fallback",
            "answer": candidates[-1]["answer"]}
        out_rows.append({
            "id": row_id,
            "type": gold,
            "parsed": kind,
            "check": check,
            "passed": bool(chosen is not None and passed[chosen]) or fallback_ok,
            "union_passed": any(passed) or fallback_ok,
            "fallback_passed": fallback_ok,
            "source": final["adapter"],
            "sample": final["sample"],
            "answer": final["answer"],
            "candidates": candidates,
            "gold_check": gold_check,
        })
        done = len(out_rows)
        rate = sum(item["passed"] for item in out_rows) / done
        print(f"[{done}/{len(rows)}] {row_id} "
              f"{'PASS' if out_rows[-1]['passed'] else 'fail'} "
              f"{out_rows[-1]['source']} ({rate:.3f})", flush=True)

    by_type: dict[str, dict] = {}
    for item in out_rows:
        bucket = by_type.setdefault(item["type"], {"passed": 0, "total": 0})
        bucket["total"] += 1
        bucket["passed"] += int(item["passed"])
    total_passed = sum(item["passed"] for item in out_rows)
    report = {
        "holdout": args.holdout,
        "rows_total": len(out_rows),
        "k": args.k,
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_new": args.max_new,
        "seed": args.seed,
        "overall": {"passed": total_passed, "total": len(out_rows)},
        "by_type": by_type,
        "targeted": {name: by_type.get(name, {}).get("passed")
                     for name in TARGETED},
        "targeted_total": sum(
            value for value in (by_type.get(name, {}).get("passed")
                                for name in TARGETED)
            if isinstance(value, int)),
        "unknown": by_type.get("unknown", {}).get("passed"),
        "rows": out_rows,
    }
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(json.dumps({
        "overall": report["overall"],
        "targeted_total": report["targeted_total"],
        "unknown": report["unknown"],
        "by_type": report["by_type"],
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
