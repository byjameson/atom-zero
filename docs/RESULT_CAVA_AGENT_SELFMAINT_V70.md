# RESULT: Cava Agent self-maintenance gate v70 - 0/1

Status 2026-12-16: v70 failed **0/1** in the VPS-relayed bounded unattended
session (v69 passed, v70 and v71 failed; the threshold guard stopped the
session at `below-threshold`). No capability claim follows.

- Base commit: `65739dd8`; `gate_author --verify` and `gate_loop --validate`
  both `verdict: ok` before the run.
- Selector: `find:then = datetime.strptime` resolved to the strict strptime
  assignment in `_age_days` in `src/atomzero/priority.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4, relayed through the VPS),
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Hidden test: human-authored from the timestamp finder candidate.
- Wall time: task 92.8 s, gate 99.7 s; model calls 4 (plan + edit + two
  repair rounds), edit steps 1, errors none in JSON (test failures).
- Failure mode: the model hallucinated `task["valid_from"]` instead of the
  existing local `raw`; the first edit raised `NameError: name 'task' is not
  defined`, and both repair rounds returned the identical block (the region
  prompt had shown only the try block, without the `raw = ...` definition;
  the preserve check only guarded the whole function). Diff is preserved in
  `data/cava_selfmaint_v70/results/t1/diff.patch`.
- Decision: record 0/1; do not reuse this task. Human review confirmed the
  defect (strict strptime rejects trailing Z, offsets and fractional
  seconds); the reference fix was applied to the product with regression test
  `test_score_task_valid_from_accepts_iso_z_offset_fractional` in
  `tests/test_real_issue_regressions.py`. This human-reviewed product fix is
  not a gate pass.
- Cleanup command ran at session end (`[cleanup] exit=0`, `NO_TUNNEL_PORT`,
  zero `colab-tunnel-v68b` authorized-keys entries) and local key files were
  removed; the Colab T4 runtime was kept warm.
- Real-issue tally after v70: **35/48**.

Artifacts: `data/cava_selfmaint_v70/results/`.
