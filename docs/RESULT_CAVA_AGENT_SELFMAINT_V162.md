# RESULT: Cava Agent self-maintenance gate v162 - 1/1

Status 2026-12-18: v162 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint relayed through the VPS. The real fix passed. No capability
claim follows.

- Base commit: `626bce6c`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `src/atomzero/routed.py:RoutedModel.forward:find:except Exception:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v162/hidden/test_t1.py` (2 tests: a decode failure uses
  the base path, a normal prompt still routes).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over the VPS relay,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 84.6 s; model calls 2, edit steps 1, `diff_lines: 17`.
- Trace: baseline `1 failed, 1 passed`. The edit made the exception branch
  return the base model (`model = self.base; return model(ids)`) after
  printing the error, and the hidden suite reported `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to
  `src/atomzero/routed.py` with a regression test in
  `tests/test_packaged_routed.py`.
- Real-issue tally after v162: **83/140** (v161 82/139, v162 1/1).

Artifacts: `data/cava_selfmaint_v162/results/`.
