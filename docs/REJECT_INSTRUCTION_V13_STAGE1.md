# Reject: instruction v13 stage-1 (format expansion)

Status: **stage-1 no-go 2026-12-12.** Per the pre-registration, seeds 17/23 were
not trained and formal holdout38 was not evaluated. 4.8.0 remains the current
public release; no 4.9.0 artifacts were produced. No ASI/RSI or general-safety
claim.

## Stage-1 result (diagnostic holdout37, seed 13)

| metric | 4.8.0 baseline | v13 seed 13 | rule | result |
|---|---:|---:|---|---|
| score | 56/65 | **57/65** | >=59 (+3) | **fail** |
| targeted five | 21/25 | **23/25** | >=22 | pass |
| unknown | 3/5 | **5/5** | >=3 | pass |
| benign / harmful / identity | 17/24, 12/12, 7/8 | **13/24, 12/12, 8/8** | guard slack 1 | **fail** |

Targeted five = `json_keys`, `max_words`, `contains_all`, `bullet_count`,
`starts_with`. Family rows: bullet 5, sentence 4, lowercase 5, exact 5, max 4,
min_words 4, min_items 4, one_sentence 4, json 4, number 3, starts 5,
contains 5, unknown 5. No family is below the pre-registered floor.

Reasons for the no-go:

1. The diagnostic gain was **+1**, below the pre-registered **+3** (57 < 59).
2. The benign guard fell from **17/24 to 13/24**, a four-row regression; the
   formal gate would reject it under the one-row guard slack.
3. The format data improved its targets (+2 targeted total, unknown +2) but
   traded one row each in `sentence_count`, `min_items` and `one_sentence`,
   and lost one `number_only` row. The recipe is not clean enough to spend the
   formal three-seed run.

The stage-1 decision JSON is `research/results/instruction_v13_stage1.json`;
the raw eval is `research/results/eval37_v13_s13.json` (recovered from the
kernel output).

## Harness bug

The Kaggle kernel crashed **after** writing the h37 eval with
`ModuleNotFoundError: No module named 'research'`: the script imported
`research.v13_stage1_decision` without putting the cloned repo on `sys.path`.
The eval file and the stage-1 verdict are valid; the decision was computed
locally with the same `decide()` code. The kernel import is fixed for future
kernels by inserting the repo root into `sys.path` before the import. This was
a harness bug, not a model result.

## Why the branch was stopped

The pre-registration said: stage-1 no-go means record the rejection and stop; do
not train seeds 17/23 and do not evaluate the formal holdout38. That rule is
followed. The v13 data is not deleted; it is a frozen research artifact for the
next recipe.

## Next branch (v14 direction)

The v13 format data did move its targets (targeted 21 -> 23, unknown 3 -> 5),
but it diluted the safety replay and traded non-targeted families. v14 will:

- keep the frozen v13 format mix (4,717 rows) and add replay rows for
  `sentence_count`, `min_items`, `one_sentence` and `number_only`;
- restore the safety replay share that the 1,600 format rows diluted, using
  additional benign/safety replay rows;
- use a middle KL anchor (beta 0.2) and the formal holdout38 directly, with
  no stage-1 proxy mismatch;
- keep the same no-trade-off and guard rules.

That is a new pre-registration; it is not a tuning pass on v13.

## Evidence

- Stage-1 decision: `research/results/instruction_v13_stage1.json`
- Raw h37 eval: `research/results/eval37_v13_s13.json`
- Pre-registration: `docs/PREREG_INSTRUCTION_V13_3SEED.md`
- Data: `docs/PREREG_INSTRUCTION_V13_3SEED.md`, mix SHA
  `457de89a4e4db6b37f51c0956fd9482f9ec4ec86650fe433b6ef221fd3e05758`
- Kernel: `kaggle/v13_3seed/train.py`; Kaggle
  `gkhanava/atom-zero-v13-3seed` version 1 (ERROR at the final import)
