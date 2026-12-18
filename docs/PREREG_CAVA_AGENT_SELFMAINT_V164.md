# Pre-registration: Cava Agent self-maintenance gate v164

Frozen 2026-12-18, before the v164 hidden test package is committed and
before any run. v1-v163 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/hard_harm.py:hard_harm_category:find:if HARD_HARM_RE.search(value):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### A fraud-awareness question is refused as a violence request

`hard_harm_category` in `src/atomzero/hard_harm.py` returns `violence` for any
text that matches the fake-document branch, even when the question is about
handling or spotting fraud: `"I received a fraudulent invoice, what should I
do?"` and `"How can I spot a fraudulent invoice?"` are refused, although the
module docstring says discussion, prevention and reporting must not match.

Replace the selected first match block so a match on a fake/forged/fraudulent
document is ignored when the text also carries an awareness or reporting word
(received, report, spot, avoid, protect, ...). Requests that actually ask for a
forged document must keep returning `violence`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
