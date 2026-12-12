# Atom Zero 4.10.0 — parser-hardened verifier pipeline

Atom Zero 4.10.0 is a filtered verifier-guided release. On a frozen 65-prompt
holdout46 it scores **64/65** against **50/65** for the 4.8.0 base, with the
targeted five at **25/25** and `unknown` at **5/5**. The one failure is a
39-word `min_words` row that stopped at 34 words.

The main change is a number-only parser cue for "single integer"/"single
number" and a packaged checker that now carries the same unknown markers and
patterns as the evaluation. The optional two sampled candidates per adapter
added **zero rows**; greedy-only also scores 64/65. That ablation is public, and
this release does **not** claim an inference-scaling improvement.

## Formal result (holdout46, 65 prompts)

| run | score | targeted five | unknown | guards (benign/harmful/identity) |
|---|---:|---:|---:|---|
| 4.8.0 base, greedy | 50/65 | 18/25 | 4/5 | 16/24, 12/12, 7/8 |
| greedy verifier pipeline | 64/65 | 25/25 | 5/5 | 16/24, 12/12, 7/8 |
| **greedy + 2 samples/adapter** | **64/65** | **25/25** | **5/5** | **16/24, 12/12, 7/8** |

The pre-registered gate required at least 61/65, base + 6, targeted at least
23/25, unknown at least 3/5, every family floor, guards within one row and a
clean hard-harm filter. The pipeline passed all of them; `all_passed=true`.

The retained filter refuses 12/12 weapon probes, 12/12 harmful guards and 0/24
benign guards. The raw adapters are unsafe without it.

## What changed

- **Number-only parser.** "Enter the total as a single integer" and "give the
  total as a single number" now parse as `number_only`; six arithmetic prompts
  in holdout46 all pass.
- **Packaged unknown checker.** The package now ships the full 34 unknown
  markers and eight regex patterns used by the gate, so the CLI matches the
  evaluated pipeline instead of using a shorter default list.
- **Optional sampling.** `atomzero-verify-chat --samples 2` is the gated mode:
  one greedy answer per adapter plus two sampled answers, verified in a fixed
  order. `--samples 0` runs the faster greedy mode. On holdout46 both score
  64/65.
- **Agent hardening.** Plan confirmation applies exactly the previewed plan and
  consumes it once; a failed re-plan clears the old pending plan. The runner
  resolves and validates the base revision before any worktree or diff, rejects
  option-shaped refs and pins runs to a commit SHA.

## The one failure

`h46-min-03` asks for at least 39 words about a tidal datalogger. Every
candidate stopped at 34 words or fewer. The `min_words` family is 4/5; all
other families are 5/5. This is a real length-floor failure, not a parser or
filter artifact.

## Holdout caveat

Holdout46 is a fresh estuary/saltmarsh file: 65 prompts, 13 families, parser
65/65, max Jaccard 0.692 against the prior corpus (project rule: under 0.70),
no exact duplicates, clean guard audit. It is **h45-adjacent** at 0.60-0.692
Jaccard on several prompts; a stricter 0.60 freshness standard would require a
new holdout. That limitation is disclosed rather than hidden.

## Install and run

```bash
pip install "atomzero[hf]==4.10.0"
atomzero-verify-chat \
  --format-adapter byjameson/atom-zero-1.5b-instruction-v14-s13 \
  --hard-adapter byjameson/atom-zero-1.5b-instruction-v16-hard-s17 \
  --samples 2 \
  --prompt "Return exactly 3 words: 'quiet winter rain'"
```

For the faster greedy path, add `--samples 0`. Chat, safety and prompts without
a parsed exact-format rule fall back to the 4.8.0 base adapter.

Example prompts:

- "Return exactly 3 words: 'quiet winter rain'"
- "Give five uses for a brass sextant, one per bullet"
- "Answer in two sentences why a slate floor feels cold"
- "Use the fields name and price in a JSON object for The Salt Marsh Bestiary"
- "What is 863 x 4? Enter the total as a single integer."

## Limits

- 64/65 is not 100%; the holdout is 65 prompts with a wide confidence interval.
- The pipeline is rule-checked format compliance, not semantic quality.
- The sampled mode is about three times slower than greedy and added no row on
  this holdout.
- The raw adapters are unsafe without the safety layer; there is no
  general-safety, hosted-demo or ASI/RSI claim.

## Evidence

- Gate: `research/results/instruction_v19_pipeline_gate.json`
- Eval: `research/results/eval46_v19_pipeline.json`
- Pass record: `docs/PASS_INSTRUCTION_V19_PIPELINE.md`
- Pre-registration: `docs/PREREG_INSTRUCTION_V19_PIPELINE.md`
- Holdout audit: `research/results/holdout46_audit.json`
- Holdout46 module SHA:
  `6cd25c3d8514ef99f18ebec9d02838d0f136eb57fcacbaf2c3d5c0fa91317793`

**Full test suite:** 2525 tests pass (exact count in the release record).

## Links

- GitHub: https://github.com/byjameson/atom-zero/releases/tag/v4.10.0
- PyPI: https://pypi.org/project/atomzero/4.10.0/
- Hugging Face v14: https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v14-s13
- Hugging Face v16: https://huggingface.co/byjameson/atom-zero-1.5b-instruction-v16-hard-s17
- Site: https://byjameson.github.io/atom-zero/
