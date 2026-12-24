# Pre-registration: Cava Agent self-maintenance gate v449

Frozen 2026-12-24, before the v449 hidden test package is committed and before
any run. v1-v447 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-72 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `72466c59`.
- Selector: `--replace-region src/atomzero/claims.py:_claim_text:lines:99:101`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_claims_claim_text_none_metadata_coercion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### claims._claim_text None/False/0 coercion

In `src/atomzero/claims.py`, `_claim_text()` uses `.get('text', '')`, so explicit None/False/0 text becomes literal 'None'/'False'/'0'; `link_evidence()` then can mark such claims supported with support 1.0 against chunks containing those words. None/False/0 claim text must fold to empty text (unsupported, zero support, no evidence); missing/empty/valid strings, truthy numeric text, identifiers and existing supported/weak/unsupported evidence behavior stay unchanged.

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
