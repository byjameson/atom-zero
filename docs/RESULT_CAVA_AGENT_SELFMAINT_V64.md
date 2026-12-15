# RESULT: Cava Agent self-maintenance gate v64 - 1/1

Status 2026-12-15: v64 passed **1/1** in the VPS-relayed bounded unattended
session (single-gate session completed, pass_rate 1.0). No capability,
benchmark or ASI/RSI claim follows.

- Base commit: `9f35d1a5`; `gate_author --verify` and `gate_loop --validate`
  both `verdict: ok` before the run.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4, relayed through the VPS),
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Hidden test: human-authored after human review rejected the model draft
  (round 0 passed on base due to a reload before the assertion; round 1
  inverted the assertion to `queue.items != before_items`, which asserts the
  buggy behavior and would reject a correct rollback fix).
- Wall time: task 67.5 s, gate 73.3 s, session 77.7 s; model calls 2 (plan +
  one edit).
- Model edit: `try/except OSError: self._reload(); raise` around the first
  `self._save()` in `run_approved`. Human reference catches `Exception` and is
  used in the product fix.
- Product fix applied under human review; regression test
  `test_research_queue_run_approved_rolls_back_on_save_failure` in
  `tests/test_real_issue_regressions.py`.
- Targeted test run: **61 passed** (`test_real_issue_regressions.py` +
  `test_research_queue.py`).
- Cleanup command ran automatically (`[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero
  `colab-tunnel-v64` authorized-keys entries) and local key files were removed.
- Real-issue tally: **32/42**.

Artifacts: `data/cava_selfmaint_v64/results/`.
