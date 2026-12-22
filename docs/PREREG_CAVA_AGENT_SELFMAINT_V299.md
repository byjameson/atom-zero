# Pre-registration: Cava Agent self-maintenance gate v299

Frozen 2026-12-22, before the v299 hidden test package is committed and before
any run. v1-v297 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-30 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ab56f5df`.
- Selector: `--replace-region src/atomzero/citation_gate.py:_load_calibration:lines:87:91`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_citation_gate_env_calibration_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### citation_gate._load_calibration leaks OverflowError on huge env calibration integers

`_load_calibration` catches `(OSError, ValueError, TypeError)` around JSON read and `_normalize_calibration(data)`; a valid env calibration JSON with a huge integer threshold (e.g. 10**400) raises `OverflowError` from `float(value)` out of gate construction instead of returning `(None, "")` and falling back to default profile.

`_load_calibration` must add `OverflowError` to the invalid-calibration except tuple and return `(None, "")`, causing CitationGate to fall back to the default profile labeled `invalid:<filename>` while preserving valid/corrupt/missing/non-UTF-8 env handling and explicit calibration behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
