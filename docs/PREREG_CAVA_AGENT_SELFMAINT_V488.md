# Pre-registration: Cava Agent self-maintenance gate v488

Frozen 2026-12-24, before the v488 hidden test package is committed and before
any run. v1-v487 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-82 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a80bbf1f`.
- Selector: `--replace-region src/atomzero/doc_memory.py:format_citation:lines:579:581`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_format_citation_invalid_page_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.format_citation invalid page values

In `src/atomzero/doc_memory.py`, `format_citation()` only excludes `None`/empty strings from the page suffix, so `False`, `True`, `0`, negative ints, non-numeric strings, non-ASCII digits, floats and objects render literally as `(p. False)`/`(p. 0)`/`(p. bad)` instead of being omitted. Only positive integer pages (excluding bool) and ASCII decimal digit strings (whitespace-stripped, normalized to int) may render `(p. N)`; invalid page values (None, empty, bool, 0, negative, floats, non-ASCII digits, objects, non-digit strings) are omitted without raising; source_url precedence, section labels, other fields and input immutability stay unchanged.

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
