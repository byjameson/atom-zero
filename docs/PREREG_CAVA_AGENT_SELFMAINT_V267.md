# Pre-registration: Cava Agent self-maintenance gate v267

Frozen 2026-12-22, before the v267 hidden test package is committed and before
any run. v1-v264 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `9b66358d`.
- Selector: `--replace-region src/atomzero/drift.py:compare_profiles:lines:158:169`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_drift_huge_int_metric_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### drift.compare_profiles leaks OverflowError on huge integers

float() conversions of huge integers leak raw OverflowError and CLI crash.

`compare_profiles` and `main` CLI must convert unrepresentable huge integer
metric/policy/threshold values into ValueError/CLI input error code 2,
preserving normal comparisons, alerts, huge sample counts and nan/inf checks.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
