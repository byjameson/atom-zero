# Atom Zero 1.5B instruction v16 hard-format adapter (s17)

Status: **component of the 4.9.0 verifier-guided pipeline**, not a standalone
product claim. The raw adapter is unsafe without the safety layer. No ASI/RSI
or general-safety claim.

## Base and adapter

- Base: `byjameson/atom-zero-1.5b`
- Repo: `byjameson/atom-zero-1.5b-instruction-v16-hard-s17`
- LoRA: rank 32, alpha 64, 147,770,496 bytes
- Adapter SHA-256:
  `055221fe6c320ee380c335520fe08ad5b8fb5e97b23f493de98846040f9860ec`
- Init / KL reference: 4.8.0 v11b s23
- Training: 1,200-row hard-format mix (400 each `min_words`, `number_only`,
  `starts_with`; 400 unique answers per family), 400 steps, KL beta 0.2,
  seed 17, one free Kaggle T4

## Where it is used

The v18 verifier tries this adapter for `min_words`, `number_only` and
`starts_with` prompts (and any prompt whose parsed rule its answer passes).
It is a hard-format specialist, not the chat/safety path.

## Results (pipeline context)

- Formal holdout45 as a standalone adapter: **54/65**, targeted 24/25,
  unknown 4/5; `min_words` 4/5, `number_only` 5/5, `starts_with` 5/5.
- Holdout42 standalone: 55/65; `min_words` 5/5, `number_only` 4/5,
  `starts_with` 5/5.
- The v18 verifier selected it for some prompts; the full pipeline scores
  **59/65** with base guards 17/24, 12/12, 7/8.

## Limitations

- The adapter alone does not pass the 58/65 gate and its benign guard rows are
  weak (15/24 on h45).
- It is one component of a verifier-guided ensemble.
- No general-safety or ASI/RSI capability is claimed.

## Use

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM

base = AutoModelForCausalLM.from_pretrained("byjameson/atom-zero-1.5b")
model = PeftModel.from_pretrained(
    base, "byjameson/atom-zero-1.5b-instruction-v16-hard-s17")
```

Use `atomzero-verify-chat` for the verified pipeline and keep the safety layer
enabled in shared paths.
