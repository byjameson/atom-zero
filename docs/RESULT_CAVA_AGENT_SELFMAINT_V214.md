# RESULT: Cava Agent self-maintenance gate v214 - 1/1 passed

Status 2026-12-20: v214 **passed 1/1** in the bounded unattended session on
the same live fresh Colab T4 endpoint exposed through a Cloudflare quick
tunnel. On the first edit the model replaced the selected limit-clamp line
with an early `if limit <= 0: return {"proposed": [], "skipped": [], "next":
""}` guard followed by `limit = max(1, min(int(limit), 10))`; hidden tests
passed with no repair. The real reference fix is applied to the product. No
capability claim follows from this single maintenance gate.

- Base commit: `6aa52237` (package commit `8a2b8841`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 4 passed,
  reference hidden 9 passed, selector resolved `(27, 27)` exact line,
  targeted `tests/test_curiosity.py` 8 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/curiosity.py:propose_from_gaps:lines:27:27` (line 27,
  `limit = max(1, min(int(limit), 10))`). Contract: `propose_from_gaps` must
  return `proposed: []` with no `queue.add`/`gaps.mark_proposed` calls for
  `limit <= 0`, while preserving positive-limit ordering/capping, `min_count`,
  and `pages` validation.
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v214/hidden/test_t1.py` (4 parametrized non-positive
  limits `[0, -1, -5, -25]` asserting empty proposed/skipped, empty queue and
  all gaps pending; mutation spy test asserting zero `queue.add` and
  `mark_proposed` calls; positive limit/count ordering control; large limit
  cap at 10 control; `min_count` filtering control; invalid `pages` control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://banners-high-upper-receptor.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 106.2 s; model calls 2, edit steps 1, `diff_lines: 13`,
  `errors: []`.
- Trace: baseline `4 passed, 5 failed`; plan; model raw 133 chars
  (`if limit <= 0: return {"proposed": [], "skipped": [], "next": ""}` then
  `limit = max(1, min(int(limit), 10))`); edit passed True and hidden tests
  reported `9 passed in 1.42s`; no repair steps.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (`limit = int(limit); limit = max(0,
  min(limit, 10))`) is applied to `src/atomzero/curiosity.py`; the 9 hidden
  tests are appended to `tests/test_curiosity.py` (**17 passed**).
- Real-issue tally after v214: **104/192** (v213 103/191, v214 1/1).

Artifacts: `data/cava_selfmaint_v214/results/`.
