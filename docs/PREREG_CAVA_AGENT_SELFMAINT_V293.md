# Pre-registration: Cava Agent self-maintenance gate v293

Frozen 2026-12-22, before the v293 hidden test package is committed and before
any run. v1-v291 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-28 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `73465fce`.
- Selector: `--replace-region src/atomzero/adapter_candidates.py:_metric_pair:lines:320:321`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_adapter_candidates_metric_pair_object_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### adapter_candidates._metric_pair leaks AttributeError on non-object baseline/adapter

`_metric_pair` returns `comparison["baseline"]` and `comparison["adapter"]` without checking they are mappings; `evaluate_candidate` then calls `baseline.get(...)`/`adapter.get(...)` and leaks `AttributeError` for string/list/None/int values instead of returning the documented `invalid_comparison` gate result.

`_metric_pair` must raise `ValueError("comparison baseline and adapter must be objects")` unless both baseline and adapter are dicts, letting `evaluate_candidate`'s existing ValueError handler return `status="invalid"`, `ok=False`, `promotable=False`, with `invalid_comparison` reason, while preserving valid comparisons, models format and gating.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
