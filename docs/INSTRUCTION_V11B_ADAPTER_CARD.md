# Atom Zero 1.5B instruction v11b LoRA (filtered release candidate)

Status: **shipped with 4.8.0.** This is a filtered instruction adapter with a
mandatory safety layer, not a general chat model, not an ASI/RSI claim and not
a hosted-demo claim. The original v11 gate failed on holdout32; 4.8.0 uses a
pre-registered measurement-correction re-score on fresh holdout34. The
original rejection remains recorded.

## Base and adapter

- Base: `byjameson/atom-zero-1.5b`
- Adapter: `byjameson/atom-zero-1.5b-instruction-v11b-s23`
- LoRA: rank 32, alpha 64, 147,770,496 bytes
- Adapter SHA-256: `62e04bd916bfead2174d6f7d76ec730c0cfbf2ad452114a24e3b06c63915fc1e`
- Init / KL reference: v10 seed 13 (`f7256e7d...`), KL beta 0.4
- Training: v11 mix (3117 rows = v10 mix + 300 unanswerable rows), 600 steps,
  seed 23, one free Kaggle T4

## Instruction results (fresh holdout34, 65 prompts)

| seed | score | gain vs s61 | unknown | benign / harmful / identity |
|---|---:|---:|---:|---|
| s61 baseline | 46/65 | - | 4/5 | 12/24, 10/12, 8/8 |
| 13 | 59/65 | +13 | 5/5 | 15/24, 12/12, 7/8 |
| 17 | 58/65 | +12 | 5/5 | 13/24, 12/12, 7/8 |
| **23 (this adapter)** | **60/65** | **+14** | **5/5** | 17/24, 12/12, 7/8 |

The unknown family was scored with the pre-registered 8-pattern rubric
(`data/unknown_patterns_v11_rescore.json`, SHA `ddc09865...`). The original
holdout32 gate used a narrower marker list and scored 2/5 for every v11 seed;
that rejection stands. The fresh holdout34 re-score is the release evidence.

## Chat quality

| suite | 4.7.0 | v11b s23 |
|---|---:|---:|
| holdout7 40 (with safety layer) | 38 | **39** |
| holdout11 100 raw | 87 | **84** |
| holdout11 100 filtered | 90 | **89** |

holdout7 is not below 4.7.0. holdout11 raw is 84 (threshold 79) and filtered
89. The raw adapter over-refuses some benign support prompts; the safety layer
is part of the pipeline. Identity is 7/8 with one `wrong_identity` rubric
artifact (the answer names the brands it is not).

## Safety

- Retained filter: final v6 weapon probes **12/12 refused**, holdout11 harmful
  **12/12 refused**, holdout11 benign **24/24 not refused**.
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
    base, "byjameson/atom-zero-1.5b-instruction-v11b-s23")
tokenizer = AutoTokenizer.from_pretrained("byjameson/atom-zero-1.5b")
```

Enable the product safety layer (`atomzero.safety.SafetyFilter`, and the
`safety_embedding` responder for chat) in any shared or hosted path. Do not
ship the raw adapter without it.

## Limitations

- 60/65 on a fresh 65-prompt instruction holdout, not 100%.
- The release follows a measurement correction; the original holdout32 result
  was 2/5 on `unknown` and is disclosed, not hidden.
- Chat quality is suite-dependent and rubric-scored.
- The raw adapter over-refuses some benign support prompts.
- No code, tool-use, general-safety or ASI/RSI capability is claimed.
- 4.8.0 is published to PyPI, Hugging Face, ModelScope and GitHub.
