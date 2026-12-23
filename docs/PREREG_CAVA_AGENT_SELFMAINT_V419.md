# Pre-registration: Cava Agent self-maintenance gate v419

Frozen 2026-12-23, before the v419 hidden test package is committed and before
any run. v1-v415 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-64 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `abdbfd72`.
- Selector: `--replace-region src/atomzero/instruction_repair.py:_sentence_count:lines:88:89`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_repair_sentence_count_decimal_url_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_repair._sentence_count decimals/URLs

In `src/atomzero/instruction_repair.py`, `_sentence_count()` splits on every `[.!?]+` run, unlike the checker's sentence-boundary rule. Decimals (`3.14`) and URLs (`example.com.`) overcount sentences and trigger spurious repairs for answers that already satisfy the rule. `_sentence_count()` must treat punctuation inside decimals/URLs as non-boundaries so counts match sentence-check behavior and already-valid candidates are not repaired; closing-quote truncation, standard sentence truncation, empty input and existing controls stay unchanged.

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
