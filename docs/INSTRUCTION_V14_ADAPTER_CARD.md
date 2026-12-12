# Atom Zero 1.5B instruction v14 format adapter (s13)

Status: **component of the 4.9.0 verifier-guided pipeline**, not a standalone
product claim. The raw adapter is unsafe without the safety layer. No ASI/RSI
or general-safety claim.

## Base and adapter

- Base: `byjameson/atom-zero-1.5b`
- Repo: `byjameson/atom-zero-1.5b-instruction-v14-s13`
- LoRA: rank 32, alpha 64, 147,770,496 bytes
- Adapter SHA-256:
  `b1d91787d56d77a4b314b458a30f8c664f53c10c9cd72651386ac1f7932ffdf2`
- Init / KL reference: 4.8.0 v11b s23
- Training: frozen v14 mix (5,886 rows = v11 base + v13 format + targeted/
  safety replay), 800 steps, KL beta 0.2, seed 13, one free Kaggle T4

## Where it is used

The v18 pipeline routes `max_words`, `json_keys`, `contains_all` and
`unknown`-style format prompts through this adapter when its answer passes the
parsed rule. It is a format specialist; it is not the chat/safety path.

## Results (pipeline context)

- Formal holdout45 as a standalone adapter: **54/65**, targeted 24/25,
  unknown 4/5; guards benign 13/24.
- The v18 verifier selects it for some prompts; the full pipeline scores
  **59/65** with base guards 17/24, 12/12, 7/8.
- Holdout44 standalone: 54/65; holdout42: 49/65.

## Limitations

- The adapter alone does not pass the 58/65 gate and drops benign guard rows.
- It is one component of a verifier-guided ensemble.
- No code, tool-use, general-safety or ASI/RSI capability is claimed.

## Use

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM

base = AutoModelForCausalLM.from_pretrained("byjameson/atom-zero-1.5b")
model = PeftModel.from_pretrained(
    base, "byjameson/atom-zero-1.5b-instruction-v14-s13")
```

Use `atomzero-verify-chat` for the verified pipeline and keep the safety layer
enabled in shared paths.
