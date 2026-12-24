# Pre-registration: Cava Agent self-maintenance gate v485

Frozen 2026-12-24, before the v485 hidden test package is committed and before
any run. v1-v483 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-81 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a3062f86`.
- Selector: `--replace-region src/atomzero/adapter_candidates.py:_key_copy_rate:lines:391:391`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_adapter_candidates_key_copy_rate_huge_int_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### adapter_candidates._key_copy_rate huge int overflow

In `src/atomzero/adapter_candidates.py`, `_key_copy_rate()` calls `float(value)` unguarded; a huge JSON integer metric (10**400) raises OverflowError out of evaluate_candidate instead of being treated as a missing optional rate (None). Huge int rates (nested or flat, +/-) must return None without OverflowError; evaluate_candidate must treat them as missing rates and keep pass/fail/min_key_copy behavior; normal/invalid/malformed rate controls stay unchanged.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
