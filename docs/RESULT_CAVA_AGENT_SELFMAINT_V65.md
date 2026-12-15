# RESULT: Cava Agent self-maintenance gate v65 - 0/1

Status 2026-12-16: v65 failed **0/1** in the VPS-relayed bounded unattended
session (v65 alone; the threshold guard stopped the session at
`below-threshold`). No capability claim follows.

- Base commit: `b989fedf`; `gate_author --verify` and `gate_loop --validate`
  both `verdict: ok` before the run.
- Selector: `find_nth:2:self._save()` resolved to the fetcher-error save in
  `ResearchQueue.run_approved` (line 292).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4 High-RAM, relayed through the
  VPS), `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Hidden test: human-authored (rollback to reloaded disk `running` state plus
  fetcher-error success/persistence path).
- Wall time: task 134.3 s, gate 139.5 s, session 150.3 s; calls 4 (plan + edit
  + two repair rounds).
- Failure mode: the model hallucinated recursive `fetcher(context, item)` calls
  and repeated an invalid control-flow region beyond the target statement;
  both repair attempts returned the same block and the hidden
  fetcher-error success test failed. Diff is preserved in
  `data/cava_selfmaint_v65/results/t1/diff.patch`.
- Cleanup command ran automatically (`[cleanup] exit=0`, `NO_TUNNEL_PORT`,
  zero `colab-tunnel-v65` authorized-keys entries) and local key files were
  removed.
- Decision: record 0/1; do not reuse this task. Human-reviewed product fix
  for the error-path save is applied with a regression test; real-issue tally
  **32/43** after v65.

Artifacts: `data/cava_selfmaint_v65/results/`.
