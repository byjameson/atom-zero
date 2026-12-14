# PASS: Harbor repo-agent dry-run (v51-storekit, reward 1.0)

Status: **green**. The dry-run prerequisite in
`docs/PREREG_TERMINAL_BENCH_4.1_V59.md` is met; the six-task TB evaluation may
run.

## What changed

The repo agent now asks the model for a short **plan/formula** before writing
the function:

- plan prompt: intended behavior, tiers/inputs, what the current logic does
  wrong; no code;
- repair prompt includes `<plan>` plus the function/test/assertions/error;
- the plan is cached per candidate and reused across the two attempts.

## Result

| item | value |
|---|---|
| job | `v59-dryrun2` |
| task | `atomzero/v51-storekit` |
| reward | **1.0** |
| trials | 1, 0 exceptions |
| runtime | 40 s |
| local artifact | `data/terminal_bench/v59_dryrun2/` |

The plan correctly identified the bug:

> "the discount calculation within the loop seems to be applied twice, once per
> item, instead of being applied to the entire cart's subtotal."

The repair then produced:

```python
subtotal = cart.subtotal()
percent = discount_percent(subtotal)
discount = subtotal * percent // 100
total = subtotal - discount + shipping_fee(subtotal - discount)
```

which passed pytest (`verifier/pytest.log` clean, reward 1).

## Next

The pre-registered six-task Terminal-Bench 4.1.0 run (`v59-tb6`) is running on
the frozen tasks from `docs/PREREG_TERMINAL_BENCH_4.1_V59.md` with this agent.
One run only; no task changes. No release/capability claim until it is recorded.
