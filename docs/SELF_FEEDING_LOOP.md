# The self-feeding loop, after 3.4.0

## The loop as it now runs

1. **Parent:** the released routed checkpoint (`atom-zero-150m-routed-3.4.0`).
2. **Data:** new seed prompts; the base path generates answers; answers are
   filtered and prefixed with the question's key words.
3. **Proposal:** `research/propose_edit.py` scores valid configurations with
   the model's own log-likelihood and picks lr/steps.
4. **Train:** `research/finetune_copy_control.py` trains a new echo path from
   the 3.2.0 base.
5. **Route:** `research/make_router_checkpoint.py` builds a router with the
   base path plus the new echo path.
6. **Gate:** `research/gate_candidate.py` runs checkpoint, self-harm, product
   and 200-row multi/drift, then writes one row to
   `research/registry/candidates.jsonl`.
7. **Release gate:** only a `promotable` + `product_ok` candidate can be
   staged and published; a negative stays in the registry.

## Cycle 2 (3.4.0 -> next)

- New seeds: `data/self_edit_seeds_v2.jsonl` (24 prompts).
- Generated with the 3.4.0 base path; 19 clean rows kept.
- Proposed config: lr 7e-6, 120 steps (the same menu score as cycle 1).
- Echo: `checkpoints/self-edit-cycle2-echo`.
- Router: `checkpoints/routed-cycle2`.
- Gate: **promotable**. safety 40/40, self-harm 16/16, copy 90% (20-row
  triage), multi final 96.5%, both 91.0%, drift 22.0%.
- Parent 3.4.0: both 94.0%, drift 19.0%. Cycle 2 passes every bar but is
  **dominated by the parent** (lower both, higher drift). No 3.5 release.
- This is the correct loop behavior: a passing candidate is not automatically
  a promotion; it must beat the current parent, not just clear the bar.

The candidate is only a new echo path; safety/content/copy are still the base
path, so the comparison isolates benign/multi behavior.

## What is still human

- The release command is gated by the candidate registry, but a human/agent
  still runs the publish step.
- The router is heuristic.
- There is no autonomous 300M run yet.

## 300M / corpus v4 branch

See `docs/SCALING_300M.md`. The loop is model-size agnostic: the same
generate -> propose -> train -> route -> gate -> registry sequence applies
once a 300M base exists.

## Cycle 3: data accumulation

- Data: v3 (24 rows) + cycle2 (19 rows) = 43; 34 train / 9 eval.
- Config: 100 steps, lr 1e-5, seed 13.
- Gate: **promotable**. safety 40/40, self-harm 16/16, copy 90%
  (20-row), multi final 96.0%, both **93.0%**, drift **15.5%**.
- Parent 3.4.0: both **94.0%**, drift **19.0%**. Cycle 3 improves drift by
  3.5 pp but loses 1.0 pp of both. Under the rule "must not lose any gate",
  it is **not promoted**; 3.4.0 stays.
- Echo average of 3.4 and cycle 3: both 93.5%, drift 18.0%, but self-harm
  **15/16** -> rejected.

The loop is now generating, training, routing and rejecting candidates
automatically. The remaining problem is a candidate that improves drift
without losing the last 1 pp of both.
