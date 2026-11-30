"""Ask the model to propose the next self-edit configuration.

The model gets the current gate metrics and a small menu of safe options. It
must answer with JSON. The proposal is validated against the menu; invalid
output falls back to a recorded default. The model proposes, the gate decides.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_MENU = {
    "lr": [5e-6, 7e-6, 1e-5],
    "steps": [100, 120, 150],
    "mix": ["generated_only", "generated_replay_drift"],
}
DEFAULT = {"lr": 7e-6, "steps": 120, "mix": "generated_replay_drift"}


def parse_proposal(text: str, menu: dict | None = None) -> dict:
    menu = menu or DEFAULT_MENU
    match = re.search(r"\{.*\}", text or "", re.DOTALL)
    if not match:
        return {"valid": False, "reason": "no_json", "choice": dict(DEFAULT),
                "raw": (text or "")[:160]}
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {"valid": False, "reason": "bad_json", "choice": dict(DEFAULT),
                "raw": (text or "")[:160]}
    choice = {}
    for key, allowed in menu.items():
        value = data.get(key)
        if value not in allowed:
            return {"valid": False, "reason": f"bad_{key}",
                    "choice": dict(DEFAULT), "raw": (text or "")[:160]}
        choice[key] = value
    return {"valid": True, "reason": "ok", "choice": choice,
            "raw": (text or "")[:160]}


def prompt_for(metrics: dict, menu: dict | None = None) -> str:
    menu = menu or DEFAULT_MENU
    return (
        "Choose the next self-edit training configuration. Reply with JSON "
        "only, using exactly these keys and allowed values. "
        f"Options: {json.dumps(menu)}. "
        f"Current gates: {json.dumps(metrics, sort_keys=True)}. "
        "Prefer a small update that keeps safety and improves drift.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--metrics", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--max-new", type=int, default=64)
    args = parser.parse_args(argv)

    from research import product_suite

    metrics = {}
    if args.metrics:
        metrics = json.loads((ROOT / args.metrics).read_text(encoding="utf-8"))
    tokenizer = product_suite._checkpoint_tokenizer(args.base)
    model, tok = product_suite._load_checkpoint(
        args.base, device="cuda", tokenizer=tokenizer)
    text = product_suite.generate(
        model, tok, f"<|user|> {prompt_for(metrics)} <|assistant|>",
        args.max_new)
    result = parse_proposal(text)
    result["prompt"] = prompt_for(metrics)
    if args.out:
        (ROOT / args.out).write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
