# Pre-registration: Cava Agent self-maintenance gate v285

Frozen 2026-12-22, before the v285 hidden test package is committed and before
any run. v1-v282 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-25 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ccea9bc7`.
- Selector: `--replace-region src/atomzero/citation_gate.py:CitationGate.__init__:lines:116:121`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_citation_gate_init_explicit_calibration_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### citation_gate.CitationGate.__init__ leaks OverflowError on huge explicit calibration integers

An explicit calibration object with a JSON-derived huge integer threshold (e.g. `10**400`) makes `_normalize_calibration`'s `float(value)` raise `OverflowError`, but `__init__` catches only `(ValueError, TypeError)`, crashing gate construction instead of falling back to env calibration/default profile.

`CitationGate.__init__` must catch `OverflowError` when normalizing explicit calibration data and fall back to the env calibration/default profile exactly like other invalid explicit shapes, remaining usable for probability/filter calls, while preserving valid explicit custom calibration, env precedence and existing fallback/label behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
