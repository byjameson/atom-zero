# Pre-registration: Cava Agent self-maintenance gate v364

Frozen 2026-12-23, before the v364 hidden test package is committed and before
any run. v1-v363 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-51 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a38a1326`.
- Selector: `--replace-region src/atomzero/jepa_rerank.py:JEPAReranker.rerank:lines:119:123`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_jepa_rerank_override_lexical_weight_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### jepa_rerank.JEPAReranker.rerank lexical_weight override validation

Per-call lexical_weight override accepts bool/numeric strings and leaks OverflowError for huge ints instead of ValueError.

Validate per-call lexical_weight override with the same rules as the constructor: only None or a finite non-bool real in [0,1]; reject bool/strings/non-finite/out-of-range/huge ints with ValueError('lexical_weight must be in [0, 1]'), preserving valid overrides and default None behavior.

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
