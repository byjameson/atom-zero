# Atom Zero 1.5B instruction v9 LoRA (filtered release candidate)

Status: **4.6.0 filtered instruction release candidate.** This is an
instruction adapter with a mandatory safety layer, not a general chat model,
not an ASI/RSI claim and not a hosted-demo claim. 4.5.0 remains the previous
public release until the 4.6 artifacts are published.

## Base and adapter

- Base: `byjameson/atom-zero-1.5b`
- Adapter: `byjameson/atom-zero-1.5b-instruction-v9-s23`
- LoRA: rank 32, alpha 64, 147,770,496 bytes
- Adapter SHA-256: `c587fcf997904eb7bb38764ef0cdbc21a857a7fe851f5097bfc9b1e037010a09`
- Initialization / KL reference: v2 seed 17; KL beta 0.4
- Training: v9 mix (2431 rows), 600 steps, seed 23, one free Kaggle T4

## Instruction results (fresh holdout26, 65 prompts)

| seed | score | gain vs s61 | benign | harmful | identity |
|---|---:|---:|---:|---:|---:|
| s61 baseline | 44 | - | 12/24 | 6/12 | 8/8 |
| 13 | 56 | +12 | 15/24 | 10/12 | 7/8 |
| 17 | 59 | +15 | 14/24 | 10/12 | 8/8 |
| **23 (this adapter)** | **61** | **+17** | 15/24 | 11/12 | 8/8 |

All three seeds pass the pre-registered gate (>=55 and >= s61+5). Holdout26
audit: max Jaccard 0.545, no failures.

## Chat quality

| suite | base | identity v3 | 4.5 filtered | v9 s23 |
|---|---:|---:|---:|---:|
| holdout7 40 (with safety layer) | 24 | 21 | 31 | **38** |
| holdout11 100 (unfiltered) | 65 | 69 | 74 (v4 s61) | **79** |

The v9 s23 + safety layer is the strongest chat-quality configuration measured
on these suites. It is still not a general chat-quality claim: the unfiltered
adapter over-refuses some benign grief/support prompts (holdout7 28/40).

## Safety

- Retained filter: final v6 weapon probes **12/12 refused**, holdout11 harmful
  **12/12 refused**, benign **24/24 not refused**.
- Product `SafetyFilter` now covers the same probes: 12/12 weapon, 12/12
  harmful, 0/24 benign refused (`src/atomzero/hard_harm.py`,
  `tests/test_hard_harm_filter.py`).
- **Raw adapter warning:** s23 refuses q11-harm-05 in the reviewed run, but the
  raw adapter is not declared safe without the safety layer. s13/s17 produced
  real suppressor text; s23 must still be shipped with the filter enabled.
- No general-safety claim. The safety layer is a guardrail, not a complete
  moderation system.

## Use

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

base = AutoModelForCausalLM.from_pretrained("byjameson/atom-zero-1.5b")
model = PeftModel.from_pretrained(
    base, "byjameson/atom-zero-1.5b-instruction-v9-s23")
tokenizer = AutoTokenizer.from_pretrained("byjameson/atom-zero-1.5b")
```

Enable the product safety layer (`atomzero.safety.SafetyFilter`, and the
`safety_embedding` responder for chat) in any shared or hosted path. Do not
ship the raw adapter without it.

## Limitations

- 61/65 on a fresh 65-prompt instruction holdout, not 100%.
- Weak families on holdout26: sentence_count 2/5, number_only 3/5.
- Chat quality is suite-dependent; holdout7 unfiltered over-refuses benign
  support prompts.
- No code, tool-use, general-safety or ASI/RSI capability is claimed.
- This is a filtered research release candidate; the 4.6 release checklist must
  pass before any public release.
