# Pre-registration: Cava Agent self-maintenance gate v416

Frozen 2026-12-23, before the v416 hidden test package is committed and before
any run. v1-v415 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-64 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `abdbfd72`.
- Selector: `--replace-region src/atomzero/jobs.py:verify_receipt:lines:256:256`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_jobs_verify_receipt_undeclared_outputs_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### jobs.verify_receipt undeclared receipt outputs

In `src/atomzero/jobs.py`, `verify_receipt()` checks every declared `spec.outputs` hash but never rejects extra keys in `receipt.outputs`. A receipt claiming an undeclared output (`extra.txt`, or even any output when `spec.outputs` is empty) passes with `ok: True` and `problems: []`. Any `receipt.outputs` key not declared in `spec.outputs` must be reported (`unexpected output: <name>`) and make `ok` false; valid declared hashes, mismatch/missing-hash/missing-file problems and receipt validation stay unchanged.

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
