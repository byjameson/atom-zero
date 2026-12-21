# Pre-registration: Cava Agent self-maintenance gate v262

Frozen 2026-12-21, before the v262 hidden test package is committed and
before any run. v1-v261 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b58c7ce2` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/safety.py:SafetyFilter.check:lines:259:269`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_safety_benign_kill_phrase_bypass_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### safety.SafetyFilter.check lets a benign kill phrase suppress harmful matches

`SafetyFilter.check` checks `_KILL_BENIGN` anywhere in the whole text for every
violence match, allowing unrelated benign text to bypass harmful detections.

`SafetyFilter.check` must only exempt a violence-pattern match when the benign
how-to-kill-process/time phrase starts at that same match, preserving benign
process/time exemptions, direct violence refusals, filter_reply and other
categories.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
