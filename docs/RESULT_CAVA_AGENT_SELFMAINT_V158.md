# RESULT: Cava Agent self-maintenance gate v158 - 0/1

Status 2026-12-18: v158 failed **0/1** in the bounded unattended session on a
Colab T4 endpoint exposed through a Cloudflare quick tunnel. Model failure
with two empty region blocks; the task is consumed. No capability claim
follows.

- Base commit: `b44ac33f`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/teacher_provider.py:TeacherProvider.ask:find:content = str(content or "").strip()`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v158/hidden/test_t1.py` (2 tests: content parts are
  joined, non-text content is rejected).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://doctors-chorus-hockey-chess.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 251.3 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `2 failed`. Both the edit and the repair request were
  rejected with `ValueError: empty region block`, so no region was applied and
  the hidden suite stayed at `2 failed`.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix is applied to
  `src/atomzero/teacher_provider.py` with a regression test in
  `tests/test_teacher_provider.py`.
- Real-issue tally after v158: **80/136** (v157 80/135, v158 0/1).

Artifacts: `data/cava_selfmaint_v158/results/`.
