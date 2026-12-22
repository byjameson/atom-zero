# RESULT: Cava Agent self-maintenance gate v283 - 0/1 FAIL (endpoint outage)

Status 2026-12-22: v283 **failed 0/1** on the live Colab T4 endpoint when the
Colab browser tab/quick tunnel went away during the run. Preflight succeeded,
the plan step succeeded, but the first model request got HTTP 502 Bad Gateway
from the quick tunnel and the repair request got HTTP 530; the Colab tab was
gone and no edit was produced. The task is consumed and recorded honestly as
0/1 FAIL; the real reference fix is applied to the product. No capability claim
follows.

- Base commit: `ccea9bc7` (package commit `1d45029c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed / 4 passed,
  reference hidden 11 passed, selector resolved `(138, 143)` 6 lines,
  targeted answerability tests 46 passed).
- Selector: `--replace-region
  src/atomzero/answerability.py:extract_features:lines:138:143` (`scores`
  collection loop). Contract: `extract_features` must treat non-finite rerank
  scores (NaN, +inf, -inf, numeric "nan" strings) as 0.0 like other invalid
  scores so every returned feature is finite and `AnswerabilityGate.probability`
  /`evaluate` produce the same decision as a zero score instead of clamping NaN
  to maximum confidence 1.0, while preserving valid finite scores and existing
  fallback behavior.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v283/hidden/test_t1.py` (7 failing defect tests + 4
  controls).
- Endpoint: `https://laugh-states-medium-seeking.trycloudflare.com/generate`
  (Colab T4 Qwen2.5-Coder-14B-Instruct, `ATOMZERO_MODEL_TIMEOUT=120`),
  preflight `OK`.
- Wall time: task 124.5 s; wall 140.0 s; model calls 1, edit steps 2,
  `diff_lines: 0`, errors `[502 Bad Gateway, 530 <none>]`.
- Trace: baseline `7 failed, 4 passed`; plan; edit request failed with HTTP 502
  Bad Gateway from the quick tunnel; repair request failed with HTTP 530; final
  hidden stayed `7 failed, 4 passed`. The unattended session then could not
  preflight v284 (HTTP 530, no `summary.json` written; v284 not consumed) and
  aborted.
- Decision: record **0/1 FAIL** (infrastructure/endpoint outage; no model edit
  was evaluated); task consumed; no task reuse.
- Product fix: the reference fix (convert score with `(TypeError, ValueError,
  OverflowError)` guard and replace non-finite values with 0.0 via
  `math.isfinite`) applied to `src/atomzero/answerability.py`; hidden tests
  placed in NEW separate file `tests/test_answerability_nonfinite_scores.py`;
  targeted `tests/test_answerability.py
  tests/test_answerability_calibration.py tests/test_answerability_gate.py
  tests/test_answerability_policy.py tests/test_answerability_nonfinite_scores.py`
  **57 passed** (11 hidden).
- Real-issue tally after v283: **123/261** (v282 123/260, v283 0/1 fail).

Artifacts: `data/cava_selfmaint_v283/results/`.
