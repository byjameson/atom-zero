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

## Repair loop (added after v47)

The first real draft (v47) was rejected because its test did not even import.
`--refine` now runs the draft test in a throwaway worktree at the candidate's
base commit and feeds the pytest output back to the model for up to two rounds:

- `classify_draft_run` maps a pytest run to `passes-on-base` (bad),
  `base-fail` (the test can catch the bug), `invalid` (collection/import error)
  or `no-tests`.
- `check_draft` creates `tmp/gate_author/check/<gate>` as a detached worktree,
  copies the draft into `tests/test_gatecheck_draft.py`, runs pytest with `-B`
  and removes the worktree.
- `refine_draft` stops as soon as the test reaches `base-fail`; otherwise it
  asks the model to fix the file (one `python` block) and retries.

Tests: `tests/test_gate_author.py` now has 7 tests, including the classifier
matrix and two end-to-end fake-model runs (one repaired in a round, one rejected
after two rounds).

## Second measurement: v48 (research queue atomicity)

`ResearchQueue.add` has the same phantom-item shape as v47. The spec is
`tmp/spec_v48.json`; the run is launched with `--refine`. The acceptance result
(status, rounds) is recorded with the v48 gate bundle.

Outcome: v48 (`ResearchQueue.add`) reached `base-fail` on **round 0** (no
repair needed) and was accepted with human edits (tmp_path isolation, string
topics). Cumulative: **1/2 accepted with edits, 0/2 unchanged**. The remaining
gap is prompt quality (isolated storage, correct method signatures), not the
repair loop.

## Batch measurement (v49-v51) and hardening

With the tightened prompt, three candidates were drafted in one session:

| candidate | outcome | rounds |
|---|---|---|
| v49 weekly delete | repair block had no `test_` function (parse error aborted) | 1 |
| v50 weekly keep | model read timeout | 0 |
| v51 feedback reject | invalid after two repair rounds | 2 |

Raw acceptance: **0/3**. Cumulative: **1/5 accepted with edits, 0/5
unchanged**.

Two robustness gaps were fixed afterwards:

- a malformed repair block no longer aborts the candidate; the loop records the
  round and tries again within the two-round budget;
- a model timeout is recorded as `model-error` instead of raising.

The prompt now includes a concrete `tmp_path` + `monkeypatch` sketch. v49 was
re-run once with these changes.

## Cumulative acceptance (after the prompt tightening)

Six draft attempts: **2/6 reach base-fail, 2/6 accepted with human edits, 0/6
accepted unchanged** (v48 queue, v49 delete). The batch of three (v49-v51)
produced 0/3 and drove the robustness fixes above; the v49 retry with the
stricter prompt then reached base-fail on round 0.

## Scale measurement (v50-v54)

With the tightened prompt, five fresh candidates were drafted in one session:
**4/5 reached base-fail on round 0** (v50 keep, v52 feedback reject, v53
research approve, v54 feedback approve); v51 prune hit a model read timeout.
Cumulative: **6/11 attempts reach base-fail; 2 invalid; 2 timeouts; 0 accepted
unchanged** (every accepted draft still needs a human review pass). v50 is the
first package executed through `research/unattended_loop.py`.

## Next scale batch (v55-v57)

Three more atomicity candidates were drafted over the VPS-relayed Colab T4
endpoint (`tmp/specs_v55_v57.json`):

| candidate | outcome | rounds |
|---|---|---:|
| v55 `WeeklyReportArchive.prune` | model read timeout (retried once with the same timeout; not packaged) | 0 |
| v56 `ResearchQueue.reject` | accepted unchanged (base-fail on round 0) | 0 |
| v57 `KnowledgeGapStore.mark_proposed` | accepted unchanged (base-fail on round 0) | 0 |

Cumulative drafting-column result: **8/14 attempts reach base-fail; 2 invalid;
3 timeouts; 0 accepted unchanged**. v56 ran through the unattended loop and
passed 1/1; v57 ran in the same session and failed 0/1 because the model
snapshotted state after the mutation and did not call `_reload()`.

The finder branch for this defect class (unguarded `self._save()` after state
mutation) is tracked in `docs/ATOMICITY_FINDER_2026-12-15.md`.

## Atomicity-finder batch (v58-v63)

Six fresh candidates were selected from the atomicity finder
(`tmp/specs_v58_v63.json`) and drafted over a fresh VPS-relayed Colab T4
endpoint:

| candidate | outcome | rounds |
|---|---|---:|
| v58 `KnowledgeGapStore.add` | accepted (base-fail round 0); hidden test expanded by human review | 0 |
| v59 `KnowledgeGapStore._resolve` | accepted (base-fail round 0); hidden test expanded | 0 |
| v60 `KnowledgeGapStore.dismiss` | accepted (base-fail round 0); hidden test expanded | 0 |
| v61 `ResearchQueue.recover_stale_running` | classifier said base-fail round 0, **human review rejected** (missing `json`/`time` imports -> NameError, not an assertion failure) | 0 |
| v62 `WeeklyReportArchive.prune` | model read timeout; retried once, timeout again | 0 |
| v63 `WeeklyReportArchive.repair` | accepted (base-fail round 0); hidden test expanded | 0 |

Automated drafting tally for this batch: **5/6 base-fail on round 0** (1 of
those misclassified by the classifier), **1/6 timeout**. After human review:
**4 usable drafts, 1 rejected as invalid, 1 timeout**. The classifier was
hardened afterwards to classify uncaught `NameError`/`AttributeError`/
`TypeError`/`KeyError`/`IndexError`/`UnboundLocalError` failures as `invalid`
(`research/gate_author.py`, test updated to 10 passed).

Cumulative raw drafting-column tally: **13/20 base-fail, 2 invalid, 5 timeouts;
0 accepted unchanged** (every usable draft still needs human expansion).

## v64 single candidate

`ResearchQueue.run_approved` (selection save) was drafted over the same
Colab T4 / VPS relay path:

- round 0: `passes-on-base` (the draft reloaded before asserting, masking the
  in-memory divergence);
- round 1 repair: changed the assertion to `queue.items != before_items`,
  which made the test base-fail but asserts the **buggy** behavior and would
  reject a correct rollback fix;
- human review rejected the draft as invalid; the hidden test was
  human-authored and base-fail/reference-pass verified before prereg commit
  `9f35d1a5`.

Cumulative raw drafting-column tally after v64: **14/21 base-fail, 2 invalid,
5 timeouts; 0 accepted unchanged**; human usability in this batch remains the
real gate.

## Selector extension (v65-v66)

`research/cava_function_agent.py` now supports `find_last:<text>` and
`find_nth:<n>:<text>` (`find_nth` indexes the shortest matching statements by
line, 1-based; 42 region/guard/agent tests passed). This made the remaining two
`_save()` sites in `ResearchQueue.run_approved` targetable for v65/v66. Both
hidden tests were human-authored (no model draft recorded for these two
packages).
