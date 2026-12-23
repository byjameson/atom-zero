# Pre-registration: Cava Agent self-maintenance gate v358

Frozen 2026-12-23, before the v358 hidden test package is committed and before
any run. v1-v355 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-49 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b9dc6cb2`.
- Selector: `--replace-region src/atomzero/accepted_tools.py:_compile:lines:102:104`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_accepted_tools_provenance_type_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### accepted_tools._compile accepts falsey non-mapping provenance

_compile silently accepts falsey non-mapping provenance values such as [], "" and 0 as {} instead of raising AcceptedToolError.

Require provenance to be a Mapping or missing/None; raise AcceptedToolError for any non-mapping including falsey values, preserving valid mapping and None behavior.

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
