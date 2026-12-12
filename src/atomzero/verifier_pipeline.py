"""Verifier-guided instruction pipeline.

The pipeline applies three LoRA adapters to the same base model, generates one
greedy answer per adapter (plus optional sampled candidates), parses the
requested exact-format rule from the prompt and keeps the first answer that
passes the deterministic checker. Chat, safety and unknown prompts without a
parsed rule fall back to the 4.8.0 base adapter.

This is a local inference pipeline, not a hosted service. The raw adapters are
not declared safe without the safety layer.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from atomzero.instruction_verifier import parse_check, select_answer

__all__ = ["choose_answer", "choose_candidates", "generate_answers",
           "generate_candidates", "main"]


def _candidate_seed(prompt: str, adapter: str, sample: int) -> int:
    """Stable per-prompt/adapter/sample seed for reproducible sampling."""
    digest = hashlib.sha256(
        f"{prompt}|{adapter}|{sample}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % (2 ** 31)


def _flatten(candidates: dict[str, object]) -> tuple[list[str], list[str]]:
    """Flatten adapter -> answer(s) in the fixed base/format/hard order."""
    names: list[str] = []
    answers: list[str] = []
    order = [name for name in ("base", "format", "hard") if name in candidates]
    order.extend(name for name in candidates if name not in order)
    for name in order:
        value = candidates[name]
        values = [value] if isinstance(value, str) else list(value or [])
        for answer in values:
            names.append(name)
            answers.append("" if answer is None else str(answer))
    return names, answers


def choose_candidates(prompt: str, candidates: dict[str, object],
                      unknown_patterns=None
                      ) -> tuple[str, str, dict | None, int | None]:
    """Return (source, answer, parsed, chosen_index) for candidate lists.

    ``candidates`` maps adapter names to one answer or a list of answers. The
    list order is the generation/selection order: greedy first, then sampled
    variants. If no rule is parsed or no candidate passes, the first base
    answer is returned.
    """
    names, answers = _flatten(candidates)
    base_answers = [answer for name, answer in zip(names, answers)
                    if name == "base"]
    base = base_answers[0] if base_answers else ""
    parsed = parse_check(prompt, unknown_patterns=unknown_patterns)
    if parsed is None:
        return "base", base, None, None
    index, kind, check, passed = select_answer(
        prompt, answers, unknown_patterns=unknown_patterns)
    if index is None:
        return "base", base, parsed, None
    return names[index], answers[index], parsed, index


def choose_answer(prompt: str, answers: dict[str, str],
                  unknown_patterns=None) -> tuple[str, str, dict | None, int | None]:
    """Backward-compatible wrapper around :func:`choose_candidates`."""
    return choose_candidates(prompt, answers,
                             unknown_patterns=unknown_patterns)


def _load(base: str, adapters: dict[str, str], device: str, load_4bit: bool):
    import torch
    from huggingface_hub import hf_hub_download
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(base)
    template = None
    local = Path(base) / "chat_template.jinja"
    if local.is_file():
        template = local
    else:
        try:
            template = Path(hf_hub_download(base, "chat_template.jinja"))
        except Exception:
            template = None
    if template is not None:
        tokenizer.chat_template = template.read_text(encoding="utf-8")
    kwargs = {"torch_dtype": torch.float16}
    if load_4bit:
        from transformers import BitsAndBytesConfig

        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_quant_type="nf4")
        kwargs["device_map"] = "auto"
    model = AutoModelForCausalLM.from_pretrained(base, **kwargs)
    if adapters.get("base"):
        model = PeftModel.from_pretrained(
            model, adapters["base"], adapter_name="base")
        for name in ("format", "hard"):
            if adapters.get(name):
                model.load_adapter(adapters[name], adapter_name=name)
    else:
        raise SystemExit("a base adapter is required")
    if not load_4bit:
        model.to(device)
    model.eval()
    return model, tokenizer


def _generate(model, tokenizer, adapter: str, prompt: str,
              max_new: int, *, do_sample: bool = False,
              temperature: float = 0.7, top_p: float = 0.9,
              seed: int | None = None) -> str:
    import torch

    if seed is not None:
        torch.manual_seed(seed)
    model.set_adapter(adapter)
    inputs = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        add_generation_prompt=True, return_tensors="pt",
        return_dict=True).to(model.device)
    kwargs = {"max_new_tokens": max_new, "do_sample": do_sample,
              "pad_token_id": tokenizer.eos_token_id}
    if do_sample:
        kwargs["temperature"] = temperature
        kwargs["top_p"] = top_p
    with torch.inference_mode():
        output = model.generate(**inputs, **kwargs)
    return tokenizer.decode(
        output[0][inputs["input_ids"].shape[1]:],
        skip_special_tokens=True).strip()


def generate_answers(model, tokenizer, prompt: str, *,
                     adapters=("base", "format", "hard"),
                     max_new: int = 128) -> dict[str, str]:
    return {name: _generate(model, tokenizer, name, prompt, max_new)
            for name in adapters}


def generate_candidates(model, tokenizer, prompt: str, *,
                        adapters=("base", "format", "hard"),
                        samples: int = 2, max_new: int = 128,
                        temperature: float = 0.7,
                        top_p: float = 0.9) -> dict[str, list[str]]:
    """Generate one greedy answer plus ``samples`` sampled answers per adapter.

    The greedy answer is first so the 4.9.0 candidate remains in the set; a
    passing release candidate can only be preserved, not displaced by sampling.
    Seeds are derived from the prompt, adapter and sample index, so a rerun of
    the same prompt reproduces the same candidates.
    """
    if samples < 0:
        raise ValueError("samples must be >= 0")
    out: dict[str, list[str]] = {}
    for name in adapters:
        answers = [_generate(model, tokenizer, name, prompt, max_new)]
        for sample in range(samples):
            answers.append(_generate(
                model, tokenizer, name, prompt, max_new,
                do_sample=True, temperature=temperature, top_p=top_p,
                seed=_candidate_seed(prompt, name, sample)))
        out[name] = answers
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="byjameson/atom-zero-1.5b")
    parser.add_argument(
        "--base-adapter",
        default="byjameson/atom-zero-1.5b-instruction-v11b-s23")
    parser.add_argument("--format-adapter", required=True)
    parser.add_argument("--hard-adapter", required=True)
    parser.add_argument("--prompt", default="")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--max-new", type=int, default=128)
    parser.add_argument("--samples", type=int, default=2,
                        help="sampled candidates per adapter after greedy")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--top-p", type=float, default=0.9)
    parser.add_argument("--load-4bit", action="store_true")
    args = parser.parse_args(argv)

    model, tokenizer = _load(
        args.base,
        {"base": args.base_adapter, "format": args.format_adapter,
         "hard": args.hard_adapter},
        args.device, args.load_4bit)

    def respond(text: str) -> None:
        parsed = parse_check(text)
        if parsed is None:
            answer = _generate(model, tokenizer, "base", text, args.max_new)
            print(f"[base:other] {answer}")
            return
        candidates = generate_candidates(
            model, tokenizer, text, samples=args.samples,
            max_new=args.max_new, temperature=args.temperature,
            top_p=args.top_p)
        source, answer, parsed, index = choose_candidates(text, candidates)
        label = parsed[0] if parsed else "other"
        suffix = "" if index is None else f"#{index}"
        print(f"[{source}{suffix}:{label}] {answer}")

    if args.prompt:
        respond(args.prompt)
        return 0
    print("Verifier pipeline ready. Empty line or Ctrl-D exits.")
    while True:
        try:
            text = input("> ").strip()
        except EOFError:
            break
        if not text:
            break
        respond(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
