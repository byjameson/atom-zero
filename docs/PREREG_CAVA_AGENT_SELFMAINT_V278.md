# Pre-registration: Cava Agent self-maintenance gate v278

Frozen 2026-12-22, before the v278 hidden test package is committed and before
any run. v1-v276 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `4c6ab6ac`.
- Selector: `--replace-region src/atomzero/lora.py:_adapter_int:lines:590:594`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_lora_adapter_int_nonfinite_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### lora._adapter_int leaks OverflowError on infinite values

int(inf) raises OverflowError not caught by (TypeError, ValueError).

`_adapter_int` must reject non-finite values with AdapterMergeError, preserving integral acceptance and existing invalid-value rejection.
## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
