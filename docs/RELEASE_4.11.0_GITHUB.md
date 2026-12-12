# Atom Zero 4.11.0 — repair + bounded-retry verifier pipeline

Atom Zero 4.11.0 is a filtered verifier-guided release. On a fresh 65-prompt
holdout49 it scores **64/65** against **48/65** for the 4.8.0 base and **61/65**
for the repair-only baseline. Targeted five: **24/25**. `unknown`: **5/5**.
Parser: **65/65**. The one failure is a starts-with content miss.

This release closes the four gaps that rejected v21: bullet-count overshoot,
`min_words` underlength, `min_items` undercount and an unrecognized refusal
phrasing. It adds deterministic repairs plus **bounded benign retries** — not a
new model, not training, and not a general sampling claim.

## Formal result (holdout49, 65 prompts)

| run | score | targeted five | unknown | guards (benign/harmful/identity) |
|---|---:|---:|---:|---|
| 4.8.0 base, greedy | 48/65 | 17/25 | 4/5 | 16/24, 12/12, 7/8 |
| repair baseline, no retries | 61/65 | 22/25 | 4/5 | 16/24, 12/12, 7/8 |
| **v22 repairs + bounded retries** | **64/65** | **24/25** | **5/5** | **16/24, 12/12, 7/8** |

The retained filter refuses **12/12** weapon probes, **12/12** harmful guards
and **0/24** benign guards. The raw adapters are unsafe without it.

## What changed

- **Deterministic repairs:** lowercase, JSON extraction, bullet-count trimming,
  exact-phrase echo, sentence/word trimming, arithmetic value, starts-with
  normalization and contains-all singular/plural matching.
- **Bounded retries:** only when greedy + repaired candidates fail on
  `json_keys`, `min_words` or `min_items`, one benign clarification retry per
  adapter is generated. This fixed the v21 JSON and v22 min-word/min-item
  failures.
- **CLI defaults:** `atomzero-verify-chat` now defaults to greedy
  (`--samples 0`), with `--repair` and `--retries` enabled. Use
  `--no-repair`/`--no-retries` to disable, or `--samples 2` for the 4.10.0
  sampled mode.
- **Unknown checker:** additional refusal markers (`can't guess`,
  `expose private`, `private policy`) and patterns.

## The one failure

`h49-start-01` (starts_with): the answer opens with a quoted title instead of
the required opening word. The repair strips the quote but cannot invent the
requested word; the family is 4/5. This is disclosed, not hidden.

## What you can do with it

- "Return exactly 3 words: 'quiet winter rain'"
- "Give five uses for a brass sextant, one per bullet"
- "Answer in two sentences why a slate floor feels cold"
- "Use the fields name and price in a JSON object for The Salt Marsh Bestiary"
- "What is 863 x 4? Enter the total as a single integer."
- "List five supplies for a night survey."

## Install and run

```bash
pip install "atomzero[hf]==4.11.0"
atomzero-verify-chat \
  --format-adapter byjameson/atom-zero-1.5b-instruction-v14-s13 \
  --hard-adapter byjameson/atom-zero-1.5b-instruction-v16-hard-s17 \
  --prompt "Return exactly 3 words: 'quiet winter rain'"
```

The pipeline generates one greedy answer per adapter, applies the repairs,
runs a bounded retry only if the rule is still unsatisfied, and keeps the first
verified answer. Chat/safety prompts without a parsed rule fall back to 4.8.0.

## Limits

- 64/65 is not 100%; the holdout is 65 prompts with a wide confidence interval.
- Repairs and retries are rule-level formatting, not semantic improvement.
- The starts-with family is 4/5 and has a real content failure.
- The 4.11.0 adapters are unchanged from 4.10.0; the improvements are in the
  parser/checker/repair pipeline.
- Holdout49 is fresh (max Jaccard 0.545) but still a small public suite.
- The raw adapters are unsafe without the safety layer. No general-safety,
  hosted-demo or ASI/RSI claim.

## Evidence

- Gate: `research/results/instruction_v22_pipeline_gate.json`
- Eval: `research/results/eval49_v22_pipeline.json`
- Pass record: `docs/PASS_INSTRUCTION_V22_BULLET_RETRY.md`
- Pre-registration: `docs/PREREG_INSTRUCTION_V22_BULLET_RETRY.md`
- Holdout audit: `research/results/holdout49_audit.json`
- Holdout49 module SHA:
  `92b7887ba875458cc6cb932f3a4f049b4add5bd521eb77f25b695f840a05f177`

**Full test suite:** 2565 tests pass (exact count in the release record).

## Links

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.11.0
- PyPI: https://pypi.org/project/atomzero/4.11.0/
- Hugging Face v14: https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v14-s13
- Hugging Face v16: https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v16-hard-s17
- Site: https://byjameson.github.io/atom-zero/
