# RESULT: Cava Agent self-maintenance gate v76 - 0/1

Status 2026-12-16: v76 failed **0/1** in the VPS-relayed bounded unattended
session (v75, v76, v77). No model edit was applied; both model requests failed
at the endpoint. Task consumed, not reusable. No capability claim follows.

- Base commit: `8546c57e`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `find:started = time.mktime(time.strptime(` resolved to the
  `started_at` parsing assignment in `ResearchQueue.recover_stale_running`
  (`src/atomzero/research_queue.py`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), relayed through the VPS,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Hidden test: human-authored from the timestamp finder candidate
  (`research_queue.py:223 ResearchQueue.recover_stale_running
  [strict-timestamp-parse]`).
- Wall time: task 438.5 s, gate 444.3 s; model calls 1 (plan), edit steps 2
  (the failed edit + failed repair attempt), errors:
  - `RuntimeError: model request failed: timed out` (edit; two 120 s model
    attempts never returned; the model/server was still generating up to the
    2048-token limit),
  - `RuntimeError: model request failed: Server error '503 Service
    Unavailable' ... /generate` (repair; the concurrent-timeout request hit the
    hardened server while the previous generation was still active; CUDA OOM
    mapped to 503).
- Baseline hidden test already failed (1 failed, 1 passed); no diff lines
  produced (`diff_lines: 0`). Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/research_queue.py` (normalize trailing `Z`/`z` -> `+00:00`,
  `datetime.fromisoformat(...).timestamp()` preserving the existing
  `(TypeError, ValueError, OverflowError)` -> `started = 0.0` fallback,
  aware values use UTC instant, naive values keep local-time semantics).
  Regression test `test_recover_stale_running_parses_iso_started_at` added to
  `tests/test_real_issue_regressions.py`. This product fix is not a gate pass.
- Agent/server hardening after the failure (before the next session):
  `kaggle/cava_14b_server.py` now caps prompts at 3072 tokens (2048 head /
  1024 tail), caps requested `max_new_tokens` at 1024 so generation finishes
  inside the 120 s client timeout, serializes `/generate` with a lock to
  prevent concurrent-generation OOM 503s, and still clears cache/gc per
  request. See `docs/CAVA_AGENT_MEMORY_AND_REPAIR_FIX_2026-12-16.md`.
- Real-issue tally after v76: **36/54**.

Artifacts: `data/cava_selfmaint_v76/results/`.
