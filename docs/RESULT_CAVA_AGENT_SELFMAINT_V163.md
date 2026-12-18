# RESULT: Cava Agent self-maintenance gate v163 - 1/1

Status 2026-12-18: v163 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint relayed through the VPS. The real fix passed. No capability
claim follows.

- Base commit: `047ff24f`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/rerank.py:score_candidate:find:refusal = bool(REFUSAL.search(`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v163/hidden/test_t1.py` (2 tests: an idiom is not a
  refusal, a real refusal is still detected).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over the VPS relay,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 70.8 s; model calls 2, edit steps 1, `diff_lines: 14`.
- Trace: baseline `1 failed, 1 passed`. The edit clears the refusal flag for
  the believe/wait/stop/even idioms, and the hidden suite reported
  `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to `src/atomzero/rerank.py` with a
  regression test in `tests/test_rerank.py`.
- Real-issue tally after v163: **84/141** (v162 83/140, v163 1/1).

Artifacts: `data/cava_selfmaint_v163/results/`.
