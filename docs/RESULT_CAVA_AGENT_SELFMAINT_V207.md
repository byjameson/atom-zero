# RESULT: Cava Agent self-maintenance gate v207 - 1/1

Status 2026-12-20: v207 **passed 1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
needed two repair rounds to reject bool/int equality quirks but finally
returned a valid region replacement for `improvement.verify_ledger` strict
integer version and all hidden tests passed. Per consumed-gate protocol the
reference fix and hidden tests are applied to the product; no broader
capability claim follows.

- Base commit: `d743bf2e` (package commit `da7ecd94`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 7 passed,
  reference hidden 11 passed, selector span `(899,901)`, targeted
  `tests/test_improvement.py` 140 passed).
- Selector: `--replace-region
  src/atomzero/improvement.py:verify_ledger:lines:899:901` (complete
  statement block; contract: require real non-bool integer `version == 1`,
  rejecting float `1.0`, booleans, strings and other values, preserving
  valid records and other validation/error reporting).
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v207/hidden/test_t1.py` (verify rejects float 1.0;
  summarize rejects float 1.0; 7 parametrized non-integer/wrong versions;
  integer version 1 valid control; gate fields/other validation control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://driver-rotary-governance-acknowledge.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 130.6 s; model calls 4, edit steps 1, `diff_lines: 15`,
  errors `[]`.
- Trace: baseline `7 passed, 4 failed`; plan; first model condition
  `not isinstance(version, int) or version != 1` failed hidden; repair round
  1 added bool check but still failed 3 hidden (`8 passed / 3 failed`);
  repair round 2 returned `not isinstance(version, int) or
  isinstance(version, bool) or version != VERSION`; hidden all 11 passed.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (`isinstance(version, bool) or not
  isinstance(version, int) or version != VERSION`) is applied to
  `src/atomzero/improvement.py`; the hidden tests are added to
  `tests/test_improvement.py` (151 passed).
- Real-issue tally after v207: **100/185** (v206 99/184, v207 1/1).

Artifacts: `data/cava_selfmaint_v207/results/`.
