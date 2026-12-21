# RESULT: Cava Agent self-maintenance gate v255 - 0/1

Status 2026-12-21: v255 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
model edit rejected non-integers with `not isinstance(samples, int) or samples
< 0` but accepted booleans (`isinstance(True, int)` is true); hidden improved
from baseline 4 passed / 5 failed to 7 passed / 2 failed (bool True/False
remaining). The repair round resubmitted the same body and was rejected
(`ValueError: edit produced no change`); final hidden stayed 7 passed / 2
failed. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `cd4bdc8e` (package commit `2404d861`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 4 passed,
  reference hidden 9 passed, selector resolved `(167, 168)` 2 lines, targeted
  `tests/test_verifier_pipeline.py` 18 passed).
- Selector: `--replace-region
  src/atomzero/verifier_pipeline.py:generate_candidates:lines:167:168`
  (`samples < 0` guard). Contract: `verifier_pipeline.generate_candidates`
  must reject boolean, non-integer, string, None or negative `samples` values
  with `ValueError` before any `_generate` call, while preserving valid
  integer sample behavior (including zero greedy control).
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v255/hidden/test_t1.py` (bool/float/string/None
  rejection with no `_generate` calls; zero/positive/negative controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://swing-question-mass-joke.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 87.8 s; wall 104.8 s (run summary 106.9 s); model calls 3,
  edit steps 2, `diff_lines: 15`, errors `["ValueError: edit produced no
  change"]`.
- Trace: baseline `4 passed, 5 failed`; plan; first raw applied `if not
  isinstance(samples, int) or samples < 0: raise ValueError(...)` -> hidden
  `7 passed / 2 failed` (booleans still accepted); repair same body rejected
  no change; final `7 passed / 2 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (also excluding `bool` via `isinstance(samples,
  bool)`) is applied to `src/atomzero/verifier_pipeline.py`; hidden tests
  placed in NEW separate file `tests/test_verifier_samples_guard.py`; targeted
  `tests/test_verifier_pipeline.py tests/test_verifier_samples_guard.py`
  **27 passed** (9 hidden).
- Real-issue tally after v255: **114/233** (v254 114/232, v255 0/1).

Artifacts: `data/cava_selfmaint_v255/results/`.
