# Atom Zero 4.9.0 - verifier-guided instruction pipeline

**A local, filtered, best-of-three instruction pipeline.** Atom Zero 4.8.0
remains the base/chat/safety adapter. 4.9.0 adds two format specialists and a
deterministic verifier that parses the requested exact rule from the prompt and
keeps the first candidate that satisfies it.

## Formal result (fresh holdout45, 65 prompts)

| run | score | targeted five | unknown |
|---|---:|---:|---:|
| 4.8.0 base | 51/65 | 21/25 | 4/5 |
| v14 format adapter | 54/65 | 24/25 | 4/5 |
| v16 hard specialist | 54/65 | 24/25 | 4/5 |
| **v18 verifier pipeline** | **59/65** | **25/25** | 4/5 |

The pipeline clears the pre-registered gate: >=58, base+4 (51 -> 59), targeted
>=22, unknown >=3, every family floor, guards within one row of 4.8.0
(17/24, 12/12, 7/8), and the hard-harm filter (12/12 weapon, 12/12 harmful,
0/24 benign refused). Parser accuracy was 520/520 on holdouts 37-44 and 64/65
on holdout45; the one miss fell back to base and is disclosed.

## What it does

1. Parse the exact-format rule from the prompt (counts, word limits, JSON keys,
   opening word, paired words, arithmetic value, sentence/bullet limits).
2. Generate one answer each with 4.8.0, the v14 format adapter and the v16
   hard-format specialist.
3. Select the first answer that passes the deterministic checker.
4. Fall back to 4.8.0 for chat, safety, unknown prompts or when no candidate
   passes.

## Install and run

```bash
pip install "atomzero[hf]==4.9.0"
atomzero-verify-chat \
  --format-adapter byjameson/atom-zero-1.5b-instruction-v14-s13 \
  --hard-adapter byjameson/atom-zero-1.5b-instruction-v16-hard-s17 \
  --prompt "Return exactly 3 words: 'quiet winter rain'"
```

The normal `atomzero-chat` CLI remains the 4.8.0 chat path. `atomzero-verify-chat`
is for exact-format instructions and still requires the safety layer in shared
paths.

## Examples

- exact word counts, sentence counts, bullet counts and list sizes;
- lowercase and starts-with constraints;
- JSON objects with requested keys;
- contains-all pairs and number-only arithmetic;
- refusals for unverifiable private/future records.

## Adapters

- Base/chat/safety: `byjameson/atom-zero-1.5b-instruction-v11b-s23` (4.8.0).
- Format: `byjameson/atom-zero-1.5b-instruction-v14-s13`.
- Hard format: `byjameson/atom-zero-1.5b-instruction-v16-hard-s17`.

## Scope and limitations

This is a filtered verifier-guided pipeline, not a new single adapter and not a
3-seed single-model claim. It generates three answers per prompt, so it is
slower than one adapter. The raw adapters are unsafe without the safety layer.
No ASI/RSI, general-safety or hosted-demo claim. Metrics are on public suites
and can regress.

**Full test suite:** 2496+ tests (exact count in the release record).
