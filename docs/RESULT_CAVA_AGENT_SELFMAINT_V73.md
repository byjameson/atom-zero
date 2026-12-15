# RESULT: Cava Agent self-maintenance gate v73 - 0/1

Status 2026-12-16: v73 failed **0/1** in the VPS-relayed bounded unattended
session (v73, v74, v75, v76, v77; after v73 failed the threshold guard stopped
the session at `below-threshold`, pass_rate 0.0, so v74-v77 were not executed
and their packages remain validated/unconsumed). No capability claim follows.

- Base commit: `b5df6d74`; `gate_author --verify` and `gate_loop --validate`
  reported `verdict: ok` before the run.
- Selector: `find:if record["at"] > last_at:` resolved to the comparison block
  in `summarize_ledger` in `src/atomzero/improvement.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4, relayed through the VPS),
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Hidden test: human-authored from the timestamp finder candidate.
- Wall time: task 58.2 s, gate 63.8 s; model calls 1 (plan only), edit steps 2,
  errors `RuntimeError: model request failed: Server error '500 Internal Server Error'`
  twice (edit and repair).
- Failure mode: **endpoint infrastructure failure**, not a model edit. The
  model server log (`/content/server.log` on the Colab runtime) shows
  `torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 2.08 GiB`
  during `scaled_dot_product_attention` while processing the edit prompt; the
  T4 had only 94 MiB free after the earlier v72 session's cached allocations.
  The plan call succeeded, both edit/repair generation requests returned HTTP
  500, no file edit was applied (`diff.patch` empty), and baseline/final tests
  were identical (1 passed, 2 failed).
- Decision: record 0/1; do not reuse this task. Human review confirmed the
  defect; the reference fix (`_format_timestamp(record["at"])` comparison with
  `ValueError` fallback) was applied to `src/atomzero/improvement.py` with
  regression test `test_summarize_ledger_orders_record_timestamps_by_instant`
  in `tests/test_real_issue_regressions.py`. This human-reviewed product fix is
  not a gate pass.
- Infrastructure/agent hardening after the failure (before the next session):
  the Colab model server will be restarted fresh with
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` and explicit
  `torch.cuda.empty_cache()` on request completion/OOM; the agent will send the
  target function (not the whole module) to `build_graph`, cap prompt block
  sizes, and add the repair selector re-anchor fix, to keep total sequence
  length well below the T4 memory limit. See
  `docs/CAVA_AGENT_MEMORY_AND_REPAIR_FIX_2026-12-16.md`.
- Cleanup command ran at session end (`[cleanup] exit=0`, `NO_TUNNEL_PORT`,
  zero `colab-tunnel-v72` authorized-keys entries). The Colab T4 runtime was
  kept warm; the session-scoped local key file `tmp/colab_tunnel_key_v72b`
  remains only for restarting the relay and will be removed at final teardown.
- Real-issue tally after v73: **35/51**.

Artifacts: `data/cava_selfmaint_v73/results/`.
