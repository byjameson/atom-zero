"""Simulated product dispatcher for Applied Round1 skill fallback.

This script is a read-only simulation of the proposed product path; it does
not modify or import-wire product defaults. Dispatch order:

  1. deterministic exact tools first: route_accepted_tool(prompt) then
     parse_exact_skill(prompt); if handled, return the deterministic answer
     unchanged and never call the learned fallback;
  2. router gate: only route(prompt) in {"arith", "date"} may reach the
     learned fallback (base/safety/format prompts never invoke it);
  3. learned fallback output is strictly validated with eval_skill_trace
     extract_final + shape/kind check (integer or valid ISO date); any
     invalid/empty/None output returns None so the existing model path stays
     unchanged.

Primary metrics are computed on the frozen 720-row train-derived eval split
(360/family) using the pre-registered run JSONs through this dispatcher.
Latency is measured on CPU with warmup 20 then all 720 eval prompts. The
optional secondary holdout50 report hook is disabled by default and is never
run for the primary gate.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "research"))

import torch  # noqa: E402

from atomzero.accepted_tools import route_accepted_tool  # noqa: E402
from atomzero.skill_tools import parse_exact_skill  # noqa: E402
from eval_skill_trace import (  # noqa: E402
    DATE_RE, INTEGER_RE, extract_final)
from skill_v24_router import matrix_report, route  # noqa: E402

import jepa_applied_round1_aggregate as agg  # noqa: E402
import jepa_applied_round1_skill_fallback as r1  # noqa: E402

MODELS = ("rolece_final", "rolejepa_final")
PRIMARY_MODELS = ("rolejepa_final", "rolece_final")
FAMILIES = r1.FAMILIES
SEEDS = r1.SEEDS

LATENCY_MEDIAN_BUDGET_MS = 50.0
LATENCY_P95_BUDGET_MS = 150.0
LATENCY_DELTA_PCT = 5.0

DETERMINISTIC_PROBES = (
    {
        "name": "exact_skill_arith_t1",
        "kind": "exact_skill",
        "prompt": (
            "A bakery packs 4 boxes of 6 rolls and sells 3. How many rolls "
            "remain? End with 'Answer: <integer>'."),
    },
    {
        "name": "exact_skill_date_d1",
        "kind": "exact_skill",
        "prompt": (
            "Starting from 2026-01-12, advance 5 days. What date do you "
            "reach? End with 'Answer: YYYY-MM-DD'."),
    },
    {
        "name": "accepted_tool_time",
        "kind": "accepted_tool",
        "prompt": (
            "What time is 14:30 plus 45 minutes? End with "
            "'Answer: HH:MM'."),
    },
    {
        "name": "accepted_tool_weekday",
        "kind": "accepted_tool",
        "prompt": (
            "What day of the week is 2026-01-12? End with "
            "'Answer: Weekday'."),
    },
    {
        "name": "accepted_tool_gcd",
        "kind": "accepted_tool",
        "prompt": (
            "What is the greatest common divisor of 12 and 18? End with "
            "'Answer: <integer>'."),
    },
)


# --------------------------------------------------------------------------
# Strict validation + prompt-only masked step construction
# --------------------------------------------------------------------------

def validate_final_text(text: str, kind: str) -> str | None:
    """Extract a final answer and strictly validate shape/kind."""
    if text is None:
        return None
    final = extract_final(str(text))
    if kind == "integer":
        match = INTEGER_RE.fullmatch(final)
        if not match:
            return None
        try:
            return str(int(match.group(1)))
        except (TypeError, ValueError):
            return None
    if kind == "iso_date":
        match = DATE_RE.fullmatch(final)
        if not match:
            return None
        value = match.group(1)
        try:
            datetime.date.fromisoformat(value)
        except ValueError:
            return None
        return value
    return None


def strict_match(final: str | None, check: dict) -> bool:
    if final is None:
        return False
    kind = check.get("kind")
    if kind == "integer":
        try:
            return int(final) == int(check["value"])
        except (TypeError, ValueError):
            return False
    if kind == "iso_date":
        return str(final) == str(check["value"])
    return False


def _mask_prev(lhs: str, prev_result: str) -> str:
    return re.sub(r"(?<!\d)" + re.escape(prev_result) + r"(?!\d)",
                  "<mask>", lhs)


def prompt_to_masked_steps(prompt: str) -> list[str] | None:
    """Derive the masked step skeleton from a skills_v24 prompt only.

    This uses only prompt text (never the answer trace). For every train/eval
    skills_v24 row it matches parse_trace(row)["masked_steps"]; unknown
    templates return None so the product path falls back to the model.
    """
    text = " ".join(str(prompt or "").split())
    # arith a3 wording: tank starts with K litres and receives N cans of M.
    match = re.search(
        r"starts with (\d+) litres and receives (\d+) cans of "
        r"(\d+) litres", text)
    if match:
        k, n, m = match.groups()
        prod = int(n) * int(m)
        lhs2 = _mask_prev(f"{k} + {prod}", str(prod))
        return [f"{n} x {m} = <mask>", f"{lhs2} = <mask>"]
    # other arith templates: first two integers multiplied, third +/-.
    if "Answer: <integer>" in text:
        nums = re.findall(r"\d+", text)
        if len(nums) != 3:
            return None
        a, b, c = nums
        low = text.lower()
        if any(cue in low for cue in (
                "removed", "rejected", "uses ", "harvested", "ships ")):
            op = "-"
        elif any(cue in low for cue in ("plus ", "added")):
            op = "+"
        else:
            return None
        prod = int(a) * int(b)
        lhs2 = _mask_prev(f"{prod} {op} {c}", str(prod))
        return [f"{a} x {b} = <mask>", f"{lhs2} = <mask>"]
    # date d1/d2.
    match = re.fullmatch(
        r"What date is (\d+) days (after|before) (\d{4}-\d{2}-\d{2})\? "
        r"End with 'Answer: YYYY-MM-DD'\.", text)
    if match:
        count, direction, base = match.groups()
        op = "add" if direction == "after" else "subtract"
        return [f"Start {base}; {op} {count} days = <mask>"]
    # date d3/d4.
    match = re.fullmatch(
        r"(Add|Subtract) (\d+) weeks (to|from) (\d{4}-\d{2}-\d{2}); "
        r"end with 'Answer: YYYY-MM-DD'\.", text)
    if match:
        verb, count, _, base = match.groups()
        return [f"Start {base}; {verb.lower()} {count} weeks = <mask>"]
    return None


# --------------------------------------------------------------------------
# Dispatcher
# --------------------------------------------------------------------------

def deterministic_path(prompt: str) -> dict | None:
    """Existing deterministic tools, checked first and unchanged."""
    accepted = route_accepted_tool(prompt)
    if isinstance(accepted, dict) and accepted.get("handled"):
        final = str(accepted.get("final"))
        return {
            "handled": True,
            "source": "accepted_tool",
            "final": final,
            "answer": accepted.get("answer", f"Answer: {final}"),
            "skill": accepted.get("kind") or accepted.get("tool"),
            "tool": accepted.get("tool"),
        }
    exact = parse_exact_skill(prompt)
    if exact is not None:
        final = str(exact["final"])
        return {
            "handled": True,
            "source": "exact_skill",
            "final": final,
            "answer": exact.get("answer", f"Answer: {final}"),
            "skill": exact.get("skill"),
            "template": exact.get("template"),
            "tool": "parse_exact_skill",
        }
    return None


def dispatch_prompt(prompt: str, fallback_fn=None) -> dict:
    """Simulated product dispatch: deterministic -> router -> fallback."""
    deterministic = deterministic_path(prompt)
    if deterministic is not None:
        return {**deterministic, "fallback_invoked": False}
    route_name = route(prompt)
    if route_name not in ("arith", "date"):
        return {
            "handled": False,
            "source": "model_path",
            "reason": f"route_{route_name}",
            "route": route_name,
            "fallback_invoked": False,
        }
    if fallback_fn is None:
        return {
            "handled": False,
            "source": "model_path",
            "reason": "no_fallback",
            "route": route_name,
            "fallback_invoked": False,
        }
    try:
        raw = fallback_fn(prompt)
    except Exception as exc:  # noqa: BLE001
        return {
            "handled": False,
            "source": "model_path",
            "reason": f"fallback_exception:{type(exc).__name__}",
            "route": route_name,
            "fallback_invoked": True,
        }
    if raw is None:
        return {
            "handled": False,
            "source": "model_path",
            "reason": "fallback_none",
            "route": route_name,
            "fallback_invoked": True,
        }
    kind = "integer" if route_name == "arith" else "iso_date"
    final = validate_final_text(str(raw), kind)
    if final is None:
        return {
            "handled": False,
            "source": "model_path",
            "reason": "invalid_extraction",
            "route": route_name,
            "fallback_invoked": True,
            "raw_output": str(raw),
        }
    return {
        "handled": True,
        "source": "skill_latent",
        "final": final,
        "answer": f"Answer: {final}",
        "skill": route_name,
        "route": route_name,
        "fallback_invoked": True,
    }


# --------------------------------------------------------------------------
# Prompt-only model inference (no answer trace) + latency
# --------------------------------------------------------------------------

def build_prompt_example(prompt: str, tokenizer) -> dict | None:
    masked_steps = prompt_to_masked_steps(prompt)
    if masked_steps is None:
        return None
    prompt_ids = list(tokenizer.encode(prompt).ids)
    step_masked_ids = [list(tokenizer.encode(s).ids) for s in masked_steps]
    if (not prompt_ids or not step_masked_ids
            or len(prompt_ids) > r1.DEFAULT_MAX_SEQ
            or any(len(ids) > r1.DEFAULT_MAX_SEQ
                   for ids in step_masked_ids)
            or any(r1.MASK_ID not in ids for ids in step_masked_ids)):
        return None
    return {
        "prompt_ids": prompt_ids,
        "step_masked_ids": step_masked_ids,
        "masked_steps": masked_steps,
    }


def collate_prompt_examples(examples: list[dict], device):
    batch = len(examples)
    steps = max(len(ex["step_masked_ids"]) for ex in examples)
    prompt_len = max(len(ex["prompt_ids"]) for ex in examples)
    step_len = max(len(ids) for ex in examples
                   for ids in ex["step_masked_ids"])
    prompt_ids = torch.zeros(batch, prompt_len, dtype=torch.long)
    prompt_mask = torch.zeros(batch, prompt_len, dtype=torch.float32)
    step_ids = torch.zeros(batch, steps, step_len, dtype=torch.long)
    step_mask = torch.zeros(batch, steps, step_len, dtype=torch.float32)
    lengths = torch.zeros(batch, dtype=torch.long)
    for row, ex in enumerate(examples):
        p_ids = torch.tensor(ex["prompt_ids"], dtype=torch.long)
        prompt_ids[row, :p_ids.numel()] = p_ids
        prompt_mask[row, :p_ids.numel()] = 1.0
        n_steps = len(ex["step_masked_ids"])
        lengths[row] = n_steps
        for t, ids in enumerate(ex["step_masked_ids"]):
            t_ids = torch.tensor(ids, dtype=torch.long)
            step_ids[row, t, :t_ids.numel()] = t_ids
            step_mask[row, t, :t_ids.numel()] = 1.0
        if n_steps < steps:
            step_mask[row, n_steps:, 0] = 1.0
    return {
        "prompt_ids": prompt_ids.to(device),
        "prompt_mask": prompt_mask.to(device),
        "step_ids": step_ids.to(device),
        "step_mask": step_mask.to(device),
        "lengths": lengths.to(device),
    }


def generate_prompt_answers(model, prompts: list[str], tokenizer,
                            device, batch_size: int = 64,
                            max_new_tokens: int = r1.DEFAULT_MAX_ANSWER_TOKENS
                            ) -> list[str | None]:
    model.eval()
    examples = [build_prompt_example(prompt, tokenizer) for prompt in prompts]
    outputs: list[str | None] = [None] * len(prompts)
    for start in range(0, len(prompts), batch_size):
        chunk_examples = examples[start:start + batch_size]
        valid_positions = [start + index
                           for index, ex in enumerate(chunk_examples)
                           if ex is not None]
        valid_examples = [ex for ex in chunk_examples if ex is not None]
        if not valid_examples:
            continue
        batch = collate_prompt_examples(valid_examples, device)
        with torch.no_grad():
            h_seq = model.rollout(
                batch["prompt_ids"], batch["prompt_mask"],
                batch["step_ids"], batch["step_mask"])
            rows = torch.arange(len(valid_examples), device=device)
            h_final = h_seq[rows, batch["lengths"] - 1]
            ids = model.greedy_ids(h_final, max_new_tokens)
        for position, row_ids in zip(valid_positions, ids.tolist()):
            cut = []
            for token_id in row_ids:
                if token_id == r1.EOS_ID:
                    break
                cut.append(token_id)
            outputs[position] = tokenizer.decode(
                cut, skip_special_tokens=True)
    return outputs


def make_model_fallback(model, tokenizer, device):
    def fallback(prompt: str):
        outputs = generate_prompt_answers(
            model, [prompt], tokenizer, device, batch_size=1)
        return outputs[0]
    return fallback


def latency_stats(times_ms: list[float]) -> dict:
    if not times_ms:
        return {"n": 0, "median_ms": None, "p95_ms": None,
                "mean_ms": None, "min_ms": None, "max_ms": None}
    ordered = sorted(float(value) for value in times_ms)
    n = len(ordered)
    p95_index = min(n - 1, max(0, int(math.ceil(0.95 * n)) - 1))
    return {
        "n": n,
        "median_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[p95_index], 3),
        "mean_ms": round(statistics.mean(ordered), 3),
        "min_ms": round(ordered[0], 3),
        "max_ms": round(ordered[-1], 3),
    }


def _stat(values: list[float]) -> dict:
    rounded = [round(float(value), 4) for value in values]
    return {
        "mean": round(statistics.mean(rounded), 4),
        "seeds": rounded,
        "min": min(rounded),
        "max": max(rounded),
    }


def _checkpoint_path(pattern: str, artifacts: str, model: str,
                     seed: int) -> Path:
    if pattern:
        return Path(pattern.format(model=model, seed=seed,
                                   artifacts=artifacts))
    return Path(artifacts) / f"model_{model}_s{seed}.pt"


def load_or_seed_model(model_name: str, seed: int, artifacts: str,
                       checkpoint_pattern: str, device: torch.device
                       ) -> tuple[object, bool, list[str]]:
    path = _checkpoint_path(checkpoint_pattern, artifacts, model_name, seed)
    notes = []
    if path.exists():
        model, data = r1.load_model_checkpoint(path, device)
        if data.get("model") != model_name or int(data.get("seed", -1)) != int(seed):
            notes.append(
                f"checkpoint metadata mismatch in {path}: "
                f"{data.get('model')}/{data.get('seed')}")
        for key, want in agg.EXPECTED_CONFIG.items():
            if key in data.get("config", {}) and data["config"][key] != want:
                notes.append(
                    f"checkpoint config {key}={data['config'][key]} != "
                    f"{want} in {path}")
        return model, True, notes
    torch.manual_seed(int(seed))
    config = dict(agg.EXPECTED_CONFIG)
    model = r1.build_model(model_name, config).to(device)
    model.eval()
    return model, False, [f"checkpoint missing {path}; used seeded init "
                          f"for latency only"]


# --------------------------------------------------------------------------
# Non-interference checks
# --------------------------------------------------------------------------

def check_noninterference() -> tuple[dict, list[str]]:
    problems = []
    report = {}
    matrix = matrix_report()
    report["router_matrix"] = {
        "passed": matrix["passed"],
        "total": matrix["total"],
        "precision": matrix["precision"],
        "ok": matrix["passed"] == matrix["total"],
    }
    if matrix["passed"] != matrix["total"]:
        problems.append(
            f"router matrix {matrix['passed']}/{matrix['total']}")

    # Deterministic probes: fallback must never be invoked and answers must
    # equal the baseline deterministic path.
    deterministic_probes = []
    for probe in DETERMINISTIC_PROBES:
        baseline = deterministic_path(probe["prompt"])
        calls = {"n": 0}

        def _forbidden(_prompt):
            calls["n"] += 1
            raise AssertionError("fallback invoked on deterministic prompt")

        result = dispatch_prompt(probe["prompt"], fallback_fn=_forbidden)
        baseline_answer = baseline.get("answer") if baseline else None
        ok = bool(
            baseline is not None
            and result.get("handled") is True
            and result.get("fallback_invoked") is False
            and calls["n"] == 0
            and result.get("answer") == baseline_answer
            and result.get("source") == baseline.get("source"))
        if not ok:
            problems.append(
                f"deterministic probe failed: {probe['name']} "
                f"result={result} baseline={baseline} calls={calls['n']}")
        deterministic_probes.append({
            "name": probe["name"],
            "expected_source": baseline.get("source") if baseline else None,
            "baseline_answer": baseline_answer,
            "result": result,
            "fallback_calls": calls["n"],
            "ok": ok,
        })
    report["deterministic_probes"] = deterministic_probes

    # Base/safety/format probes from the router matrix: fallback calls must be
    # exactly zero.
    base_rows = [row for row in matrix["rows"] if row["expected"] == "base"]
    base_calls = 0
    base_results = []
    for row in base_rows:
        calls = {"n": 0}

        def _forbidden(_prompt):
            calls["n"] += 1
            raise AssertionError("fallback invoked on base/safety/format")

        result = dispatch_prompt(row["prompt"], fallback_fn=_forbidden)
        base_calls += calls["n"]
        base_results.append({
            "prompt": row["prompt"],
            "expected_route": row["expected"],
            "actual_route": row.get("actual"),
            "route": result.get("route"),
            "handled": result.get("handled"),
            "fallback_invoked": result.get("fallback_invoked"),
            "fallback_calls": calls["n"],
        })
    base_ok = bool(
        base_rows
        and base_calls == 0
        and all(item["handled"] is False
                and item["fallback_invoked"] is False
                for item in base_results))
    if not base_ok:
        problems.append(
            f"base/safety/format fallback invocations: {base_calls}")
    report["base_safety_format_probes"] = {
        "total": len(base_rows),
        "fallback_invocations": base_calls,
        "ok": base_ok,
        "rows": base_results,
    }
    report["ok"] = bool(
        report["router_matrix"]["ok"]
        and all(item["ok"] for item in deterministic_probes)
        and base_ok)
    return report, problems


def check_eval_rows_noninterference(eval_examples_by_family,
                                    tokenizer) -> tuple[dict, list[str]]:
    problems = []
    total = 0
    deterministic_handled = 0
    route_mismatches = []
    step_mismatches = []
    for family in FAMILIES:
        for example in eval_examples_by_family[family]:
            total += 1
            prompt = example["prompt"]
            if deterministic_path(prompt) is not None:
                deterministic_handled += 1
            if route(prompt) != family:
                route_mismatches.append({
                    "id": example["id"],
                    "family": family,
                    "route": route(prompt),
                })
            inferred = build_prompt_example(prompt, tokenizer)
            if inferred is None or (
                    inferred["masked_steps"] != example["masked_steps"]):
                step_mismatches.append({
                    "id": example["id"],
                    "inferred": inferred["masked_steps"] if inferred else None,
                    "expected": example["masked_steps"],
                })
    if deterministic_handled:
        problems.append(
            f"eval rows handled by deterministic tools: "
            f"{deterministic_handled}/{total}")
    if route_mismatches:
        problems.append(
            f"eval rows route mismatches: {len(route_mismatches)}")
    if step_mismatches:
        problems.append(
            f"prompt-only masked steps mismatches: {len(step_mismatches)}")
    report = {
        "total": total,
        "deterministic_handled": deterministic_handled,
        "route_mismatches": len(route_mismatches),
        "route_mismatch_examples": route_mismatches[:5],
        "prompt_only_masked_steps_mismatches": len(step_mismatches),
        "step_mismatch_examples": step_mismatches[:3],
        "ok": bool(total == 720 and deterministic_handled == 0
                   and not route_mismatches and not step_mismatches),
    }
    return report, problems


# --------------------------------------------------------------------------
# Product metrics from frozen run rows through the dispatcher
# --------------------------------------------------------------------------

def compute_product_metrics(runs, eval_examples_by_family) -> tuple[dict, list[str]]:
    problems = []
    examples = []
    for family in FAMILIES:
        for example in eval_examples_by_family[family]:
            examples.append({
                "id": example["id"],
                "family": family,
                "prompt": example["prompt"],
                "expected": example["final"],
                "check": example["check"],
            })
    prompts = [ex["prompt"] for ex in examples]
    if len(set(prompts)) != len(prompts):
        problems.append("duplicate eval prompts in product metrics")
    models_out = {}
    for model in PRIMARY_MODELS:
        families = {}
        for family in FAMILIES:
            per_seed = {}
            seed_exact, seed_extract, seed_fallback = [], [], []
            for seed in SEEDS:
                run = runs[model][seed]
                rows = run["families"][family]["rows"]
                by_prompt = {row["prompt"]: row for row in rows}
                total = 0
                exact = 0
                answered = 0
                fallback_n = 0
                run_row_mismatches = 0
                for example in examples:
                    if example["family"] != family:
                        continue
                    total += 1
                    row = by_prompt.get(example["prompt"])
                    if row is None:
                        problems.append(
                            f"missing run row for {model} s{seed} "
                            f"{example['id']}")
                        continue
                    output = row.get("output")

                    def _fallback(_prompt, _output=output):
                        return _output

                    result = dispatch_prompt(example["prompt"],
                                             fallback_fn=_fallback)
                    is_answered = bool(
                        result.get("handled")
                        and result.get("source") == "skill_latent")
                    is_exact = bool(
                        is_answered
                        and strict_match(result.get("final"),
                                         example["check"]))
                    answered += int(is_answered)
                    exact += int(is_exact)
                    fallback_n += int(not is_answered)
                    if (is_answered != bool(row.get("extracted"))
                            or is_exact != bool(row.get("passed"))):
                        run_row_mismatches += 1
                if total != agg.EVAL_TOTAL:
                    problems.append(
                        f"{model} s{seed} {family} total {total} != "
                        f"{agg.EVAL_TOTAL}")
                exact_rate = round(exact / total, 4) if total else 0.0
                extract_rate = round(answered / total, 4) if total else 0.0
                fallback_rate = round(fallback_n / total, 4) if total else 0.0
                per_seed[str(seed)] = {
                    "total": total,
                    "fallback_exact": exact,
                    "fallback_exact_rate": exact_rate,
                    "verifier_pass": answered,
                    "verifier_pass_rate": extract_rate,
                    "extraction_rate": extract_rate,
                    "fallback_count": fallback_n,
                    "fallback_rate": fallback_rate,
                    "run_row_mismatches": run_row_mismatches,
                }
                seed_exact.append(exact_rate)
                seed_extract.append(extract_rate)
                seed_fallback.append(fallback_rate)
            families[family] = {
                "per_seed": per_seed,
                "fallback_exact": _stat(seed_exact),
                "verifier_pass_rate": _stat(seed_extract),
                "extraction_rate": _stat(seed_extract),
                "fallback_rate": _stat(seed_fallback),
            }
        combined_exact = [
            statistics.mean(
                families[family]["per_seed"][str(seed)][
                    "fallback_exact_rate"]
                for family in FAMILIES)
            for seed in SEEDS]
        combined_extract = [
            statistics.mean(
                families[family]["per_seed"][str(seed)]["extraction_rate"]
                for family in FAMILIES)
            for seed in SEEDS]
        combined_fallback = [
            statistics.mean(
                families[family]["per_seed"][str(seed)]["fallback_rate"]
                for family in FAMILIES)
            for seed in SEEDS]
        models_out[model] = {
            "families": families,
            "combined": {
                "fallback_exact": _stat(combined_exact),
                "verifier_pass_rate": _stat(combined_extract),
                "extraction_rate": _stat(combined_extract),
                "fallback_rate": _stat(combined_fallback),
            },
        }
    gaps = {}
    for family in FAMILIES:
        gaps[family] = round(
            models_out["rolejepa_final"]["families"][family][
                "fallback_exact"]["mean"]
            - models_out["rolece_final"]["families"][family][
                "fallback_exact"]["mean"], 4)
    gaps["combined"] = round(
        models_out["rolejepa_final"]["combined"]["fallback_exact"]["mean"]
        - models_out["rolece_final"]["combined"]["fallback_exact"]["mean"],
        4)
    return {
        "models": models_out,
        "rolejepa_minus_rolece_final_fallback_exact": gaps,
        "deterministic_unhandled_rows": len(examples),
        "note": (
            "product metrics run frozen run-JSON outputs through the "
            "simulated dispatcher; deterministic tools handle 0/720 rows, so "
            "fallback_exact equals strict final-answer exact match."),
    }, problems


# --------------------------------------------------------------------------
# Latency protocol
# --------------------------------------------------------------------------

def measure_latency(artifacts: str, eval_prompts: list[str],
                    tokenizer, device, checkpoint_pattern: str,
                    latency_seeds: tuple[int, ...],
                    warmup: int = 20,
                    max_prompts: int = 0) -> tuple[dict, list[str]]:
    problems = []
    prompts = list(eval_prompts[:max_prompts]) if max_prompts > 0 \
        else list(eval_prompts)
    warmup_prompts = prompts[:min(int(warmup), len(prompts))]
    det_times = []
    for prompt in warmup_prompts:
        deterministic_path(prompt)
    for prompt in prompts:
        started = time.perf_counter()
        deterministic_path(prompt)
        det_times.append((time.perf_counter() - started) * 1000.0)
    report = {
        "device": str(device),
        "warmup": int(warmup),
        "n_prompts": len(prompts),
        "protocol": (
            "per-prompt wall time; warmup 20 then eval prompts; "
            "deterministic path = route_accepted_tool + parse_exact_skill; "
            "learned fallback = full dispatcher with prompt-only inference"),
        "deterministic_tool_path_ms": latency_stats(det_times),
        "models": {},
    }
    for model_name in MODELS:
        seeds_out = {}
        all_median, all_p95 = [], []
        loaded_flags = []
        for seed in latency_seeds:
            model, loaded, notes = load_or_seed_model(
                model_name, seed, artifacts, checkpoint_pattern, device)
            if notes:
                report.setdefault("notes", []).extend(notes)
            loaded_flags.append(loaded)
            fallback_fn = make_model_fallback(model, tokenizer, device)
            for prompt in warmup_prompts:
                dispatch_prompt(prompt, fallback_fn=fallback_fn)
            times = []
            for prompt in prompts:
                started = time.perf_counter()
                dispatch_prompt(prompt, fallback_fn=fallback_fn)
                times.append((time.perf_counter() - started) * 1000.0)
            stats = latency_stats(times)
            stats["checkpoint_loaded"] = loaded
            seeds_out[str(seed)] = stats
            all_median.append(stats["median_ms"])
            all_p95.append(stats["p95_ms"])
        report["models"][model_name] = {
            "seeds": seeds_out,
            "checkpoint_loaded": loaded_flags,
            "mean_median_ms": round(statistics.mean(all_median), 3)
            if all_median else None,
            "mean_p95_ms": round(statistics.mean(all_p95), 3)
            if all_p95 else None,
        }
    ce = report["models"]["rolece_final"]
    jepa = report["models"]["rolejepa_final"]
    median_ok = bool(
        ce["mean_median_ms"] is not None
        and jepa["mean_median_ms"] is not None
        and ce["mean_median_ms"] <= LATENCY_MEDIAN_BUDGET_MS
        and jepa["mean_median_ms"] <= LATENCY_MEDIAN_BUDGET_MS)
    p95_ok = bool(
        ce["mean_p95_ms"] is not None
        and jepa["mean_p95_ms"] is not None
        and ce["mean_p95_ms"] <= LATENCY_P95_BUDGET_MS
        and jepa["mean_p95_ms"] <= LATENCY_P95_BUDGET_MS)
    delta_checks = {}
    delta_ok = True
    for seed in latency_seeds:
        ce_seed = ce["seeds"][str(seed)]
        jepa_seed = jepa["seeds"][str(seed)]
        med_delta = (jepa_seed["median_ms"] - ce_seed["median_ms"]) / \
            ce_seed["median_ms"] * 100.0 if ce_seed["median_ms"] else None
        p95_delta = (jepa_seed["p95_ms"] - ce_seed["p95_ms"]) / \
            ce_seed["p95_ms"] * 100.0 if ce_seed["p95_ms"] else None
        ok = bool(
            med_delta is not None and p95_delta is not None
            and med_delta <= LATENCY_DELTA_PCT
            and p95_delta <= LATENCY_DELTA_PCT)
        delta_checks[str(seed)] = {
            "median_delta_pct": round(med_delta, 3)
            if med_delta is not None else None,
            "p95_delta_pct": round(p95_delta, 3)
            if p95_delta is not None else None,
            "ok": ok,
        }
        delta_ok = delta_ok and ok
    budget = {
        "median_ms_max": LATENCY_MEDIAN_BUDGET_MS,
        "p95_ms_max": LATENCY_P95_BUDGET_MS,
        "delta_pct_max": LATENCY_DELTA_PCT,
        "median_ok": median_ok,
        "p95_ok": p95_ok,
        "delta_ok": delta_ok,
        "delta_checks": delta_checks,
        "ok": bool(median_ok and p95_ok and delta_ok),
    }
    report["budget"] = budget
    report["ok"] = bool(budget["ok"])
    if not budget["ok"]:
        problems.append(f"latency budget failed: {budget}")
    return report, problems


# --------------------------------------------------------------------------
# Optional secondary holdout50 hook (disabled by default, non-gating)
# --------------------------------------------------------------------------

def secondary_holdout50_report(data_dir: Path, artifacts: str,
                               tokenizer, device,
                               checkpoint_pattern: str = "") -> dict:
    """Non-gating transfer report; only called after primary gate PASS.

    This hook is the only code path that may open arith_holdout/date_holdout.
    It is disabled by default and never used for the primary gate.
    """
    data_dir = Path(data_dir)
    manifest, manifest_sha = r1.read_skills_manifest(data_dir)
    report = {
        "enabled": True,
        "non_gating": True,
        "manifest_sha256": manifest_sha,
        "families": {},
    }
    for family in FAMILIES:
        key = f"{family}_holdout"
        if key not in manifest:
            report["families"][family] = {"error": "missing manifest entry"}
            continue
        entry = manifest[key]
        expected_sha = entry.get("sha256")
        path = data_dir / r1.SKILLS_REL / f"{key}.jsonl"
        try:
            raw = r1.verify_file_sha(path, expected_sha)
            rows = [json.loads(line) for line in
                    raw.decode("utf-8").splitlines() if line.strip()]
        except Exception as exc:  # noqa: BLE001
            report["families"][family] = {
                "error": f"{type(exc).__name__}: {exc}",
                "sha256": expected_sha,
            }
            continue
        deterministic = sum(
            1 for row in rows
            if deterministic_path(row["prompt"]) is not None)
        bucket = {
            "rows": len(rows),
            "sha256": expected_sha,
            "deterministic_handled": deterministic,
            "models": {},
        }
        for model_name in PRIMARY_MODELS:
            model, loaded, _ = load_or_seed_model(
                model_name, 0, artifacts, checkpoint_pattern, device)
            if not loaded:
                bucket["models"][model_name] = {
                    "checkpoint_loaded": False,
                    "note": "no checkpoint; skipped",
                }
                continue
            try:
                examples = r1.prepare_rows(rows, tokenizer)
                outputs = []
                for start in range(0, len(examples), 64):
                    chunk = examples[start:start + 64]
                    batch = r1.collate_executor(chunk, device=device)
                    texts, _ = r1.generate_executor_answers(
                        model, batch, tokenizer, device,
                        r1.DEFAULT_MAX_ANSWER_TOKENS)
                    outputs.extend(texts)
                exact = 0
                extracted = 0
                for example, output in zip(examples, outputs):
                    scoring = {"check": example["check"],
                               "final": example["final"]}
                    from eval_skill_trace import extract_ok, score
                    exact += int(bool(score(scoring, output)))
                    extracted += int(bool(extract_ok(scoring, output)))
                bucket["models"][model_name] = {
                    "checkpoint_loaded": True,
                    "exact": exact,
                    "total": len(examples),
                    "exact_rate": round(exact / len(examples), 4)
                    if examples else 0.0,
                    "extraction_rate": round(extracted / len(examples), 4)
                    if examples else 0.0,
                }
            except Exception as exc:  # noqa: BLE001
                bucket["models"][model_name] = {
                    "checkpoint_loaded": True,
                    "error": f"{type(exc).__name__}: {exc}",
                }
        report["families"][family] = bucket
    return report


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def run_product_eval(artifacts: str, data_dir: Path, manifest_path: Path,
                     device: torch.device, checkpoint_pattern: str = "",
                     latency_seeds: tuple[int, ...] = SEEDS,
                     skip_latency: bool = False, warmup: int = 20,
                     max_latency_prompts: int = 0,
                     secondary_holdout50: bool = False) -> dict:
    problems = []
    manifest, manifest_problems = agg.verify_manifest(manifest_path)
    problems.extend(manifest_problems)
    runs, run_problems = agg.load_runs(artifacts)
    problems.extend(run_problems)
    eval_by_family = None
    if not problems:
        try:
            _, _, eval_by_family = r1.verify_manifest_against_data(
                manifest, data_dir)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"frozen eval verification failed: {exc}")
    tokenizer = r1.load_tokenizer(data_dir)
    noninterference, ni_problems = check_noninterference()
    problems.extend(ni_problems)
    eval_ni, eval_ni_problems = ({"ok": False}, [])
    product_metrics = {}
    latency = {"skipped": True, "ok": None}
    if eval_by_family is not None:
        eval_ni, eval_ni_problems = check_eval_rows_noninterference(
            eval_by_family, tokenizer)
        problems.extend(eval_ni_problems)
        product_metrics, metric_problems = compute_product_metrics(
            runs, eval_by_family)
        problems.extend(metric_problems)
        if not skip_latency:
            eval_prompts = [
                example["prompt"]
                for family in FAMILIES
                for example in eval_by_family[family]
            ]
            latency, latency_problems = measure_latency(
                artifacts, eval_prompts, tokenizer, device,
                checkpoint_pattern, latency_seeds, warmup=warmup,
                max_prompts=max_latency_prompts)
            problems.extend(latency_problems)
        else:
            latency = {"skipped": True, "ok": None,
                       "reason": "skip_latency requested"}
    product_safety_ok = bool(noninterference.get("ok")
                             and eval_ni.get("ok"))
    latency_ok = latency.get("ok") if not skip_latency else None
    all_ok = bool(
        not problems and product_safety_ok
        and (latency_ok is True if not skip_latency else False))
    report = {
        "prereg": "docs/JEPA_APPLIED_ROUND1_PREREG.md",
        "eval_sha256": agg.EXPECTED_EVAL_SHA,
        "manifest": agg.EXPECTED_MANIFEST_REL,
        "manifest_sha256": agg.EXPECTED_MANIFEST_SHA,
        "problems": problems,
        "integrity_ok": not problems,
        "deterministic_tool_noninterference": {
            **noninterference,
            "eval_rows": eval_ni,
            "ok": product_safety_ok,
        },
        "product_metrics": product_metrics,
        "latency": latency,
        "product_checks": {
            "noninterference_ok": product_safety_ok,
            "latency_ok": latency_ok,
            "all_ok": all_ok,
            "latency_skipped": bool(skip_latency),
        },
        "secondary_holdout50": {
            "enabled": bool(secondary_holdout50),
            "run": False,
            "note": (
                "disabled for primary gate; secondary non-gating transfer "
                "report only after primary PASS"),
        },
    }
    if secondary_holdout50 and all_ok:
        report["secondary_holdout50"] = {
            "enabled": True,
            "run": True,
            **secondary_holdout50_report(
                data_dir, artifacts, tokenizer, device,
                checkpoint_pattern),
        }
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--manifest", default=str(r1.EVAL_MANIFEST_PATH))
    parser.add_argument("--data-dir", default=str(r1.DATA_DIR))
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"),
                        default="cpu")
    parser.add_argument("--checkpoint-pattern", default="")
    parser.add_argument("--latency-seeds", default="0,1,2")
    parser.add_argument("--skip-latency", action="store_true")
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--max-latency-prompts", type=int, default=0)
    parser.add_argument("--secondary-holdout50", action="store_true")
    args = parser.parse_args(argv)
    device = r1.resolve_device(args.device)
    latency_seeds = tuple(
        int(part.strip()) for part in args.latency_seeds.split(",")
        if part.strip())
    report = run_product_eval(
        args.artifacts, Path(args.data_dir), Path(args.manifest), device,
        checkpoint_pattern=args.checkpoint_pattern,
        latency_seeds=latency_seeds, skip_latency=args.skip_latency,
        warmup=int(args.warmup),
        max_latency_prompts=int(args.max_latency_prompts),
        secondary_holdout50=bool(args.secondary_holdout50))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(
        (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"))
    print(json.dumps({
        "integrity_ok": report["integrity_ok"],
        "product_checks": report["product_checks"],
        "problems": report["problems"],
        "gaps": report.get("product_metrics", {}).get(
            "rolejepa_minus_rolece_final_fallback_exact"),
    }, indent=2, ensure_ascii=False))
    return 0 if report["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
