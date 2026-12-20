# Pre-registration: Cava Agent self-maintenance gate v223

Frozen 2026-12-21, before the v223 hidden test package is committed and
before any run. v1-v222 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `24a585ec` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/copy_router.py:detect_copy_request`
  (complete top-level function, lines 155-188).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_copy_router_pair_content_detection_t1.py` before the
  run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### copy_router.detect_copy_request scans raw bracket pair values

`detect_copy_request` checks questions/analysis/copy intent on the raw prompt,
so bracket values containing `?`, `summary`, `explain`, or `copy these pairs`
suppress or falsely trigger copy routing.

`detect_copy_request` must run question/analysis/copy-intent checks on
bracket-stripped text (`_BRACKET_RE.sub(" ", text)`), preserving rejection of
real questions/summaries, valid bracket copy requests, trailing
copy-after-pairs requests, format detection, and malformed-input handling.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
