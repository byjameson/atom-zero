# Pre-registration: Cava Agent self-maintenance gate v443

Frozen 2026-12-24, before the v443 hidden test package is committed and before
any run. v1-v439 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-70 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `617d09df`.
- Selector: `--replace-region src/atomzero/cava_agent.py:CavaAgent.memory_answer:lines:185:187`.
- Hidden tests (13 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_cava_agent_memory_answer_non_string_text_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### cava_agent.CavaAgent.memory_answer non-string text

In `src/atomzero/cava_agent.py`, `memory_answer()` guards only with `_looks_like_memory_query(text)` which coerces via `str(...)`; a non-string value that looks query-like passes and `pattern.search(text)` then raises TypeError on the original object instead of returning None. `memory_answer()` must return None for non-string text (int, float, list, dict, bytes, bool) without raising; None/empty strings, valid string state queries, imperative turns, status/summary replies and str subclasses stay unchanged.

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
