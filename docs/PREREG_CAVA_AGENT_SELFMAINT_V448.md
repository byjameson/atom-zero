# Pre-registration: Cava Agent self-maintenance gate v448

Frozen 2026-12-24, before the v448 hidden test package is committed and before
any run. v1-v447 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-72 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `72466c59`.
- Selector: `--replace-region src/atomzero/instruction_repair.py:_json_repairs:lines:246:255`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_repair_json_repairs_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_repair._json_repairs deep JSON recursion

In `src/atomzero/instruction_repair.py`, `_json_repairs()` wraps `decoder.raw_decode()` and `json.dumps()` in `except (ValueError, TypeError)` only; deeply nested JSON objects raise `RecursionError` on decode (~2000) or encode (~995), escaping `repair_candidates()` instead of skipping malformed candidates. Deep JSON candidates must be skipped without RecursionError or partial/inner repairs, and must not stop later answers; shallow fenced/nested extraction, case-insensitive keys, dedup, invalid JSON/missing keys and empty keys stay unchanged.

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
