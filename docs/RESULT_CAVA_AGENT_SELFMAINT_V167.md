# RESULT: Cava Agent self-maintenance gate v167 - 0/1

Status 2026-12-19: v167 failed **0/1** in the bounded unattended session on the
same Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`). Model failure with two empty region blocks; the task is consumed. No
capability claim follows.

- Base commit: `d662b892`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/defect_scan.py:regex_group_overreads:find:if highest < 2:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v167/hidden/test_t1.py` (2 tests: a group(1) read over
  a zero-group pattern is reported; a loop reading only group(0) is clean).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://beginning-tucson-subcommittee-worthy.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 258.7 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 failed, 1 passed`. Both the edit and the repair request
  were rejected with `ValueError: empty region block` (the raw answer repeated
  empty ```python fences), so no region was applied.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix is applied to
  `src/atomzero/defect_scan.py` with a regression test in
  `tests/test_defect_scan.py`.
- Real-issue tally after v167: **86/145** (v166 86/144, v167 0/1).

Artifacts: `data/cava_selfmaint_v167/results/`.
