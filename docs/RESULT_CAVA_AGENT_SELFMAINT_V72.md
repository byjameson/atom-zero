# RESULT: Cava Agent self-maintenance gate v72 - 0/1

Status 2026-12-16: v72 failed **0/1** in the VPS-relayed bounded unattended
session (v72, v73, v74, v75, v76, v77; after v72 failed the threshold guard
stopped the session at `below-threshold`, pass_rate 0.0, so v73-v77 were not
executed and their packages remain validated/unconsumed). No capability claim
follows.

- Base commit: `b5df6d74`; `gate_author --verify` and `gate_loop --validate`
  reported `verdict: ok` before the run (validation was re-run after repairing
  the v72/v73/v75 runner selector quoting and adding the compile check to
  `research/gate_loop.py`; see `docs/GATE_LOOP_COMPILE_CHECK_2026-12-16.md`).
- Selector: `find:if event["at"] > last_at:` resolved to the comparison block
  in `summarize_growth` in `src/atomzero/escalation.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4, relayed through the VPS),
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Hidden test: human-authored from the timestamp finder candidate.
- Wall time: task 118.8 s, gate 124.6 s; model calls 3 (plan + edit + one
  repair round), edit steps 2, errors
  `["ValueError: region block must contain statements, not a full function/class"]`
  twice.
- Failure mode: the model returned a double-fenced block containing a new
  top-level helper definition `def _format_timestamp(ts: str) -> str:` plus the
  replacement comparison statements (and a prose prefix before the fences).
  The region validator rejects any top-level `def`/`class` in a replacement
  statement block, so no edit was applied (`diff.patch` is empty). The repair
  round echoed the identical response and failed the same validation. Baseline
  and final test output were the same (1 passed, 2 failed): offset timestamps
  still compared lexically and `last_at` was not normalized to UTC `Z`.
- Decision: record 0/1; do not reuse this task. Human review confirmed the
  defect; the reference fix (`_format_timestamp(event["at"])` comparison with
  `ValueError` fallback) was applied to `src/atomzero/escalation.py` with
  regression test `test_summarize_growth_orders_event_timestamps_by_instant` in
  `tests/test_real_issue_regressions.py`. This human-reviewed product fix is
  not a gate pass.
- Agent hardening after the failure (applies to subsequent gates): region
  prompts now auto-include module-level helper functions named in the issue,
  contract, selector or region (`referenced_module_helpers`); `REGION_SYSTEM`
  explicitly forbids defining helper functions; the repair prompt adds a
  targeted hint when the prior block was rejected as a full function/class.
  See `docs/CAVA_AGENT_HELPER_CONTEXT_FIX_2026-12-16.md`.
- Cleanup command ran at session end (`[cleanup] exit=0`, `NO_TUNNEL_PORT`,
  zero `colab-tunnel-v72` authorized-keys entries). The Colab T4 runtime was
  kept warm; the session-scoped local key file `tmp/colab_tunnel_key_v72b` was
  retained only to restart the relay for the next bounded session and will be
  removed at final teardown.
- Real-issue tally after v72: **35/50**.

Artifacts: `data/cava_selfmaint_v72/results/`.
