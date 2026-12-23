# Pre-registration: Cava Agent self-maintenance gate v375

Frozen 2026-12-23, before the v375 hidden test package is committed and before
any run. v1-v371 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-53 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `bf076d37`.
- Selector: `--replace-region src/atomzero/experts.py:_json_safe:lines:45:46`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_experts_json_safe_huge_int_serialization_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### experts._json_safe huge int serialization

_json_safe accepts integers beyond Python's 4300-digit int-to-string limit; validate() stamps manifests and digest()/publish() later raise raw ValueError, leaving partial directories.

Split `bool`/`str` from `int` in `_json_safe`; for `int`, try `json.dumps(value, allow_nan=False)` and return `False` on `TypeError`/`ValueError`.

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
