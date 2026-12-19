# RESULT: Cava Agent self-maintenance gate v169 - 0/1

Status 2026-12-19: v169 failed **0/1** in the same bounded unattended session
on the same Colab T4 endpoint. Model failure: its edited loop kept the
`continue` after full-date matches, so the year-only pass was still skipped
and the repair returned the same block (`ValueError: edit produced no
change`). The task is consumed. No capability claim follows.

- Base commit: `d63c73cf`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/timeline.py:extract_timeline:find:for sentence in _sentences`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v169/hidden/test_t1.py` (2 tests: a year-only mention
  beside a full date is kept; the year inside a full date is not reported
  twice).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://obvious-specializing-sauce-presentations.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 149.8 s; model calls 3, edit steps 2, `diff_lines: 35`.
- Trace: baseline `1 failed, 1 passed`. The edit renamed the match variables
  but kept the early `continue`, so the hidden suite stayed at `1 failed, 1
  passed`; the repair was rejected with `ValueError: edit produced no change`.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix is applied to
  `src/atomzero/timeline.py` with regression tests in
  `tests/test_timeline.py`.
- Real-issue tally after v169: **87/147** (v168 87/146, v169 0/1).

Artifacts: `data/cava_selfmaint_v169/results/`.
