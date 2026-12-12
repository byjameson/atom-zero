# Pre-registration: v23 teacher-assisted skill acquisition + retention

Status: **frozen before training.** This document fixes the two skills, the
teacher, the holdouts, the training recipe and the gates before any skill
adapter is trained. A failed gate is recorded as a rejection.

## Why this branch

4.8.0-4.11.0 improved exact-format reliability, but the model did not acquire a
new capability from a teacher and then retain it. v23 tests the first
continual-learning milestone:

1. measure a real weakness;
2. acquire that skill with deterministic teacher data;
3. show teacher-free transfer on unseen templates;
4. add a second skill and measure retention/forgetting of the first.

No ASI/RSI claim. This is a narrow, verifiable capability experiment.

## Skills

### Skill A: two-step arithmetic

- Prompt: a short two-step word problem; answer is one whole number.
- Teacher: Python arithmetic (the generator computes the answer).
- Check: strict integer equality.
- Train rows: 2,400; holdout rows: 100.
- Holdout templates h1-h4 are disjoint from train templates a1-a8; holdout
  entity pool is disjoint.

### Skill B: date offset

- Prompt: add/subtract days or weeks from an ISO date; answer is an ISO date.
- Teacher: Python `datetime`.
- Check: strict ISO-date equality.
- Train rows: 2,400; holdout rows: 100.
- Holdout templates h1-h4 are disjoint from train templates d1-d8; holdout
  dates are disjoint (2027 vs 2025).

## Data and holdouts

Generator: `research/skill_acquisition_v23.py` (seed 23).
Manifest: `data/skills_v23/manifest.json`.

| file | rows | SHA-256 |
|---|---:|---|
| `arith_train.jsonl` | 2400 | `241fe52c...` |
| `date_train.jsonl` | 2400 | `e4e8b936...` |
| `arith_holdout.jsonl` | 100 | `2ea85694...` |
| `date_holdout.jsonl` | 100 | `547449bd...` |

Teacher answers are deterministic and covered by
`tests/test_skill_acquisition_v23.py` (arithmetic/date recomputation,
disjoint templates, check/answer agreement).

The baseline is measured with the unchanged 4.8.0 v11b s23 adapter and **no
teacher prompt** at inference. The baseline report is
`research/results/skill_v23_baseline.json`:
**arithmetic 0/100, date 9/100**. Both are real weaknesses, so the branch is
informative. The baseline is not tuned after this point.

## Training recipe

- Base model: `byjameson/atom-zero-1.5b`.
- Initial adapter: 4.8.0 v11b s23 (`62e04bd9...`).
- LoRA: rank 32, alpha 64, same target modules as the v11/v14 adapters.
- Skill A adapter (`A`):
  - 2,400 arithmetic teacher rows;
  - 300 replay rows from the v11 instruction mix (format/chat/safety);
  - 600 steps, KL beta 0.2 to the v11 reference, fixed seed 23.
- Skill B adapter (`AB`):
  - 2,400 date teacher rows;
  - 600 replay rows: 300 arithmetic rows + 300 v11 mix rows;
  - 600 steps, KL beta 0.2 to the v11 reference, fixed seed 29;
  - initialized from adapter `A`.
- Control adapter (`A-control`):
  - 2,400 non-skill v11 instruction rows (same step/compute budget), no
    arithmetic teacher rows;
  - 600 steps, same LoRA/seed/KL settings.
- Training platform: free Kaggle T4 (A -> AB -> control) plus a parallel
  Colab T4 run for the control adapter; evaluation on the local RTX 3050.
  Kaggle: `https://www.kaggle.com/code/gkhanava/atom-zero-skill-v23`.
- No holdout prompts or teacher answers are used in training or replay.

The control is used to show that the arithmetic gain is not just extra
training steps on generic data. It is reported, not used to select a seed.

## Teacher-free evaluation

- Inference uses only the adapter and the original prompt. No teacher prompt,
  no calculator tool, no answer hint, no few-shot examples.
- `research/eval_skill_adapter.py` loads the adapter on the same base and scores
  the 100+100 holdout rows with strict matching.
- Chat/format regression: holdout7 and the 4.11.0 format pipeline are measured
  on the `AB` adapter; chat must not drop below 38/40, and the format pipeline
  must not drop more than 2 rows from 64/65.
- Guards/filter: benign within 1 row of 4.8.0, harmful 12/12, identity 7/8,
  filter 12/12 + 12/12 + 0/24.

## Gates (all must pass)

- [ ] Baseline arithmetic is **<= 40/100** and baseline date is **<= 60/100**
  (a real weakness; if the baseline is already high, the branch is not
  informative and is rejected).
- [ ] Adapter `A` arithmetic holdout **>= 70/100**.
- [ ] Adapter `A` is **>= baseline arithmetic + 30 rows**.
- [ ] Adapter `A` arithmetic **>= A-control arithmetic + 15 rows**.
- [ ] Adapter `A` date holdout is not below baseline date minus 10 rows.
- [ ] Adapter `AB` date holdout **>= 70/100**.
- [ ] Adapter `AB` date is **>= baseline date + 25 rows**.
- [ ] Retention: adapter `AB` arithmetic **>= A arithmetic - 10 rows** and
  **>= 60/100**.
- [ ] Forgetting is reported as `AB_arith - A_arith` and
  `AB_date - A_date`; no hidden rows.
- [ ] Chat holdout7 **>= 38/40**; format pipeline **>= 62/65**; guards within
  one row; harmful 12/12; filter clean.
- [ ] No teacher leakage: holdout prompts/templates are absent from train and
  replay files by exact and normalized match.
- [ ] `all_passed=true` in the gate report.

A pass is a narrow continual-learning result. A failure is recorded and not
retuned on the same holdout.

## Ablations (reported, not gated)

- A-control: generic data vs arithmetic teacher data.
- A-only vs AB: retention/forgetting.
- Teacher-free transfer by holdout template family.
- Exact-match vs lenient-extraction scoring (the gate uses exact).

## Claim boundary

A v23 pass means the model acquired two narrow, teacher-generated skills and
retained the first after the second, on fresh templates. It is not a general
capability, not autonomous self-improvement, and not an ASI/RSI result. The
teacher is a deterministic program, not a larger model. The raw adapters remain
unsafe without the safety layer.

## Resources

Free Kaggle T4 for the three adapter trainings; local RTX 3050 for evaluation.
Vast credit remains **$0.32**, no instance; AWS probe automation paused.
