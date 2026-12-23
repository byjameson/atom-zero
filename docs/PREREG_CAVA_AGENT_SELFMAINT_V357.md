# Pre-registration: Cava Agent self-maintenance gate v357

Frozen 2026-12-23, before the v357 hidden test package is committed and before
any run. v1-v355 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-49 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b9dc6cb2`.
- Selector: `--replace-region src/atomzero/citation_gate.py:CitationGate.filter:lines:189:197`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_citation_gate_filter_huge_int_score_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### citation_gate.CitationGate.filter huge-int rerank_score overflows

filter crashes with OverflowError when hit rerank_score is an oversized integer instead of treating unconvertible scores as missing None.

Catch conversion failures including OverflowError when converting rerank_score, treat unconvertible values as missing (None), keep unscored hits without crashing like invalid strings and non-finite floats, preserving valid score behavior.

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
