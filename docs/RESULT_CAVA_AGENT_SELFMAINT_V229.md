# RESULT: Cava Agent self-maintenance gate v229 - 1/1 passed

Status 2026-12-21: v229 **passed 1/1** in the bounded unattended session on
the fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. On the
first edit the model returned the three-line replacement adding
`else: now = now.astimezone(timezone.utc)` after the naive UTC attachment,
normalizing aware non-UTC `now` before due-date comparisons; all hidden tests
passed with no repair. The real reference fix is applied to the product. No
capability claim follows from this single maintenance gate.

- Base commit: `74c63d23` (package commit `bf8d1014`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 3 passed,
  reference hidden 8 passed, selector resolved `(108, 110)` 3 lines, targeted
  `tests/test_priority.py` 12 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/priority.py:score_task:lines:108:110` (now/UTC naive check
  statements). Contract: `score_task` must normalize any aware `now` to UTC
  before due-date comparisons so the same instant produces identical
  score/reasons regardless of timezone offset, while preserving naive-as-UTC
  behavior, UTC scoring, priority/state/age rules, and `rank_tasks`
  determinism.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v229/hidden/test_t1.py` (4 parametrized aware non-UTC
  offsets `-3/-5` overdue 4.0 and `+3/+5` due 3.5 with expected reasons;
  controls for UTC and naive behavior unchanged, future/old due-date offset
  consistency, priority/state/age rules, rank_tasks same-instant order).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://category-menu-constantly-normal.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (fresh endpoint warm).
- Wall time: task 93.5 s; model calls 2, edit steps 1, `diff_lines: 13`,
  `errors: []`.
- Trace: baseline `3 passed, 5 failed`; plan; model raw 178 chars returned
  `now/if naive else astimezone(timezone.utc)` statements; edit passed True
  and hidden tests reported `8 passed in 0.36s`; no repair steps.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (`else: now = now.astimezone(timezone.utc)`)
  is applied to `src/atomzero/priority.py`; the 8 hidden tests are appended to
  `tests/test_priority.py` (**20 passed**).
- Real-issue tally after v229: **107/207** (v228 106/206, v229 1/1).

Artifacts: `data/cava_selfmaint_v229/results/`.
