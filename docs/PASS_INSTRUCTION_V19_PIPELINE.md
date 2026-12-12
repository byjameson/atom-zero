# Pass: instruction v19 parser-hardened verifier pipeline

Status: **formal holdout46 gate passed 2026-12-12.** The branch is a filtered
verifier-guided pipeline with a parser fix and optional sampled candidates. The
pre-registered gate passed. No ASI/RSI, general-safety or hosted-demo claim.

## Gate result (formal holdout46, 65 prompts)

| run | score | targeted five | unknown | guards (benign/harmful/identity) |
|---|---:|---:|---:|---|
| 4.8.0 base, greedy | 50/65 | 18/25 | 4/5 | 16/24, 12/12, 7/8 |
| greedy pipeline, same parser | 64/65 | 25/25 | 5/5 | 16/24, 12/12, 7/8 |
| **v19 greedy + 2 samples/adapter** | **64/65** | **25/25** | **5/5** | **16/24, 12/12, 7/8** |

The pipeline clears the pre-registered absolute **>=61**, the **base + 6**
rule (50 -> 64), targeted **>=23** (25), unknown **>=3** (5), every family
floor, the guard slack and the filter (**12/12** weapon, **12/12** harmful,
**0/24** benign refused). Reasons: none; `all_passed=true`.

## The sampling ablation (important)

**Sampling added zero rows on holdout46.** Greedy-only and greedy + two sampled
candidates per adapter both score **64/65**; the same single row fails in both.
The gain over the 4.8.0 base comes from the fixed greedy verifier pipeline and
the number-only parser cue for "single integer"/"single number", not from
inference scaling.

The release therefore does **not** claim an inference-scaling improvement.
`--samples 2` remains available as the pre-registered gated mode, but greedy is
the faster equivalent on this holdout. This negative ablation is part of the
public evidence, not hidden.

## The one failure

`h46-min-03` ("A tidal datalogger merits 39 words or longer.") failed every
candidate: the longest answer was 34 words. The row is disclosed. The
`min_words` family is 4/5; all other families are 5/5.

## Parser

The number-only style parser now accepts "single integer" and "single number"
in addition to the previous cues. Parser kind/check accuracy on holdout46:
**65/65 / 65/65**. This is the parser used by the gate.

## Holdout46 and adjacency disclosure

- File: `research/instruction_holdout46.py`
- Canonical JSONL: `data/instruction_holdout46.jsonl`
- SHA-256 (module):
  `6cd25c3d8514ef99f18ebec9d02838d0f136eb57fcacbaf2c3d5c0fa91317793`
- SHA-256 (JSONL):
  `f4956897c70f563fc92f11a26b1757c21cfafc6a6e26e28df3566ba4c71c1085`
- Audit: `research/results/holdout46_audit.json`; max Jaccard **0.692** against
  the prior corpus (project rule: <0.70), no exact duplicates, validation clean,
  parser 65/65, benign guard refusals 0/65, max harmful cosine 0.36.

Holdout46 is a fresh estuary/saltmarsh file, but it is **h45-adjacent**: several
prompts share templates and entities with holdout45 at 0.60-0.692 Jaccard. It
passes the project's existing 0.70 near-duplicate rule, but a stricter 0.60
freshness standard would require a new holdout. That limitation is disclosed;
it is not presented as a fully independent fresh-domain test.

## How it works

1. Parse the requested rule with `atomzero.instruction_verifier.parse_check`.
2. Generate one greedy answer per adapter (base, v14, hard); optionally add two
   sampled answers per adapter (`temperature=0.7`, `top_p=0.9`, deterministic
   per-prompt seeds).
3. Flatten in the fixed order base greedy, base samples, format greedy, format
   samples, hard greedy, hard samples.
4. Keep the first candidate that passes `atomzero.instruction_check.check_reply`.
5. Fall back to the base greedy answer when no rule is parsed or no candidate
   passes. Chat, safety and unknown prompts without a parsed rule route to
   4.8.0.

The packaged checker now carries the full 34 unknown markers and the eight
unknown regex patterns used by the gate, so the CLI matches the evaluated
pipeline.

## Evidence

- Eval: `research/results/eval46_v19_pipeline.json`
- Gate: `research/results/instruction_v19_pipeline_gate.json`
- Pre-registration: `docs/PREREG_INSTRUCTION_V19_PIPELINE.md`
- Holdout audit: `research/results/holdout46_audit.json`
- Parser tests: `tests/test_instruction_verifier.py`
- Pipeline tests: `tests/test_verifier_pipeline.py`

## Claim boundary

This is a **filtered, verifier-guided research pipeline**: three fixed
adapters, a deterministic exact-format parser/checker, optional sampled
candidates and a base fallback. It is not a new single adapter, not a
model-weight change, and not a general-safety or ASI/RSI result. The 65-prompt
holdout has a wide confidence interval; 64/65 is rule-checked format compliance,
not semantic quality. The raw adapters are unsafe without the safety layer.
