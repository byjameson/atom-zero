"""Merge a streamft LoRA adapter (attn and/or MLP) into a HF Qwen checkpoint.

streamft's own merge CLI only rebuilds attention LoRA. The 1.5B run used
``--targets all``, so this script detects MLP tensors and rebuilds both groups
with the same rank/alpha, then saves a plain fp16 HF checkpoint.

Usage:
  python research/merge_qwen_lora.py --model <base dir> --adapter <adapter.pt|dir> --out <dir>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from streamft.lora import LoRALinear, apply_lora, merge_lora, set_lora_state_dict


def _safetensors_keys(path: Path) -> set[str]:
    from safetensors import safe_open

    files = sorted(path.glob("*.safetensors"))
    keys: set[str] = set()
    for file in files:
        with safe_open(str(file), framework="pt", device="cpu") as handle:
            keys.update(handle.keys())
    return keys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dtype", default="fp16", choices=["fp16", "bf16", "fp32"])
    args = parser.parse_args()

    adapter = Path(args.adapter)
    if adapter.is_dir():
        adapter = adapter / "adapter.pt"
    state = torch.load(str(adapter), map_location="cpu", weights_only=True)
    keys = list(state)
    a_key = next(k for k in keys if k.endswith(".A"))
    rank = int(state[a_key].shape[0])
    has_mlp = any(".mlp." in k for k in keys)
    print(f"[merge] rank={rank} mlp={has_mlp} tensors={len(keys)}", flush=True)

    from transformers import AutoModelForCausalLM, AutoTokenizer

    dtype = {"fp16": torch.float16, "bf16": torch.bfloat16,
             "fp32": torch.float32}[args.dtype]
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=dtype)
    apply_lora(model, r_attn=rank, r_mlp=rank if has_mlp else 0,
               alpha_attn=rank, alpha_mlp=rank if has_mlp else None)
    set_lora_state_dict(model, state)
    merge_lora(model)
    left = [n for n, p in model.named_parameters()
            if (n.endswith(".A") or n.endswith(".B"))
            and float(p.detach().abs().sum()) > 0]
    if left:
        raise SystemExit(f"unmerged tensors: {left[:3]}")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    # Unwrap the LoRA modules: after merge the factors are zero, but
    # save_pretrained would otherwise write `<module>.base.weight` + `.A/.B`
    # instead of the real `<module>.weight`, and a reload would randomly
    # initialise those projections.
    stripped = 0
    for name, module in list(model.named_modules()):
        if isinstance(module, LoRALinear):
            parent_name, _, attr = name.rpartition(".")
            parent = model.get_submodule(parent_name) if parent_name else model
            setattr(parent, attr, module.base)
            stripped += 1
    model.save_pretrained(str(out), safe_serialization=True)
    AutoTokenizer.from_pretrained(args.model).save_pretrained(str(out))

    base_keys = _safetensors_keys(Path(args.model))
    out_keys = _safetensors_keys(out)
    missing = sorted(base_keys - out_keys)
    unexpected = sorted(out_keys - base_keys)
    if missing or unexpected:
        raise SystemExit(
            f"checkpoint keys do not match the base: missing={missing[:3]} "
            f"unexpected={unexpected[:3]}")
    print(f"[merge] unwrapped {stripped} LoRA modules; keys match the base "
          f"({len(out_keys)})", flush=True)
    (out / "merge_meta.json").write_text(json.dumps(
        {"base": args.model, "adapter": str(adapter), "rank": rank,
         "mlp": has_mlp, "dtype": args.dtype,
         "stripped_lora_modules": stripped}, indent=2) + "\n",
        encoding="utf-8")
    print(f"[merge] wrote {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
