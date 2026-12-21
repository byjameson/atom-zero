# RESULT: Cava Agent self-maintenance gate v248 - 0/1

Status 2026-12-21: v248 failed **0/1** in the bounded unattended session on the
live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both
the first edit and the repair returned the original region block wrapped in
repeated fence noise (`ValueError: edit produced no change` twice); baseline
and final hidden stayed at 3 passed / 7 failed with `diff_lines: 0`. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `8ac6d485` (package commit `3360f347`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed / 3 passed,
  reference hidden 10 passed, selector resolved `(95, 99)` 5 lines, targeted
  `tests/test_transformer_causal.py` 2 passed).
- Selector: `--replace-region src/atomzero/transformer.py:generate:lines:95:99`
  (device/model.eval/token id lookups block). Contract: `generate` must reject
  boolean, non-numeric, non-finite or non-positive `repetition_penalty` with
  `ValueError` before generation, while preserving valid penalty outputs,
  sampling controls, `banned_ids` and stop behavior.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v248/hidden/test_t1.py`
  (7 invalid-penalty cases rejected with ValueError; controls for valid
  float/int penalties, sampling controls + banned_ids, end-token stop).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://yen-miss-leg-helps.trycloudflare.com`, `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 301.9 s; wall 317.5 s; model calls 3, edit steps 2,
  `diff_lines: 0`; errors `["ValueError: edit produced no change",
  "ValueError: edit produced no change"]`.
- Trace: baseline `3 passed, 7 failed`; plan; first raw repeated the original
  5-line block with trailing repeated fence markers and was rejected as
  no-change; repair same body rejected no-change; final hidden `3 passed,
  7 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (validate `repetition_penalty` is a non-bool
  finite numeric > 0, raising `ValueError` before `dev = ...`) is applied to
  `src/atomzero/transformer.py`; hidden tests placed in NEW separate file
  `tests/test_transformer_generate_penalty.py`; targeted
  `tests/test_transformer_causal.py
  tests/test_transformer_generate_penalty.py` **12 passed** (10 hidden).
- Real-issue tally after v248: **111/226** (v247 111/225, v248 0/1).

Artifacts: `data/cava_selfmaint_v248/results/`.
