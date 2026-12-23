# Pre-registration: Cava Agent self-maintenance gate v434

Frozen 2026-12-24, before the v434 hidden test package is committed and before
any run. v1-v431 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-68 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7993d5ee`.
- Selector: `--replace-region src/atomzero/memory_extractor.py:MemoryExtractor.__init__:lines:112:113`.
- Hidden tests (14 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_memory_extractor_init_max_items_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### memory_extractor.MemoryExtractor max_items validation

In `src/atomzero/memory_extractor.py`, `MemoryExtractor.__init__()` blindly does `int(max_items)`: bools are accepted, fractional/negative/zero limits truncate or disable extraction, numeric strings are accepted, and `inf` raises `OverflowError` instead of `ValueError`. `max_items` must be a positive non-bool integer (`ValueError` otherwise, including float/string/None/non-finite); valid positive limits, prompt formatting, `propose()` cap and direct `parse_proposals(max_items=...)` behavior stay unchanged.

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
