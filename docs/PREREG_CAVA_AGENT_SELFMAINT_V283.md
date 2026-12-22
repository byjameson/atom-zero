# Pre-registration: Cava Agent self-maintenance gate v283

Frozen 2026-12-22, before the v283 hidden test package is committed and before
any run. v1-v282 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-25 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ccea9bc7`.
- Selector: `--replace-region src/atomzero/answerability.py:extract_features:lines:138:143`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_answerability_extract_features_nonfinite_scores_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### answerability.extract_features accepts non-finite rerank scores and poisons features

`extract_features` converts `hit.get("rerank_score")` to `float` with only `(TypeError, ValueError)` handling and no finite check; `NaN`/`+/-inf` and numeric `"nan"` strings poison `top_score`/`second_score`/`score_margin` and derived statistics, and `AnswerabilityGate` clamps NaN to probability 1.0 (`refused=False`).

`extract_features` must convert rerank scores with exception/overflow guards and replace any non-finite score with 0.0 before appending, so every returned feature is finite and `AnswerabilityGate.probability`/`evaluate` produce the same decision as a zero score, while preserving valid finite scores and existing missing/invalid fallback behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
