# RESULT: Cava Agent self-maintenance gate v232 - 0/1

Status 2026-12-21: v232 failed **0/1** in the bounded unattended session on
the fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. For the
`--replace-region ...:lines:143:147` selector both the first model output and
the repair round emitted 1,200 characters of repeated fenced python openers
with no replacement statements; both raised `ValueError: empty region block`,
hidden stayed at baseline 3 passed / 5 failed (`diff_lines: 0`). The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `b0ba2f5c` (package commit `ccb412e9`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 3 passed,
  reference hidden 8 passed, selector resolved `(143, 147)` 5 lines, targeted
  `tests/test_claims.py` 13 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/claims.py:link_evidence:lines:143:147` (threshold try/float/
  except/clamp block). Contract: `link_evidence` must fall back to
  `DEFAULT_MIN_COVERAGE` for non-finite `min_coverage` values (NaN/Infinity)
  while preserving valid finite threshold clamping and
  supported/weak/unsupported behavior.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v232/hidden/test_t1.py` (5 non-finite min_coverage
  values `nan`, `"nan"`, `inf`, `-inf`, `"-Infinity"` asserting default
  supported/weak status; controls for default/finite thresholds, invalid
  string/range clamping, empty and unsupported behavior).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://dressed-professional-tuning-summit.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (fresh endpoint warm).
- Wall time: task 311.0 s; model calls 3, edit steps 2, `diff_lines: 0`;
  errors `["ValueError: empty region block", "ValueError: empty region
  block"]`.
- Trace: baseline `3 passed, 5 failed`; plan; first model raw 1,200 chars of
  repeated fenced openers; edit raised `empty region block`; repair raw 1,200
  repeated fence noise; repair raised `empty region block`; final hidden
  `3 passed, 5 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`if not (threshold == threshold and
  abs(threshold) != float("inf")): threshold = DEFAULT_MIN_COVERAGE`) is
  applied to `src/atomzero/claims.py`; the 8 hidden tests are appended to
  `tests/test_claims.py` (**21 passed**).
- Real-issue tally after v232: **109/210** (v231 109/209, v232 0/1).

Artifacts: `data/cava_selfmaint_v232/results/`.
