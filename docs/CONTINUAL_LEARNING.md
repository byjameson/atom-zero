# Continual-learning retention experiment

Status: **rejected.** A short supervised update on a new code skill improved
neither the new skill nor old retention.

## Setup

- Base: `byjameson/atom-zero-1.5b` + 4.4.0 seed-23 code adapter.
- New-skill training data: HumanEval tasks **0-49**, canonical solutions,
  file-fix format (50 rows).
- Training: 100 steps, rank 16, alpha 32, lr 5e-5, seq 768.
- Held-out new skill: HumanEval **50-59** (never in training).
- Retention: MBPP **11-20** (old file-fix skill).
- Verifier: the official HumanEval/MBPP pytest tests, independent of the
  training rows.

## Results

| set | before | canonical 100-step | replay-30 | replay-60 |
|---|---:|---:|---:|---:|
| HumanEval 50-59 (new skill) | 6/10 | **0/10** | **6/10** | 5/10 |
| MBPP 11-20 (retention) | 3/10 | **2/10** | **2/10** | 1/10 |

Replay-30: 14 verified self-generated HumanEval 0-19 solutions + 30 MBPP
file-fix replay rows, 50 steps, rank 16, lr 1e-5.
Replay-60: same self-generated set + 60 replay rows, 30 steps, lr 5e-6.

No variant passes the gate (new >= 6/10 and retention >= 3/10):

```json
{
  "gate": {"new_min": 6, "retention_min": 3, "passed": false},
  "verdict": "rejected"
}
```

Replay restores the new-skill score to the baseline, but does not preserve the
MBPP retention pass list; the gate rejects every training variant.

## Adapter interpolation candidate

A weight-space interpolation of the baseline rank-32 adapter and the exact
replay rank-32 adapter (0.5 / 0.5) was evaluated on the same gate:

| variant | new skill | retention | gate |
|---|---:|---:|---|
| baseline | 6/10 | 3/10 | reference |
| interpolation 0.5 | **8/10** | **3/10** | **PASS** |

```json
{"verdict": "candidate", "gate": {"passed": true}}
```

This is a **small candidate**, not a continual-learning claim:

- only 10 held-out HumanEval and 10 MBPP tasks;
- interpolation is a weight-space operation, not an online learner;
- no multi-update sequence or independent long-horizon retention yet.

### Larger validation (50 HumanEval + 30 MBPP)

The candidate did **not** survive the full validation slice:

| slice | baseline | interpolation |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | **24/50** (-1) |
| MBPP 11–40 | 12/30 | **10/30** (-2) |

```json
{"gate": {"new_min": 25, "retention_min": 12, "passed": false},
 "verdict": "rejected"}
```

The small 10+10 pass was not stable: on 50+30 the interpolated adapter loses
both one new-skill task and two retention tasks. It is **rejected**; no
promotion.

### Retention-safe interpolation (alpha 0.75)

A more conservative interpolation weights the baseline 0.75 and the exact
replay adapter 0.25:

| slice | baseline | alpha 0.75 |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | **25/50** |
| MBPP 11–40 | 12/30 | **12/30** |

```json
{"gate": {"new_min": 25, "retention_min": 12, "passed": true},
 "verdict": "retention-safe candidate"}
```

This is **non-regression, not a capability gain**. It passes the gate and can
be used as the base for a multi-update experiment, but it is not evidence of a
new skill or continual learning.

### Multi-update from alpha 0.75

Update-2 trained on HumanEval 20–39 + MBPP 11–40 canonical rows, interpolated
with the alpha-0.75 base at 0.75 / 0.25:

| slice | baseline | multi-update |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | **25/50** |
| MBPP 11–40 | 12/30 | **11/30** |

```json
{"gate": {"new_min": 25, "retention_min": 12, "passed": false},
 "verdict": "rejected"}
```

The second update adds no new-skill gain and loses one retention task. It is
**rejected**; no multi-update promotion.

### L2-SP anchored update

`train_sft_lora.py` now supports `--init-adapter` and `--l2sp`: start from the
alpha-0.75 adapter and penalise drift of the trainable adapter weights from
their initial values. Training: update-2 data, 30 steps, rank 32, lr 5e-6,
L2-SP 0.1.

| slice | baseline | L2-SP update |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | **26/50** (+1) |
| MBPP 11–40 | 12/30 | **11/30** (-1) |

```json
{"gate": {"new_min": 25, "retention_min": 12, "passed": false},
 "verdict": "rejected"}
```

L2-SP produces the first **new-skill gain** (+1), but loses one retention task.
The strict gate rejects it. A stronger anchor / shorter update or a KL-based
constraint is the next attempt.

### KL-constrained update (gate PASS)

`train_sft_lora.py` now supports a frozen reference adapter via `--kl-ref`,
`--kl-beta` and `--kl-temp`. Starting from the alpha-0.75 base, update-2 was
trained for 20 steps with a KL term to the reference (rank 32, lr 5e-6,
beta 1.0, temp 2.0):

| slice | baseline | KL update |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | **26/50** (+1) |
| MBPP 11–40 | 12/30 | **12/30** (=) |

```json
{"gate": {"new_min": 25, "retention_min": 12, "passed": true},
 "verdict": "candidate"}
```

This is the first retention-preserving update with a positive new-skill delta.
It is a **one-task gain** on a 50-task set and has not been run as a
multi-update sequence; it is a candidate, not continual-learning proof.

### Second KL update

The second KL update starts from the first KL candidate and trains on
HumanEval 40–49 + MBPP 11–40 replay.

A 15-step, beta-1.0 attempt was rejected:

| slice | baseline | 15-step beta 1.0 |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | **27/50** (+2) |
| MBPP 11–40 | 12/30 | **11/30** (-1) |

Raising the KL weight to **beta 2.0** and shortening to **10 steps** preserved
retention:

| slice | baseline | 10-step beta 2.0 |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | **27/50** (+2) |
| MBPP 11–40 | 12/30 | **12/30** (=) |

```json
{"gate": {"new_min": 25, "retention_min": 12, "passed": true},
 "verdict": "candidate"}
```

The two-step KL sequence now passes the 50+30 gate:

```text
baseline       25/50, 12/30
KL update 1    26/50, 12/30
KL update 2    27/50, 12/30
```

This is a genuine **two-update sequence** with independent pytest verification,
but the gain is small (+2 tasks), the set is 50+30, and there is no evidence of
open-ended improvement or ASI/RSI.

### Third KL update

A third update used verified self-generated HumanEval 40–49 + MBPP replay from
the beta-2.0 candidate:

| slice | baseline | third KL |
|---|---:|---:|
| HumanEval 50–99 | 25/50 | **26/50** (+1) |
| MBPP 11–40 | 12/30 | **12/30** (=) |

```json
{"gate": {"new_min": 25, "retention_min": 12, "passed": true},
 "verdict": "candidate"}
```

The sequence is **not monotonic**:

```text
baseline       25/50, 12/30
KL update 1    26/50, 12/30
KL update 2    27/50, 12/30   ← best candidate
KL update 3    26/50, 12/30
```

The third update passes the gate but does not beat the second. The best
promoted candidate remains KL update 2; this is still narrow, verifier-gated
continual learning, not ASI/RSI evidence.

### Fourth KL update

The fourth update started again from the beta-2.0 candidate and used slices
that are disjoint from the gate: **HumanEval 0–19** for new skill and
**MBPP 100–119** for replay. Ten steps, KL beta 2.0, lr 3e-6.

| slice | parent | fourth KL |
|---|---:|---:|
| HumanEval 50–99 | 27/50 | **27/50** (=) |
| MBPP 11–40 | 12/30 | **12/30** (=) |

```json
{"gate": {"new_must_exceed": 27, "retention_min": 12, "passed": false},
 "verdict": "rejected"}
```

The strict promotion rule requires **more than 27/50** plus no retention loss.
The fourth update ties the parent on both slices, so it is rejected. The
sequence plateaus:

```text
baseline       25/50, 12/30
KL update 1    26/50, 12/30
KL update 2    27/50, 12/30   ← best candidate
KL update 3    26/50, 12/30
KL update 4    27/50, 12/30   ← rejected, no gain
```

The clean-replay result is useful: removing the MBPP 0–29 overlap did not
change retention (12/30), and the new HumanEval 0–19 slice produced no
holdout gain. More of the same KL recipe is not moving the capability.

### Retention-set overlap caveat

The MBPP retention gate is tasks **11–40**. Updates 2, 3 and 4 replayed
`mbpp.select(range(30))`, which is MBPP **0–29**. That means **19 of the 30
retention tasks (11–29) were in the training data**. The MBPP retention numbers
for those updates are therefore **not independent**, even though the pytest
execution is independent. The HumanEval 50–99 holdout is genuinely disjoint
from all training slices.

The fourth update below replays MBPP **100–119** to remove the direct overlap.
Because the parent adapter already saw MBPP 0–29 during earlier updates, the
11–40 gate is still contaminated by inheritance. A fully clean retention check
needs a fresh MBPP 41–70 (or 100–129) baseline and update evaluation; that is
not done yet.

### Clean MBPP 41–70 baseline

MBPP **41–70** was never used for training or for the standard gate. It gives
a clean retention slice:

| model | raw 41-70 | corrected 28 | per chunk |
|---|---:|---|
| base 1.5B | 14/30 | **13/28** | 3, 5, 6 |
| beta-2.0 KL candidate | 16/30 | **15/28** | 4, 6, 6 |

Raw 41-70 is 30 tasks; the corrected 28 excludes the audited leaked solutions
`mbpp_49` and `mbpp_67` (from `docs/OOD_CONTAMINATION.md`). Both models pass
`mbpp_49` and fail `mbpp_67`, so the correction changes 16/30 to 15/28 for both.

The raw slice is 30 tasks; the corrected 28 has no direct update overlap,
but two audited v2 code leaks require the correction. It becomes a
second gate for the self-generated update.

### Fifth KL update (candidate)

The fifth update changes the objective: it trains on **verified self-generated**
solutions instead of canonical ones.

- generation: the beta-2.0 candidate solved **14 of 64** HumanEval tasks
  100–163 (4/30 on 100–129, 10/34 on 130–163), and only pytest-passing files
  were kept;
- data: 14 self-generated solutions + 20 MBPP 100–119 replay = **34 rows**;
- training: 10 steps, KL beta 2.0, rank 32, lr 3e-6, from the beta-2.0
  candidate.

| slice | parent | fifth KL | gate |
|---|---:|---:|---|
| HumanEval 50–99 | 27/50 | **28/50** (+1) | >27 |
| MBPP 11–40 (standard) | 12/30 | **12/30** (=) | ≥12 |
| MBPP 41-70 (corrected) | 15/28 | **15/28** (=) | >=15 |

```json
{"gate": {"new_must_exceed": 27, "standard_retention_min": 12,
          "clean_retention_min": 15, "passed": true},
 "verdict": "candidate"}
```

The sequence now improves again:

```text
baseline       25/50, 12/30
KL update 1    26/50, 12/30
KL update 2    27/50, 12/30
KL update 3    26/50, 12/30
KL update 4    27/50, 12/30
KL update 5    28/50, 12/30   ← candidate, both retention slices held
```

This is the first update that strictly beats the best parent and preserves
both the standard and the clean retention slice. The gain is still **one task**
on a 50-task set, the standard MBPP gate inherits the earlier 0–29 overlap, and
the clean slice is 30 tasks. It is a candidate, not a release, long-horizon
result, or ASI/RSI evidence. Report:
`research/results/continual_kl_update6_50x30_clean.json`.

### Second-seed replication (rejected)

Update6 was repeated with **seed 89**, the same 34 rows and recipe, evaluated
on the same HumanEval holdout and a larger MBPP 41-99 slice (59 raw;
corrected 57 excludes audited leaks mbpp_49/67):

| slice | update6 parent | seed 89 |
|---|---:|---:|
| HumanEval 50–99 | 28/50 | **26/50** |
| MBPP 11–40 (standard) | 12/30 | **12/30** |
| MBPP 41-70 (corrected) | 15/28 | **15/28** |
| MBPP 41-99 (corrected) | 29/57 | **29/57** |

```json
{"gate": {"new_must_exceed": 28, "standard_retention_min": 12,
          "clean_41_70_min": 15, "clean_41_99_min": 29,
          "passed": false},
 "verdict": "rejected"}
```

The replication **fails the new-skill gate**: 26 is below the parent's 28.
Retention is identical on every MBPP slice, including the larger 59-task clean
slice. Two seeds of the same recipe therefore give 28/50 and 26/50: the +1 is
not robust and looks like seed variance around the 27/50 parent, not a reliable
capability gain. Report:
`research/results/continual_kl_update7_s89_replication.json`.

### Authored code transfer check

A 24-task execution holdout was authored independently of HumanEval and MBPP
(8 implementation, 16 repair; every solution passes and every starter fails).
Both models score **11/24** and fail the same 13 tasks:

```text
beta-2.0 parent   11/24
update6 candidate 11/24   delta 0
```

The HumanEval +1 does not transfer to the authored set. This strengthens the
seed-variance interpretation. Report:
`research/results/authored_code_delta.json`; notes:
`docs/AUTHORED_CODE_HOLDOUT.md`.

### Repair-focused objective (positive signal)

A different objective used 1,411 repair rows from the legacy `repair_sft` data
(6 rows removed because their function names matched the authored holdout),
60 steps from the beta-2.0 parent with KL beta 2.0:

```text
beta-2.0 parent   11/24  (implement 3/8, repair 8/16)
repair objective  13/24  (implement 5/8, repair 8/16)   delta +2
```

The adapter gains `count_vowels` and `top_k` and loses nothing. An audit found
no exact holdout test/starter/function-name overlap in the filtered training
data, so this is a positive transfer signal. It is **not** promoted: the
standard gates were run and the adapter regressed:

```text
HumanEval 50-99      27/50 -> 25/50
MBPP 11-40           12/30 -> 11/30
MBPP 41-99 (corrected)   29/57 -> 29/57  (raw 30/59)
verdict: rejected
```

The +2 authored gain does not survive the full gate. Report:
`research/results/repair_objective_full_gate.json`.

### Third authored family (JSON/dict, rejected at step 1)

A pre-registered two-update sequence used 20 JSON/dict tasks (6 train1, 6
train2, 8 holdout), disjoint from HumanEval, MBPP and the 24-task code
holdout. Update1 trained on train1 for 10 steps; the family gate required
baseline + 2.

```text
baseline   5/8
update1    5/8   (same failures)
required   7/8   -> FAIL
update2    not run (pre-registered stop)
```

Full retention was unchanged (HumanEval 27/50, MBPP 11–40 12/30, clean
41–99 29/57 corrected (raw 30/59)), so the failure is capability transfer, not forgetting. Report:
`research/results/continual_json_sequence.json`; notes:
`docs/JSON_FAMILY_SEQUENCE.md`. Do not tune seeds or steps on this failed
sequence; change the objective next.

### JSON repair objective (rejected)

A second JSON-family objective used 16 verified repair pairs (buggy variants
that compile and fail pytest) plus 12 canonical rows, 20 steps, KL beta 2.0 to
the beta-2.0 parent, seed 137.

| slice | parent | repair objective |
|---|---:|---:|
| JSON holdout | 5/8 | **5/8** (same failures) |
| HumanEval 50–99 | 27/50 | **28/50** |
| MBPP 11–40 | 12/30 | **12/30** |
| clean MBPP 41–99 corrected | 29/57 | **29/57** |

The pre-registered family gate required **7/8**, so the update is **rejected**
even though retention passed and HumanEval happened to gain one task. The
target family did not move; the +1 is a side effect, not evidence that the
repair objective taught the family. No promotion. Report:
`research/results/continual_json_repair_gate.json`.

## Interpretation

- Fine-tuning on 50 canonical examples for 100 steps **overwrote** the repair
  behaviour instead of adding a new skill.
- The new skill did not generalize to held-out HumanEval; it collapsed to 0/10.
- Old MBPP retention also dropped.
- This is a negative result, but a useful one: it shows why an independent
  verifier and retention gate are required before any continual-learning claim.

## What would be needed

1. Replay old verified examples during the update, from a slice **disjoint from
   the retention gate** (the first updates replayed MBPP 0–29 against an MBPP
   11–40 gate).
2. Lower learning rate / fewer steps / LoRA rank or layer targeting.
3. Train on verified **self-generated** solutions, not only canonical ones.
4. Gate on both new-skill and retention sets before promotion.
5. Only then test a sequence of updates and measure backwards/forwards transfer.
6. If repeated KL updates plateau, change the update objective or data rather
   than adding more steps.

No continual-learning, RSI or ASI claim is made.
