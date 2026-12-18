# RESULT: Cava Agent self-maintenance gate v165 - 1/1

Status 2026-12-18: v165 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The real fix
passed. No capability claim follows.

- Base commit: `167e31ba`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/drift.py:_count:find:return int(value) if value.is_integer() else value`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v165/hidden/test_t1.py` (2 tests: a fractional count is
  unknown, an integer count still reports the sample-size drop).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://efficiently-movement-weblogs-printer.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 66.5 s; model calls 2, edit steps 1, `diff_lines: 13`.
- Trace: baseline `1 failed, 1 passed`. The edit returns `None` for a
  non-integral float, and the hidden suite reported `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to `src/atomzero/drift.py` with a
  regression test in `tests/test_drift.py`.
- Real-issue tally after v165: **85/143** (v164 84/142, v165 1/1).

Artifacts: `data/cava_selfmaint_v165/results/`.
