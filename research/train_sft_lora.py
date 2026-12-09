"""QLoRA SFT trainer for the Atom Zero 1.5B bridge tier.

Trains a rank-16 adapter on chat rows with prompt masking. Supports a 4-bit
base checkpoint (bitsandbytes NF4) or a plain fp16 base. Saves a PEFT adapter
and, optionally, a merged fp16 checkpoint.

Usage:
  python research/train_sft_lora.py \
    --base <q15v5s-nf4> --data data/qwen_instruction_repair_v1/train.jsonl \
    --out checkpoints/q15-instruction-lora --steps 400 --seq 512
"""
from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]


def read_rows(path: Path) -> list[dict]:
    rows = []
    for line in path.open(encoding="utf-8"):
        if not line.strip():
            continue
        row = json.loads(line)
        if "messages" in row:
            messages = row["messages"]
        elif "user" in row and "assistant" in row:
            messages = [{"role": "user", "content": row["user"]},
                        {"role": "assistant", "content": row["assistant"]}]
        elif "instruction" in row and "response" in row:
            messages = [{"role": "user", "content": row["instruction"]},
                        {"role": "assistant", "content": row["response"]}]
        else:
            continue
        if messages[-1].get("role") != "assistant":
            continue
        rows.append(messages)
    return rows


def encode(tokenizer, messages: list[dict], seq: int) -> tuple[list[int], list[int]]:
    prompt = tokenizer.apply_chat_template(
        messages[:-1], tokenize=False, add_generation_prompt=True)
    answer = messages[-1]["content"]
    if tokenizer.eos_token:
        answer = answer + tokenizer.eos_token
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    answer_ids = tokenizer(answer, add_special_tokens=False)["input_ids"]
    ids = (prompt_ids + answer_ids)[:seq]
    labels = ([-100] * len(prompt_ids) + answer_ids)[:seq]
    if not any(label != -100 for label in labels):
        return [], []
    return ids, labels


def batch(rows: list[tuple[list[int], list[int]]], pad_id: int):
    width = max(len(ids) for ids, _ in rows)
    input_ids, labels, masks = [], [], []
    for ids, lab in rows:
        pad = width - len(ids)
        input_ids.append(ids + [pad_id] * pad)
        labels.append(lab + [-100] * pad)
        masks.append([1] * len(ids) + [0] * pad)
    return (torch.tensor(input_ids), torch.tensor(labels),
            torch.tensor(masks))


def lr_at(step: int, total: int, base: float, warmup: int) -> float:
    if step < warmup:
        return base * (step + 1) / max(1, warmup)
    progress = (step - warmup) / max(1, total - warmup)
    return base * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * progress)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--seq", type=int, default=512)
    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--warmup", type=int, default=20)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=32)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--log-every", type=int, default=10)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--merge-out", default="")
    parser.add_argument("--load-4bit", action="store_true",
                        help="quantize an fp16 checkpoint to NF4 at load time")
    parser.add_argument("--no-grad-checkpoint", action="store_true",
                        help="disable gradient checkpointing for speed")
    parser.add_argument("--init-adapter", default="",
                        help="initialise LoRA weights from this PEFT adapter")
    parser.add_argument("--l2sp", type=float, default=0.0,
                        help="L2-SP penalty toward the initial adapter")
    parser.add_argument("--kl-ref", default="",
                        help="frozen PEFT adapter used as the KL reference")
    parser.add_argument("--kl-beta", type=float, default=0.0,
                        help="weight for the KL-to-reference term")
    parser.add_argument("--kl-temp", type=float, default=2.0,
                        help="temperature for the KL term")
    args = parser.parse_args()

    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    tokenizer = AutoTokenizer.from_pretrained(args.base, trust_remote_code=True)
    if not getattr(tokenizer, "chat_template", None):
        template = None
        local = Path(args.base) / "chat_template.jinja"
        if local.is_file():
            template = local.read_text(encoding="utf-8")
        else:
            try:
                from huggingface_hub import hf_hub_download
                template = Path(hf_hub_download(
                    args.base, "chat_template.jinja")).read_text(
                        encoding="utf-8")
            except Exception:
                template = None
        if template:
            tokenizer.chat_template = template
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    pad_id = tokenizer.pad_token_id
    rows = read_rows(ROOT / args.data if not Path(args.data).is_absolute()
                     else Path(args.data))
    encoded = []
    for messages in rows:
        ids, labels = encode(tokenizer, messages, args.seq)
        if ids:
            encoded.append((ids, labels))
    print(json.dumps({"rows": len(rows), "usable": len(encoded),
                      "seq": args.seq}), flush=True)

    load_kwargs = {"device_map": {"": 0}, "trust_remote_code": True}
    if args.load_4bit:
        load_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16)
    model = AutoModelForCausalLM.from_pretrained(args.base, **load_kwargs)
    model.config.use_cache = False
    if getattr(model, "is_loaded_in_4bit", False) or \
            getattr(model, "is_loaded_in_8bit", False):
        model = prepare_model_for_kbit_training(model)
    model.gradient_checkpointing_enable()
    config = LoraConfig(
        r=args.rank, lora_alpha=args.alpha, lora_dropout=args.dropout,
        bias="none", task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"])
    model = get_peft_model(model, config)
    if args.init_adapter:
        from safetensors.torch import load_file
        state = load_file(
            Path(args.init_adapter) / "adapter_model.safetensors")
        import re
        state = {
            re.sub(r"\.lora_([AB])\.weight$",
                   r".lora_\1.default.weight", key): value
            for key, value in state.items()
        }
        loaded = model.load_state_dict(state, strict=False)
        print(json.dumps({
            "init_adapter": args.init_adapter,
            "missing": len(loaded.missing_keys),
            "unexpected": len(loaded.unexpected_keys),
        }), flush=True)
    reference = {}
    if args.l2sp > 0:
        reference = {name: param.detach().clone()
                     for name, param in model.named_parameters()
                     if param.requires_grad}
        print(json.dumps({"l2sp": args.l2sp,
                          "reference_tensors": len(reference)},
                         ), flush=True)
    if args.kl_ref:
        model.load_adapter(args.kl_ref, adapter_name="ref",
                           is_trainable=False)
        model.set_adapter("default")
        print(json.dumps({"kl_ref": args.kl_ref,
                          "kl_beta": args.kl_beta,
                          "kl_temp": args.kl_temp}), flush=True)
    if args.no_grad_checkpoint:
        try:
            model.gradient_checkpointing_disable()
        except Exception:
            pass
    model.print_trainable_parameters()
    trainable = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable, lr=args.lr,
                                  betas=(0.9, 0.95), weight_decay=0.01)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    log = (out / "train_log.jsonl").open("w", encoding="utf-8", newline="\n")

    model.train()
    t0 = time.time()
    seen = 0
    for step in range(args.steps):
        lr = lr_at(step, args.steps, args.lr, args.warmup)
        for group in optimizer.param_groups:
            group["lr"] = lr
        optimizer.zero_grad(set_to_none=True)
        total_loss = 0.0
        for _ in range(args.grad_accum):
            chunk = [random.choice(encoded) for _ in range(args.batch)]
            input_ids, labels, mask = batch(chunk, pad_id)
            input_ids = input_ids.to("cuda")
            labels = labels.to("cuda")
            mask = mask.to("cuda")
            with torch.amp.autocast("cuda", dtype=torch.float16):
                if args.kl_ref:
                    with torch.no_grad():
                        model.set_adapter("ref")
                        ref_logits = model(
                            input_ids=input_ids,
                            attention_mask=mask).logits
                    model.set_adapter("default")
                logits = model(input_ids=input_ids, attention_mask=mask).logits
                loss = torch.nn.functional.cross_entropy(
                    logits[:, :-1].reshape(-1, logits.size(-1)),
                    labels[:, 1:].reshape(-1), ignore_index=-100)
                if args.kl_ref and args.kl_beta > 0:
                    temp = max(float(args.kl_temp), 1e-6)
                    logp = torch.nn.functional.log_softmax(
                        logits[:, :-1] / temp, dim=-1)
                    refp = torch.nn.functional.log_softmax(
                        ref_logits[:, :-1] / temp, dim=-1)
                    kl = torch.nn.functional.kl_div(
                        logp, refp, log_target=True,
                        reduction="none").sum(-1)
                    valid = (labels[:, 1:] != -100).float()
                    kl = (kl * valid).sum() / valid.sum().clamp(min=1.0)
                    loss = loss + args.kl_beta * temp * temp * kl
                if args.l2sp > 0:
                    penalty = sum(
                        ((param - reference[name]) ** 2).sum()
                        for name, param in model.named_parameters()
                        if param.requires_grad)
                    loss = loss + args.l2sp * penalty
            (loss / args.grad_accum).backward()
            total_loss += float(loss.detach())
            seen += int(mask.sum())
        torch.nn.utils.clip_grad_norm_(trainable, 1.0)
        optimizer.step()
        if step % args.log_every == 0 or step == args.steps - 1:
            elapsed = time.time() - t0
            row = {"step": step + 1,
                   "loss": round(total_loss / args.grad_accum, 4),
                   "lr": round(lr, 8), "tokens": seen,
                   "tok_s": round(seen / max(elapsed, 1e-9), 1),
                   "elapsed_s": round(elapsed, 1)}
            print(json.dumps(row), flush=True)
            log.write(json.dumps(row) + "\n")
            log.flush()
        if (step + 1) % args.save_every == 0 or step == args.steps - 1:
            model.save_pretrained(str(out / "adapter"))
            tokenizer.save_pretrained(str(out / "adapter"))
            torch.save({"step": step + 1, "rank": args.rank,
                        "alpha": args.alpha, "base": args.base},
                       out / "train_meta.pt")
    log.close()
    print(json.dumps({"saved": str(out / "adapter"),
                      "steps": args.steps, "tokens": seen}), flush=True)

    if args.merge_out:
        merged = model.merge_and_unload()
        merged.save_pretrained(str(ROOT / args.merge_out),
                               safe_serialization=True)
        tokenizer.save_pretrained(str(ROOT / args.merge_out))
        print(json.dumps({"merged": str(ROOT / args.merge_out)}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
