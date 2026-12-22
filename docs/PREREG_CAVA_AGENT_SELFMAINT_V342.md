# Pre-registration: Cava Agent self-maintenance gate v342

Frozen 2026-12-23, before the v342 hidden test package is committed and before
any run. v1-v339 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-44 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `57cdb997`.
- Selector: `--replace-region src/atomzero/citation_gate.py:CitationGate.probability:lines:147:152`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_citation_gate_probability_huge_int_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### CitationGate.probability leaks OverflowError on huge integer scores

CitationGate.probability calls float(raw_score) without catching OverflowError, so scores such as 10**400 or -(10**400) raise OverflowError instead of returning 0.0 like other unconvertible/non-finite scores.

CitationGate.probability must catch OverflowError around float(raw_score) and return 0.0, preserving finite interpolation, clamping, non-finite/string/invalid-type fallbacks, custom ranges, monotonicity and determinism.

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
