# Pre-registration: Cava Agent self-maintenance gate v316

Frozen 2026-12-22, before the v316 hidden test package is committed and before
any run. v1-v315 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-36 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `9c6a4233`.
- Selector: `--replace-region src/atomzero/citation_gate.py:_parse_threshold:lines:55:61`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_citation_gate_threshold_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### citation_gate._parse_threshold leaks OverflowError on huge integer thresholds

`_parse_threshold` catches only `(TypeError, ValueError)` around `float(value)`, so huge ints like `10**400`/`-(10**400)` leak `OverflowError` through `CitationGate(threshold=...)`, env `ATOMZERO_CITATION_THRESHOLD`, and `filter(...)` instead of falling back to the default 0.5.

`_parse_threshold` must catch `OverflowError` alongside `(TypeError, ValueError)` and return the existing `default`, keeping the finite check and `[0, 1]` clamp.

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
