# Pre-registration: Cava Agent self-maintenance gate v470

Frozen 2026-12-24, before the v470 hidden test package is committed and before
any run. v1-v467 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-77 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e15a4119`.
- Selector: `--replace-region src/atomzero/curiosity.py:curiosity_items:lines:84:84`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_curiosity_items_nonfinite_limit_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### curiosity.curiosity_items non-finite/invalid limit

In `src/atomzero/curiosity.py`, `curiosity_items()` calls `int(limit)` unguarded; inf/-inf raise OverflowError, nan raises plain ValueError and bad types raise TypeError instead of the module's CuriosityError contract. Invalid/non-finite limit must raise CuriosityError (never OverflowError/plain ValueError/TypeError); valid int, integral float, numeric string, zero/negative limits, filtering and queue=None behavior stay unchanged.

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
