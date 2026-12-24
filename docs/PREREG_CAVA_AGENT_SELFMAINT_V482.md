# Pre-registration: Cava Agent self-maintenance gate v482

Frozen 2026-12-24, before the v482 hidden test package is committed and before
any run. v1-v479 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-80 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `2391250d`.
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_parse_number_only:lines:518:518`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_verifier_parse_number_huge_digits_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_verifier._parse_number_only huge arithmetic operands

In `src/atomzero/instruction_verifier.py`, `_parse_number_only()` calls `_arithmetic(low)` unguarded: digit groups in arithmetic patterns are converted with int(), so a huge operand hits Python's digit limit and raises ValueError out of parse_check/select_answer instead of treating the prompt as unparsed. Huge arithmetic operands must return None without leaking ValueError/OverflowError from _parse_number_only, parse_check or select_answer; normal arithmetic, 100-digit operands under the limit, select_answer controls and non-cued prompts stay unchanged.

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
