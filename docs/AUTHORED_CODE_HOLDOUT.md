# Authored code holdout (24 tasks)

A new execution-based code set that does not reuse HumanEval or MBPP. It is
small, but it is independent of every training slice and gives a second check
on whether a HumanEval +1 transfers.

## Composition

| kind | tasks | what the model sees |
|---|---:|---|
| implement | 8 | stub with a docstring and `NotImplementedError` |
| repair | 16 | buggy function plus failing pytest tests |

Every task is checked by the holdout validator:

```text
24/24 canonical solution passes pytest
24/24 starter/buggy version fails pytest
```

Files:

- `research/authored_code_holdout.py` — task definitions;
- `research/eval_authored_code.py` — model runner;
- `tests/test_authored_code_holdout.py` — validator tests.

## Results

| model | implement | repair | total |
|---|---:|---:|---:|
| beta-2.0 KL parent | 3/8 | 8/16 | **11/24** |
| update6 candidate | 3/8 | 8/16 | **11/24** |

```json
{"parent": 11, "update6": 11, "delta": 0,
 "transfer_gate": {"requires": "update6 > parent", "passed": false}}
```

The two models fail the **same 13 tasks** (`count_vowels`, `mean`, `median`,
`dedupe`, `word_freq`, `parse_kv`, `days_in_month`, `run_length_encode`,
`run_length_decode`, `slugify`, `top_k`, `validate_email`,
`normalize_scores`). The update6 +1 on HumanEval 50–99 does not transfer to this
authored set.

## Interpretation

- This is consistent with the second-seed result: the HumanEval +1 looks like
  seed variance around the parent, not a robust capability change.
- The set is only 24 tasks; it cannot prove the absence of a small effect.
  It does show there is no visible transfer on an independent execution set.
- Report: `research/results/authored_code_delta.json`.

## Repair-focused objective (positive signal)

A second objective used the legacy `repair_sft` data: 1,417 real repair rows.
Six rows whose function name matched one of the 24 holdout tasks were removed,
leaving 1,411 rows (1,384 usable at sequence length 512). Training started from
the beta-2.0 parent, 60 steps, KL beta 2.0, rank 32, lr 3e-6.

| model | implement | repair | total |
|---|---:|---:|---:|
| beta-2.0 parent | 3/8 | 8/16 | 11/24 |
| repair objective | **5/8** | 8/16 | **13/24** |

```json
{"parent": 11, "repair_objective": 13, "delta": 2,
 "gate": {"requires": "repair objective > parent", "passed": true}}
```

The adapter gains `count_vowels` and `top_k`; it keeps all previous passes and
does not lose a repair task. The contamination audit found no exact holdout
function name, test line or starter in the filtered training data — only the
generic `raise NotImplementedError` line. Semantic overlap with other MBPP
tasks cannot be excluded, so this is a positive transfer signal, not a clean
causal proof.

The standard gates (HumanEval 50–99, MBPP 11–40, clean MBPP 41–99) were
**not** run for this adapter. It is not promoted. Report:
`research/results/authored_code_repair_delta.json`.

### Full gate result (rejected)

The adapter was then run through the same full gate as update6:

| slice | beta-2.0 parent | repair objective |
|---|---:|---:|
| HumanEval 50–99 | 27/50 | **25/50** |
| MBPP 11–40 (standard) | 12/30 | **11/30** |
| MBPP 41-99 (corrected) | 29/57 | **29/57** |

```json
{"gate": {"passed": false}, "verdict": "rejected"}
```

The repair objective gains +2 on the 24 authored tasks but loses 2 HumanEval
tasks and 1 standard-retention task. It is **rejected**; the authored gain does
not survive the full gate. The repair training tasks are MBPP 101–974, so the
MBPP 11-99 slices are not directly contaminated by repair training;
the raw 41-99 slice has two audited v2 leaks, so the corrected score is 29/57 (raw 30/59). Report:
`research/results/repair_objective_full_gate.json`.
