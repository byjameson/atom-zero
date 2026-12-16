# RESULT: Cava Agent self-maintenance gate v117 - 0/1

Status 2026-12-16: v117 failed **0/1** in the VPS-relayed bounded unattended
session (v117-v119; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `aae26e03`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/web_research.py:fetch_url:find:if len(raw) > MAX_BYTES:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v117/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 270.2 s, gate 276.3 s; model calls 3 (plan + edit + repair),
  edit steps 2; both edits rejected by the region guard with
  `ValueError: collateral change: preserved region token missing: MAX_BYTES,
  ValueError, raw`, `diff_lines: 0`.
- Failure mode: the model rewrote the selected size-check region without
  keeping the preserved tokens (`MAX_BYTES`, `ValueError`, `raw`), so the
  collateral-change guard refused to apply the edit; the repair repeated the
  same shape and nothing landed. The redirect re-check was never added by the
  model.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix (`_check_public(final,
  allow_private)` after the response is read) applied to
  `src/atomzero/web_research.py` and regression test
  `test_web_research_fetch_url_rechecks_redirect_target` added to
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Real-issue tally after v117: **61/95** (v116 61/94, v117 0/1).

Artifacts: `data/cava_selfmaint_v117/results/`.
