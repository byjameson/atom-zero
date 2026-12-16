# Pre-registration: Cava Agent self-maintenance gate v123

Frozen 2026-12-16, before the v123 hidden test package is committed and
before any run. v1-v122 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/answerability.py:AnswerabilityGate.evaluate:find:"applied": self.enabled,`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### AnswerabilityGate refuses even when it is disabled

`AnswerabilityGate.evaluate` in `src/atomzero/answerability.py` computes
`refused` as `self.mode == "enforce" and probability < self.threshold`
regardless of whether the gate is actually enabled. The constructor sets
`enabled=False` and returns early when the mode is `off`, when no profile is
configured, or when the profile fails to load; `probability()` then returns
0.0. With `mode="enforce"` and no profile, `evaluate()` therefore reports
`applied: false` but `refused: true` with reason `below_threshold`, and the
caller may refuse an answer based on a gate that never ran.

Replace the selected `return { ... }` statement so that a disabled gate
reports `applied=False`, `refused=False` and the gate's own reason
(`disabled`, `no_profile`, `invalid_profile: ...`), while an enabled gate
keeps the existing `below_threshold` / `above_threshold` reason and the
enforce-mode refusal rule. Keep the returned keys and rounding unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
