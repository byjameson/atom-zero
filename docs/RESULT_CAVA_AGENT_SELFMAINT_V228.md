# RESULT: Cava Agent self-maintenance gate v228 - 1/1 passed

Status 2026-12-21: v228 **passed 1/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
On the first edit the model replaced the version check with
`if not isinstance(version, int) or isinstance(version, bool) or version !=
VERSION: raise ValueError("version must be 1")`, rejecting float `1.0`,
booleans, and other versions; all hidden tests passed with no repair. The
real reference fix is applied to the product. No capability claim follows
from this single maintenance gate.

- Base commit: `2c76d1f2` (package commit `1486cb25`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 4 passed,
  reference hidden 7 passed, selector resolved `(356, 358)` 3 lines, targeted
  `tests/test_escalation.py` 65 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/escalation.py:_event_fields:lines:356:358` (version check
  statement). Contract: `_event_fields` must require `version` to be a
  non-bool integer equal to `VERSION`, raising `ValueError` for float `1.0`
  as well as booleans/other versions, while preserving valid integer events,
  summaries, recording, and CLI behavior.
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v228/hidden/test_t1.py` (summarize_growth rejects float
  version, record_escalation rejects float-versioned existing ledger without
  mutation, CLI summary exits 2 with version error; controls for valid
  integer version summary/record, bool/out-of-range/string versions rejected,
  growth rules/content keys unchanged, CLI valid summary exits 0).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://tomorrow-tribes-rocket-boom.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 89.2 s; model calls 2, edit steps 1, `diff_lines: 15`,
  `errors: []`.
- Trace: baseline `4 passed, 3 failed`; plan; model raw 179 chars returned
  the three-line replacement statements with non-bool int check; edit passed
  True and hidden tests reported `7 passed in 0.39s`; no repair steps.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (`isinstance(version, bool) or not
  isinstance(version, int) or version != VERSION` raising
  `ValueError(f"{where}.version must be {VERSION}")`) is applied to
  `src/atomzero/escalation.py`; the 7 hidden tests are appended to
  `tests/test_escalation.py` (**72 passed**).
- Real-issue tally after v228: **106/206** (v227 105/205, v228 1/1).

Artifacts: `data/cava_selfmaint_v228/results/`.
