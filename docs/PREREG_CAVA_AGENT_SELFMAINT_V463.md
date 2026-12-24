# Pre-registration: Cava Agent self-maintenance gate v463

Frozen 2026-12-24, before the v463 hidden test package is committed and before
any run. v1-v459 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-75 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7b89a93e`.
- Selector: `--replace-region src/atomzero/drift.py:load_profile:lines:37:41`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_drift_load_profile_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### drift.load_profile deep JSON recursion

In `src/atomzero/drift.py`, `load_profile()` calls `json.loads` unguarded; deeply nested profile JSON raises RecursionError out of load_profile and main() (which catches only OSError/ValueError/JSONDecodeError) instead of ValueError and CLI exit code 2. Deeply nested profile JSON must raise ValueError (so CLI main() returns 2 with an `input error:` message) and never RecursionError; valid/BOM/moderate-depth profiles, non-object or malformed JSON and missing files stay unchanged.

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
