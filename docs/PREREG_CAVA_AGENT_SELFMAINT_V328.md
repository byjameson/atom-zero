# Pre-registration: Cava Agent self-maintenance gate v328

Frozen 2026-12-22, before the v328 hidden test package is committed and before
any run. v1-v327 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-40 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b753a06d`.
- Selector: `--replace-region src/atomzero/jobs.py:JobReceipt.validate:lines:168:177`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_jobs_jobreceipt_validate_digest_newline_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### JobReceipt.validate accepts spec_digest with trailing newline

`JobReceipt(spec_digest='a'*64 + '\n', ...).validate()` returns [] instead of `['spec_digest must be 64 lowercase hex chars']`; uppercase/mixed-hex digests with trailing newline pass too because `HEX64_RE.match` accepts a newline before end.

`JobReceipt.validate` must use `HEX64_RE.fullmatch(self.spec_digest.lower())` so a single trailing newline no longer satisfies the digest contract, preserving uppercase normalization and all other validations.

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
