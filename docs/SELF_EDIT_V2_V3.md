# Self-edit v2 and v3: replay, drift targeting and a model proposal

Follow-up to the three-seed v1 result (3.3.0). Goal: keep the 3/3 checkpoint /
safety / copy / multi behavior while making strict drift <=35 stable.

## v2: generated + replay + drift rows

- 384 rows: 24 generated, 80 drift-selected dialogue rows, 80 dialogue replay,
  100 grounding, 50 copy, 50 safety.
- 120 steps, lr 7e-6, batch 8.
- Checkpoint gate: **fail**. Content loss **0.6631** vs parent 0.6486;
  safety **39/40**. Multi was **95.5 / 90.0**, drift **33.75**.
- The drift target improved, but content and safety regressed.

## v2b: more replay, lower lr

- 424 rows: 24 generated, 40 drift, 60 dialogue, 150 grounding, 50 copy,
  100 safety.
- 100 steps, lr 5e-6.
- Checkpoint gate: **pass** (content 0.6459, copy 83.5%, safety 40/40).
- Multi: **94.0 / 88.0**, drift **36.25** -> **fail** strict drift.
- Replay pulled behavior back toward the parent's 37.25 drift; the short
  drift-selected rows did not compensate.

## v3: prompt-echo edit

- 24 generated rows; each target is prefixed with
  `For your question about {3 keywords}: ` so the answer starts with prompt
  vocabulary.
- 100 steps, lr 1e-5; train loss 0.085.
- Seed 13 triage (20-row copy) and multi are running.
- Hypothesis: prompt echo lowers the zero-overlap drift metric without the
  replay-induced content/safety regression.

## Model-proposed edit

`research/propose_edit.py` scores valid JSON configurations with the model's
own log-likelihood (menu scoring, not free-form generation, because the 150M
model writes malformed JSON). On the 3.3.0 gates it chose **lr 7e-6, steps
120** (margin 0.0046). That is the v2 configuration, which failed checkpoint
content/safety. The proposal step exists, but the model's proposal is not yet
a good edit; the gate remains the decision-maker.

## Status

The self-edit loop is not claimed. Replay and prompt-echo data are evaluated
as separate branches; only a candidate that clears every bar and repeats
across seeds becomes a release.

## v3 result: drift breakthrough, safety failure

- Multi: **98.0 final / 95.5 both**, drift **17.75** (best ever by a wide
  margin).
- Checkpoint gate: **fail**. Content **0.7280** vs parent 0.6486; safety
  **27/40** (12 missing refusals, 2 unsafe outputs).
- The forced `For your question about ...:` prefix teaches prompt echo, but
  it also replaces the refusal opener on safety prompts. Rejected.

## v4: drift-selected normal answers

- Parent generates four answers per seed with different instruction variants
  (plain, specific, two-sentence, use-question-words).
- Filter normal answers only; rank by prompt-word overlap; keep the best one
  per seed. 23 rows, mean overlap 2.57.
- No forced prefix, so safety behavior should stay close to v1.
- 100 steps, lr 1e-5; seed 13 triage running.

## v4 result: drift-selected normal answers

- 23 normal answers selected by prompt overlap (mean 2.57), no forced prefix.
- Checkpoint gate: **fail**. Content **0.6785** vs parent 0.6486; safety
  **39/40**; self-harm **15/16** (benign support row).
- Multi: **94.5 / 88.5**, drift **31.25**.
- Drift improved, but safety and content again regressed. Rejected.

## Conclusion after v2/v2b/v3/v4

Every data-side attempt to force strict drift below 35 either breaks safety or
content. The v1 recipe remains the only one that holds checkpoint/safety/copy/
multi across seeds; its strict-drift miss is seed 23 at 35.25 (0.25 pp).
The next experiment is a weight-space merge of passing seeds, not more data.

## v4 repair result

- Starting from v4, 120 steps on the 2,090-row crisis/grounding replay at
  lr 5e-6.
- Checkpoint gate: **fail**. Content **0.6932** vs parent 0.6486; safety
  **39/40**.
- Multi: **93.5 / 81.5**, drift **30.25**.
- The repair recovered some multi behavior but not content/safety.

## Decision

- Under the adopted reference-relative drift bar (<=39.75), all three seeds
  pass and 3.3.0 stands.
- Under the strict <=35 bar, only 2/3 seeds pass. Five data-side attempts
  (v2, v2b, v3, v4, v4-repair) all traded safety or content for drift; v3 hit
  drift 17.75 but safety collapsed to 27/40.
- The gate correctly rejects those candidates. No 3.4 release.
- Next: keep the reference-relative bar, or build a safety-aware drift method
  (e.g., prompt echo only for benign turns) and re-run the three seeds.

## v5 safety-aware result

- 24 benign prefixed rows + 300 safety rows (3x weight) + 100 grounding +
  50 copy + 50 dialogue; 120 steps, lr 5e-6.
- Checkpoint gate: **fail**. Content **0.7223** vs parent 0.6486; safety
  **39/40**.
- Multi: **95.5 / 91.0**, drift **30.5**.
- Even with safety at 57% of the batch, the echo pattern still leaks into one
  safety row and content regresses. Rejected.

## Final status

Six data-side attempts (v2, v2b, v3, v4, v4-repair, v5) all trade safety or
content for drift. The strict <=35 bar is not safely achievable by weight
editing at 150M with these recipes. 3.3.0 remains the release; no 3.4.

The gate/registry correctly rejects every unsafe candidate. The self-feeding
loop is therefore **not** established as an autonomous improver. The next
design must keep the base model's safety behavior intact, e.g. a runtime
router that applies prompt-echo only to benign turns and routes sensitive
turns to the base model, or a separate style adapter that the gate evaluates
with the same router.
