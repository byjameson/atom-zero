# OOD contamination audit (v2 corpus)

The v2 corpus is 20k CodeFeedback Python rows + 732 MBPP file-fix rows
(IDs 101-974) + 1,417 repair rows. The MBPP rows themselves do not include
11-40 / 41-70 / 71-100, but CodeFeedback can contain MBPP solutions.

`research/audit_ood_contamination.py` compares every MBPP test prompt and
canonical solution (normalized) against all 21,849 corpus rows:

```text
corpus rows 21849
OOD-A leak_hits [(30, 0.29, True)]
OOD-B leak_hits [(49, 0.31, True), (67, 0.375, True)]
```

`leak_hits` means an exact normalized code match; the prompt Jaccard is the
middle number and stays <=0.5, so there is no prompt-level leak. Three
canonical solutions are present:

- OOD-A `mbpp_30`
- OOD-B `mbpp_49`, `mbpp_67`

## Effect on the gate

`scripts/release_440_gate.py` excludes the audited OOD-B tasks (49, 67) from
the **clean** score. Seed 17:

```text
OOD-B raw    19/30
OOD-B clean  18/28   (mbpp_49 removed; mbpp_67 was already a failure)
OOD-A         6/30
bar          10/28
```

The clean score still clears the frozen bar, so seed 17 remains one passing
seed. The leak does not explain the 10 -> 19 jump (at most one extra pass),
but the gate now reports the honest number.

## Reproduce

```powershell
python research/audit_ood_contamination.py
python scripts/release_440_gate.py --results-dir research/results --bar 10
```

## Effect on continual-learning clean slices

The two audited OOD-B leaks are **inside the 41-70 slice**: `mbpp_49` and
`mbpp_67`. Both models pass `mbpp_49` and fail `mbpp_67`.

```text
raw 41-70      16/30  -> corrected 15/28
raw 41-99      30/59  -> corrected 29/57
```

This applies symmetrically to the beta-2.0 parent, update6 and the second seed,
so the reported equal-retention/regression verdicts do not change. Reports now
carry `raw` and `corrected` fields; the gate uses the corrected slice.
