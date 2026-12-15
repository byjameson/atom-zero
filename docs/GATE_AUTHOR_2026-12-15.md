# Prereg / hidden-test drafting column (2026-12-15)

This is the first slice of the missing "test authoring" loop: a model drafts a
pre-registration and a hidden test for a gate candidate, and an independent
check proves the test fails on the base commit and passes with a human-written
reference patch. It does **not** run the gate and it does **not** edit the
product.

## Flow

1. A spec describes the candidate:
   `{gate, base_commit, path, class, function, selector, issue, contract}`.
2. `research/gate_author.py --spec ... --url ...` reads the target code,
   prompts the model, and writes a review bundle:
   `prereg.md`, `hidden/test_draft.py`, `issues/task.md`, `run_gate.py`
   (with `BASE_COMMIT`) and `DRAFT.txt` (raw model output).
3. A human reviews the draft and adds `reference_patch.py`.
4. `--verify <draft>` runs `gate_loop.validate_behavior`: the hidden test must
   **fail on the base** and **pass after the reference patch**. Only then can
   the draft become a real gate package.

## Commands

```
python research/gate_author.py --spec tmp/spec_v47.json --repo . \
    --out tmp/gate_author/v47 --url https://host/generate
python research/gate_author.py --verify tmp/gate_author/v47
```

## Tests (`tests/test_gate_author.py`)

- `test_parse_draft_requires_both_blocks` and
  `test_parse_draft_rejects_files_without_tests`: the draft must contain a
  `prereg` block and a pytest file with at least one `test_` function.
- `test_author_gate_writes_review_bundle`: a fake model writes the bundle and
  the `BASE_COMMIT` line.
- `test_verify_draft_runs_base_fail_reference_pass`: a real temporary git repo
  is checked end to end (`verdict: ok`), and a missing reference patch is
  refused.

All four pass.

## Why it is not autonomy yet

- Task selection, the issue text and the reference patch are still human.
- The model's draft can be plausible but wrong; the base-fail/reference-pass
  check catches only "test is not satisfiable", not "test measures the wrong
  behaviour".
- A gate still needs a pre-registration commit before the run; the drafting
  step is upstream of that and must not bypass it.

The next step is to use the column on a real candidate (v47) and compare its
draft with the human-written test, then measure how often the draft is
accepted unchanged.

## First real use: v47 (feedback atomicity)

- Spec: `FeedbackStore.add`, selector `find:self._save()`, error-path contract.
- Draft output: `tmp/gate_author/v47/DRAFT.txt`; the model wrote a test that
  imports a nonexistent `FeedbackItem`, calls `store.add(feedback_item)` with
  the wrong signature, and constructs `FeedbackStore()` on the default repo
  path.
- Verdict: **rejected without changes**; the human test replaced it. The model
  draft is preserved as `model_draft_rejected.py`.
- The reviewed bundle (human test + prereg + reference patch) passed
  `gate_author --verify`: base fail, reference pass, `verdict: ok`.
- Draft acceptance on real candidates so far: **0/1**. The drafting column
  needs a repair loop (run the draft test, feed the failure back) before it can
  save review time.
