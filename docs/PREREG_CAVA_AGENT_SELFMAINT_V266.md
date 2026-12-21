# Pre-registration: Cava Agent self-maintenance gate v266

Frozen 2026-12-22, before the v266 hidden test package is committed and before
any run. v1-v264 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `9b66358d`.
- Selector: `--replace-region src/atomzero/lora.py:merge_adapter_state_dicts:lines:940:949`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_lora_merge_rank_integer_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### lora.merge_adapter_state_dicts coercively accepts invalid ranks

`merge_adapter_state_dicts` calls `int(rank)`, truncating floats, accepting
strings and leaking OverflowError.

Validate rank as an integer before loading adapters, rejecting bool/strings/
non-integral/non-finite floats with AdapterMergeError, preserving valid ranks,
None, bounds, mode and empty-adapter checks.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
