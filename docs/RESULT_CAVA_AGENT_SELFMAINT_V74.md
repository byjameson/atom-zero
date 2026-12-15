# RESULT: Cava Agent self-maintenance gate v74 - 0/1

Status 2026-12-16: v74 failed **0/1** in the VPS-relayed bounded unattended
session (v74, v75, v76, v77; after v74 failed the threshold guard stopped the
session at `below-threshold`, pass_rate 0.0, so v75-v77 were not executed and
their packages remain validated/unconsumed). No capability claim follows.

- Base commit: `b5df6d74`; `gate_author --verify` and `gate_loop --validate`
  reported `verdict: ok` before the run.
- Selector: `find:scored.sort(key=lambda row:` resolved to the sort key
  statement in `rank_tasks` in `src/atomzero/priority.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4, fresh server with
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`), relayed through the VPS,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`. No endpoint error/OOM occurred.
- Hidden test: human-authored from the timestamp finder candidate.
- Wall time: task 100.4 s, gate 105.7 s; model calls 3 (plan + edit + one
  repair round), edit steps 2, errors `["ValueError: edit produced no change"]`.
- Failure mode: the model's first region edit applied successfully (17-line
  diff) and our new `lines:137:143` repair re-anchor selected the updated
  region for the repair round, but the edit imported `from dateutil import
  parser` and called `parser.isoparse(row.get("valid_from") or
  "1970-01-01T00:00:00Z")` without catching invalid timestamps. The hidden
  invalid-timestamp test (`valid_from="not-a-date"`) raised
  `ValueError: invalid literal for int() with base 10: b'not-'`; 2 of 3 hidden
  tests passed. The repair returned an identical replacement block, so the
  region no-op guard raised `ValueError: edit produced no change`.
- Decision: record 0/1; do not reuse this task. Human review confirmed the
  defect; the reference fix (`_valid_from_sort_key` helper using
  `datetime.fromisoformat` + UTC normalization + invalid/missing `(0, 0.0)`
  fallback, and tuple sort key) was applied to `src/atomzero/priority.py` with
  regression test `test_rank_tasks_valid_from_sort_key_uses_utc_instant` in
  `tests/test_real_issue_regressions.py`. This human-reviewed product fix is
  not a gate pass.
- Agent hardening after the failure (before the next session): the exact
  contract now says to use only existing module imports or the Python standard
  library (no third-party imports unless the issue requires them), and a repair
  hint is added whenever a previous edit applied but tests still fail, telling
  the model to read the failing assertion/exception and return a different
  body.
- Cleanup command ran at session end (`[cleanup] exit=0`, `NO_TUNNEL_PORT`,
  zero `colab-tunnel-v72` authorized-keys entries). The Colab T4 runtime was
  kept warm; the session-scoped local key file `tmp/colab_tunnel_key_v72b`
  remains only for restarting the relay and will be removed at final teardown.
- Real-issue tally after v74: **35/52**.

Artifacts: `data/cava_selfmaint_v74/results/`.
