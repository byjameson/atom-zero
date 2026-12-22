# Pre-registration: Cava Agent self-maintenance gate v308

Frozen 2026-12-22, before the v308 hidden test package is committed and before
any run. v1-v306 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-33 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `675035eb`.
- Selector: `--replace-region src/atomzero/aisc_spec.py:_validated_evidence:lines:94:101`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_aisc_spec_validated_evidence_huge_int_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### aisc_spec._validated_evidence leaks OverflowError on huge integer metrics

`_validated_evidence` converts `raw` via `float(raw)` outside any OverflowError handler, so a profile with `brier=10**400` (or any METRIC_KEYS field with a huge int) leaks `OverflowError: int too large to convert to float` through `build_spec` and `collect_evidence` instead of a clean `ValueError`.

`_validated_evidence` must wrap `number = float(raw)` in `try/except OverflowError` and raise the existing metric-number `ValueError`, preserving valid numeric/bool/string/out-of-range/non-finite validation behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport (frozen before run): local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model, prompt, MAX_NEW, timeout and decision bands are unchanged.
