# Pre-registration: Cava Agent self-maintenance gate v275

Frozen 2026-12-22, before the v275 hidden test package is committed and before
any run. v1-v273 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `52a245a6`.
- Selector: `--replace-region src/atomzero/lora.py:normalize_adapter_weights:lines:775:776`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_lora_normalize_adapter_weights_count_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### lora.normalize_adapter_weights coercively mishandles invalid count

count <= 0 accepts bool True and leaks TypeError for non-int values.

`normalize_adapter_weights` must reject bool/non-int/non-finite/non-positive count with AdapterMergeError before arithmetic, preserving valid weight normalization and existing errors.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
