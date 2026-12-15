# Harness maintenance: bounded extra repair round (2026-12-15)

This is human-reviewed harness maintenance prompted by the v38 blocker, not a
model gate result. The real-issue tally is unchanged.

## Problem (v38)

`research/cava_function_agent.py` ran `max_repairs` repair rounds, and a round
that applied an edit but left the test suite red consumed the whole budget. In
v38 the single repair call produced a shallow edit that applied cleanly and
still failed, so the run ended without another chance:

```
model -> edit rejected (preserve: startswith, value)
repair_model -> edit applied -> tests still failed
(no further repair round because max_repairs=1 was spent)
```

## Change

- New helper `repair_round_budget(max_repairs, round_index, last_applied)`:
  `max_repairs` rounds are always allowed; **one extra round** is allowed when
  the last round applied at least one edit (no guard rejection) and the tests
  still failed. `max_repairs=0` still means no repairs.
- The repair loop in `main` now uses that helper and tracks
  `last_applied` per round.

## Tests (`tests/test_repair_loop.py`)

- `test_repair_round_budget_allows_one_extra_round` pins the bounds
  (`1,0=True`, `1,1=True`, `1,2=False`, `1,1,applied=False=False`,
  `0,0=False`).
- `test_extra_repair_round_after_applied_but_failing_repair` runs `main` with
  a fake model and fake test runner: one applied-but-failing repair followed
  by a correct extra round. It asserts exit 0, four model calls and the final
  correct body. Before the change the same test saw three calls and exit 1.

Targeted suites: `tests/test_repair_loop.py`, `tests/test_guards.py`,
`tests/test_region_edit.py`, `tests/test_task_graph.py` → **33 passed**.

## Scope notes

- This change only affects repair scheduling; guards, region semantics and
  prompts are untouched.
- It is not a capability claim. The next real-issue gate (v39) exercises it.
