# Pre-registration: v26 second-domain (day-of-week) tool stage

**Result: PASSED** — see `docs/PASS_SKILL_V26_DATE_TOOL.md`.

Frozen before the date adapter proposal loop and gate run. No result from
holdout18 was inspected before this file; holdout18 is not used for training or
prompt selection.

## Question

Can the same v26 loop accept a second, independently trained Atom Zero tool
proposal, and can the accepted tool be routed in the product path without
regressing the v25 exact-skill tools or over-routing chat?

## Frozen data

| item | value |
|---|---|
| date discovery | `data/skills_v26/date_discovery.jsonl`, 20 rows, SHA `8b5383e8...` |
| holdout18 | `data/skills_v26/holdout18.jsonl`, 100 rows, SHA `c6002e7a...` |
| adapter train mix | `data/tool_adapter_v26_dates/train_mix.jsonl`, 450 rows, SHA `007f88b0...` |
| hidden tests | 28 frozen cases in `research/date_tool_tests.py` |

The train mix excludes holdout18 and discovery prompts. Example dates in the
training prompts are placeholders and never carry a weekday label; the target
is the generic implementation, not a date-to-weekday table. Holdout18 is only
used after the proposal loop to measure reuse.

## Acceptance criteria (all required)

1. Discovery failure cluster: baseline rate < 0.5 (measured strict **0/20**;
   lenient weekday-only **2/20** before training).
2. Proposal: Atom Zero date adapter proposes `weekday_of`; public 6/6,
   validation 6/6, hidden **28/28**.
3. Registry: `date_weekday` status `accepted`, stage `tool-adapter`, code hash
   matches the accepted attempt, and the code is re-run through the sandbox at
   gate time (not trusted from the loop artifact).
4. Reuse: holdout18 **100/100**, with frozen file/manifest hashes and
   provenance hashes checked.
5. Product path: `atomzero.accepted_tools` routes the accepted time and date
   tools; holdout17 **100/100** and holdout18 **100/100** through the actual
   prompt router. Locale-dependent weekday code (`strftime("%A")` or dynamic
   format specs) is rejected.
6. No over-routing: all 40 chat holdout14 prompts return `handled: False`.
7. v25 non-regression: arithmetic **100/100**, date **100/100**, 0 wrong
   parses, 10/10 probes `None`, router matrix **29/29**.
8. Full test suite passes.

Any failure rejects the stage. No release, no self-tooling/ASI claim from this
branch unless every criterion above passes; even then the claim is narrow and
adapter-assisted.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init/KL ref `tmp/v11b_s23_local`, 600 steps,
rank 32/alpha 64, lr 4e-5, KL beta 0.2, seed 33. Adapter SHA is recorded in the
pass/reject document after training; it is not an acceptance criterion.
