# RESULT: Cava Agent self-maintenance gate v177 - 0/1

Status 2026-12-19: v177 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
edit did not pass the hidden suite; the real reference fix is applied to the
product. No capability claim follows.

- Base commit: `a1ac9faa`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/calibrate.py:recommend_threshold`.
- Hidden test: 2 tests in `data/cava_selfmaint_v177/hidden/test_t1.py` (the
  8/9 predicted-probability level must be considered so recall 0.2903 is
  found at precision >= 0.9; a clean separation still gives 1.0/1.0).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://weddings-aquarium-movie-beer.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 197.1 s; model calls 3, edit steps 2, `diff_lines: 14`.
- Trace: baseline `1 failed, 1 passed`. The first edit added exact predicted
  probabilities but also added `math.nextafter(prob, math.inf)` generators
  inside `candidates.update(...)` while iterating over `candidates`, raising
  `RuntimeError: Set changed size during iteration`. The repair round returned
  an identical function body and was rejected by the no-op guard; the hidden
  suite then reported `0 passed, 2 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (add exact predicted probabilities to the
  candidate set with no `nextafter` values) is applied to
  `src/atomzero/calibrate.py` with two regression tests in
  `tests/test_calibrate.py` (11 passed).
- Real-issue tally after v177: **90/155** (v176 90/154, v177 0/1).

Artifacts: `data/cava_selfmaint_v177/results/`.
