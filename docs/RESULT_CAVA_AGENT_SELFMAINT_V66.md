# RESULT: Cava Agent self-maintenance gate v66 - 1/1

Status 2026-12-16: v66 passed **1/1** in the VPS-relayed bounded unattended
session (single-gate session completed, pass_rate 1.0). No capability,
benchmark or ASI/RSI claim follows.

- Base commit: `b989fedf`; `gate_author --verify` and `gate_loop --validate`
  both `verdict: ok` before the run.
- Selector: `find_last:self._save()` resolved to the final done-path save in
  `ResearchQueue.run_approved` (line 348).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4 High-RAM, relayed through the
  VPS), `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Hidden test: human-authored after the selector extension (rollback to
  reloaded disk `running` state plus success persistence).
- Wall time: task 70.9 s, gate 76.4 s, session 97.7 s; model calls 2 (plan +
  one edit).
- Model edit: `try/except OSError: self._reload(); raise` around the final
  `self._save()`. Human reference catches `Exception` and is used in the
  product fix.
- Product fix applied under human review; regression tests
  `test_research_queue_run_approved_error_save_rolls_back` and
  `test_research_queue_run_approved_done_save_rolls_back` in
  `tests/test_real_issue_regressions.py`.
- Targeted test run: **133 passed**.
- Atomicity finder on `src/atomzero`: **no candidates** after v65/v66 fixes.
- Cleanup command ran automatically (`[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero
  `colab-tunnel-v66` authorized-keys entries) and local key files were removed.
- Real-issue tally: **33/44**.

Artifacts: `data/cava_selfmaint_v66/results/`.
