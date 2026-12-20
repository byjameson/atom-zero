# RESULT: Cava Agent self-maintenance gate v204 - 0/1

Status 2026-12-20: v204 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
and repair returned fence-only empty blocks rejected with
`ValueError: empty region block` (`diff_lines: 0`). The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `ae2d377a` (package commit `6219ff69`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 23 failed / 4 passed,
  reference hidden 27 passed, selector span `(219,222)`, targeted
  `tests/test_calibrate.py` 51 passed).
- Selector: `--replace-region
  src/atomzero/calibrate.py:recommend_threshold:lines:219:222` (complete
  score/label/mapping statements; contract: reject non-numeric, boolean,
  non-finite and out-of-range `target_precision`/`min_recall` with
  `ValueError` including via `calibrate_file`/CLI; accept valid numeric or
  numeric-string bounds in 0..1; preserve recommendation behavior, mapping
  validation, length/empty errors).
- Hidden tests: 27 collected tests in
  `data/cava_selfmaint_v204/hidden/test_t1.py` (11 invalid target_precision
  cases; 11 invalid min_recall cases; default-mapping invalid cases; numeric
  string bounds accepted; valid bounds/clean separation controls; invalid
  input/mapping controls; CLI invalid target precision).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://jill-marine-rolls-hamilton.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 295.7 s; model calls 3, edit steps 2, `diff_lines: 0`,
  errors `[ValueError: empty region block, ValueError: empty region block]`.
- Trace: baseline `4 passed, 23 failed`; plan; model returned empty fenced
  blocks, edit failed with `ValueError: empty region block`; repair model
  returned another empty fence block and repair failed identically; final
  hidden report stayed `4 passed / 23 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (validate/convert target_precision and
  min_recall: reject bool, non-numeric, non-finite, out-of-range with
  ValueError) is applied to `src/atomzero/calibrate.py`; the hidden tests are
  added to `tests/test_calibrate.py` (78 passed).
- Real-issue tally after v204: **98/182** (v203 98/181, v204 0/1).

Post-gate test note: appended v204 hidden tests use `V204_SCORES`/
`V204_LABELS`/`V204_MAPPING` names to avoid module-global collision with
earlier appended calibrate tests; `tests/test_calibrate.py`: **78 passed**.

Artifacts: `data/cava_selfmaint_v204/results/`.
