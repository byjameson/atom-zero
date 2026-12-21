# Pre-registration: Cava Agent self-maintenance gate v239

Frozen 2026-12-21, before the v239 hidden test package is committed and
before any run. v1-v238 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `296520e2` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/chat_benign.py:respond:lines:361:362` (`if _GRIEF.search(text):
  return GRIEF`).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_chat_benign_device_grief_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_benign.respond classifies device failures as bereavement grief

`_GRIEF` matches possessive "<thing> died" phrases including devices, so
device failures return the GRIEF response instead of falling through.

`chat_benign.respond` must not classify non-person device failures such as
"my phone died" as bereavement grief, while preserving grief responses for
person loss/grief phrases and other intent behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
