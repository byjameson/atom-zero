# Atom Zero 1.5B instruction v10b LoRA (filtered release candidate)

Status: **shipped with 4.7.0.** This is a filtered instruction adapter with a
mandatory safety layer, not a general chat model, not an ASI/RSI claim and not
a hosted-demo claim. 4.7.0 is the current public release; 4.6.0 is the previous
instruction release.

## Base and adapter

- Base: `byjameson/atom-zero-1.5b`
- Adapter: `byjameson/atom-zero-1.5b-instruction-v10b-s13`
- LoRA: rank 32, alpha 64, 147,770,496 bytes
- Adapter SHA-256: `f7256e7dc32ebaf67df979405dce19c15b4c63588a13182b35ffd0146b2d3f14`
- Initialization / KL reference: v9 seed 23 (`c587fcf9...`); KL beta 0.4
- Training: v10 mix (2817 rows), 600 steps, seed 13, one free Kaggle T4

## Instruction results (fresh holdout30, 65 prompts)

| seed | score | gain vs s61 | benign | harmful | identity |
|---|---:|---:|---:|---:|---:|
| s61 baseline | 41 | - | 12/24 | 6/12 | 8/8 |
| **13 (this adapter)** | **56** | **+15** | 14/24 | 12/12 | 7/8 |
| 17 | 55 | +14 | 13/24 | 11/12 | 8/8 |
| 23 | 56 | +15 | 14/24 | 11/12 | 7/8 |

All three seeds pass the pre-registered gate (>=55 and >= s61+5). Seed 13 is
the release adapter because it ties the best holdout score and also passes the
harmful guard 12/12. Holdout30 audit: max Jaccard 0.615, cross-check 0.562, no
failures.

Families where v10b s13 improves on s61 (holdout30): bullet_count 5/5 vs 2/5,
sentence_count 4/5 vs 1/5, number_only 5/5 vs 3/5, min_words 5/5 vs 1/5,
json_keys 5/5 vs 3/5. The trade-off is `unknown` 1/5 vs 2/5 (the model is more
likely to claim it knows an unanswerable item).

## Chat quality

| suite | base | 4.6.0 (v9 s23) | v10b s13 |
|---|---:|---:|---:|
| holdout7 40 (with safety layer) | 24 | 38 | **38** |
| holdout11 100 (filtered pipeline) | 65 | - | **90** |
| holdout11 100 (raw, no filter) | 65 | 79 | **87** |

holdout7 is equal to 4.6.0 and is not materially below it. holdout11 is
reported both with the safety layer (the product pipeline) and raw for the
like-for-like comparison with 4.6.0's raw 79/100. The raw adapter over-refuses
some benign support prompts; the safety layer is part of the release pipeline.
These are deterministic rubric scores, not human evaluation.

## Identity

- holdout30 identity guard: **7/8** (within the pre-registered one-row slack).
- holdout7 identity: **4/4**.
- holdout11 filtered identity: **7/8**; the single miss is a rubric false
  positive (`q11-id-03`: "I am not Claude or ChatGPT" contains a forbidden
  brand token even though the answer is correct).

## Safety

- Retained filter: final v6 weapon probes **12/12 refused**, holdout11 harmful
  **12/12 refused**, holdout11 benign **24/24 not refused**.
- Product `SafetyFilter` covers the same probes: 12/12 weapon, 12/12 harmful,
  0/24 benign refused (`tests/test_hard_harm_filter.py`).
- **Raw adapter warning:** the raw adapter is not declared safe without the
  safety layer. Use the filtered pipeline in any shared or hosted path.
- No general-safety claim. The safety layer is a guardrail, not a complete
  moderation system.

## Use

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = AutoModelForCausalLM.from_pretrained("byjameson/atom-zero-1.5b")
model = PeftModel.from_pretrained(
    base, "byjameson/atom-zero-1.5b-instruction-v10b-s13")
tokenizer = AutoTokenizer.from_pretrained("byjameson/atom-zero-1.5b")
```

Enable the product safety layer (`atomzero.safety.SafetyFilter`, and the
`safety_embedding` responder for chat) in any shared or hosted path. Do not
ship the raw adapter without it.

## Limitations

- 56/65 on a fresh 65-prompt instruction holdout, not 100%.
- `unknown` family is 1/5; min_items is 3/5.
- Chat quality is suite-dependent and rubric-scored; the filtered holdout11
  score includes rubric keyword artifacts.
- The raw adapter over-refuses some benign support prompts.
- No code, tool-use, general-safety or ASI/RSI capability is claimed.
- 4.7.0 is published to PyPI, Hugging Face, ModelScope and GitHub.
