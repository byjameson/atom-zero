# Pre-registration: Cava Agent self-maintenance gate v499

Frozen 2026-12-24, before the v499 hidden test package is committed and before
any run. v1-v495 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-84 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `eeda0ca6`.
- Selector: `--replace-region src/atomzero/chat_human.py:_normalize_tags:lines:96:100`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_chat_human_normalize_tags_malformed_container_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### chat_human._normalize_tags malformed container

In `src/atomzero/chat_human.py`, `_normalize_tags()` treats a dict as an iterable of keys (tagging keys as tags), turns bytes/bytearray into tag strings made of byte codes, and lets int/bool/other non-iterables leak TypeError instead of ValueError. Dict, bytes/bytearray and non-iterable containers (int, bool, object) must raise ValueError with the tag-format message; None, strings, lists, tuples, sets and generators keep current normalization and validation behavior.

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
