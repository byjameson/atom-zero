# Pre-registration: Cava Agent self-maintenance gate v452

Frozen 2026-12-24, before the v452 hidden test package is committed and before
any run. v1-v451 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-73 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e35e92f3`.
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_number:lines:55:58`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_verifier_number_oversized_digit_token_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_verifier._number oversized digit token

In `src/atomzero/instruction_verifier.py`, `_number()` calls `int(token)` whenever `token.isdigit()` is true, without a guard; an arbitrarily long digit string raises Python's raw >4300-digit `ValueError` and non-ASCII digit-like chars such as `²` raise `ValueError: invalid literal for int()`, escaping `parse_check`, `select_answer` and `_first_count` instead of treating the token as unrecognized. Unconvertible digit tokens (huge digit runs, superscript/mixed digit-like tokens) must return None from `_number()` so count parsing treats them as absent; ordinary digits, number words, Unicode decimal digits, counts/lists/limits and select_answer controls stay unchanged.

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
