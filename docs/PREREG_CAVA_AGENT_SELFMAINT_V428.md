# Pre-registration: Cava Agent self-maintenance gate v428

Frozen 2026-12-24, before the v428 hidden test package is committed and before
any run. v1-v427 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-67 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `17635e4a`.
- Selector: `--replace-region src/atomzero/instruction_verifier.py:select_answer:lines:638:639`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_verifier_select_answer_default_unknown_patterns_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_verifier.select_answer default unknown patterns

In `src/atomzero/instruction_verifier.py`, `select_answer()` passes `patterns=None` when `unknown_patterns` is None, disabling default `UNKNOWN_PATTERNS` in unknown prompts, and substitutes UNKNOWN_MARKERS when an explicit empty `unknown_markers` tuple is passed. `select_answer()` must forward `UNKNOWN_PATTERNS` by default and preserve explicit empty tuples/lists so markers/patterns can be disabled; explicit patterns/markers and non-unknown rules stay unchanged.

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
