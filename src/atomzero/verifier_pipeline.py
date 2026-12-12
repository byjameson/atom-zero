"""Verifier-guided best-of-three chat/instruction pipeline.

The pipeline applies three LoRA adapters to the same base model, generates one
answer per adapter, parses the requested exact-format rule from the prompt and
keeps the first answer that passes the deterministic checker. Chat, safety and
unknown prompts without a parsed rule fall back to the 4.8.0 base adapter.

This is a local inference pipeline, not a hosted service. The raw adapters are
not declared safe without the safety layer.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from atomzero.instruction_verifier import parse_check, select_answer

__all__ = ["choose_answer", "generate_answers", "main"]


def choose_answer(prompt: str, answers: dict[str, str],
                  unknown_patterns=None) -> tuple[str, str, dict | None, int | None]:
    """Return (source, answer, parsed, chosen_index) for one prompt.

    ``answers`` maps adapter names to candidates. If no rule is parsed or no
    candidate passes, the base answer is returned.
    """
    base = answers.get("base", "")
    parsed = parse_check(prompt, unknown_patterns=unknown_patterns)
    if parsed is None:
        return "base", base, None, None
    names = list(answers)
    candidates = [answers[name] for name in names]
    index, kind, check, passed = select_answer(
        prompt, candidates, unknown_patterns=unknown_patterns)
    if index is None:
        return "base", base, parsed, None
    return names[index], candidates[index], parsed, index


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
              max_new: int) -> str:
    import torch

    model.set_adapter(adapter)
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


def generate_answers(model, tokenizer, prompt: str, *,
                     adapters=("base", "format", "hard"),
                     max_new: int = 128) -> dict[str, str]:
    return {name: _generate(model, tokenizer, name, prompt, max_new)
            for name in adapters}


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
    parser.add_argument("--load-4bit", action="store_true")
    args = parser.parse_args(argv)

    model, tokenizer = _load(
        args.base,
        {"base": args.base_adapter, "format": args.format_adapter,
         "hard": args.hard_adapter},
        args.device, args.load_4bit)

    def respond(text: str) -> None:
        answers = generate_answers(
            model, tokenizer, text, max_new=args.max_new)
        source, answer, parsed, _index = choose_answer(text, answers)
        label = parsed[0] if parsed else "other"
        print(f"[{source}:{label}] {answer}")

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
