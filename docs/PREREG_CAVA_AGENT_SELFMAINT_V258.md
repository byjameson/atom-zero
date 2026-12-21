# Pre-registration: Cava Agent self-maintenance gate v258

Frozen 2026-12-21, before the v258 hidden test package is committed and
before any run. v1-v255 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `34302722` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_parse_json_keys:lines:105:121`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_single_json_key_parse_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_verifier misses single-key JSON instructions

`_parse_json_keys` scans only multi-key runs, missing single-key JSON
instructions such as "Return JSON with the key name."

`parse_check` must recognize JSON instructions that specify a single key/field
and return ("json_keys", {"keys": [...]}), while preserving multi-key parsing,
family precedence, and non-JSON prompts returning no json_keys rule.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
