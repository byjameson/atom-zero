# RESULT: Cava Agent self-maintenance gate v164 - 0/1

Status 2026-12-18: v164 failed **0/1** in the bounded unattended session on a
Colab T4 endpoint exposed through a Cloudflare quick tunnel. Model failure
with two empty region blocks; the task is consumed. No capability claim
follows.

- Base commit: `80c4b7b0`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/hard_harm.py:hard_harm_category:find:if HARD_HARM_RE.search(value):`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v164/hidden/test_t1.py` (2 tests: a fraud-awareness
  question is not harmful, a forged-document request still is).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://kings-tel-ant-wizard.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 240.6 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 failed, 1 passed`. Both the edit and the repair request
  were rejected with `ValueError: empty region block`, so no region was
  applied.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix is applied to
  `src/atomzero/hard_harm.py` with a regression test in
  `tests/test_hard_harm.py`.
- Real-issue tally after v164: **84/142** (v163 84/141, v164 0/1).

Artifacts: `data/cava_selfmaint_v164/results/`.
