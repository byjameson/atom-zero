# Pre-registration: Cava Agent self-maintenance gate v311

Frozen 2026-12-22, before the v311 hidden test package is committed and before
any run. v1-v309 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-34 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `55472fcd`.
- Selector: `--replace-region src/atomzero/adapter_candidates.py:build_candidate:lines:140:146`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_adapter_candidates_build_candidate_numeric_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### adapter_candidates.build_candidate leaks OverflowError on huge eval_ratio/infinite seed

`build_candidate` converts `eval_ratio` via `float(...)` and `seed` via integer conversion without catching `OverflowError`, so `eval_ratio=10**400` or `seed=float('inf')/-inf` raise `OverflowError` instead of the documented `ValueError`.

`build_candidate` must wrap numeric conversions in `try/except (OverflowError, ValueError)` and raise clean `ValueError` for invalid numeric arguments, preserving all valid split/seed/ratio behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport (frozen before run): local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model, prompt, MAX_NEW, timeout and decision bands are unchanged.
