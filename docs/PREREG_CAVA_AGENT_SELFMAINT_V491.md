# Pre-registration: Cava Agent self-maintenance gate v491

Frozen 2026-12-24, before the v491 hidden test package is committed and before
any run. v1-v487 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-82 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a80bbf1f`.
- Selector: `--replace-region src/atomzero/conversation_memory.py:_tokens:lines:162:162`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_conversation_memory_tokens_turkish_dotted_i_nonstr_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### conversation_memory._tokens Turkish dotted I + non-string

In `src/atomzero/conversation_memory.py`, `_tokens()` uses plain `.lower()`, so capital dotted `İ` leaves a combining dot and `"İstanbul"` tokenizes as `["i", "stanbul"]`; truthy non-string input has no `.lower()` and raises AttributeError. `_tokens()` must fold Turkish dotted `İ` and ASCII `I` to `i` without splitting words (including combining `i`+U+0307 sequences), stringify truthy non-string input safely, return `[]` for falsy input, and keep ASCII/punctuation/digit/underscore tokenization, `_key`, `_stems`, and key limits unchanged.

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
