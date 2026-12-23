# Pre-registration: Cava Agent self-maintenance gate v393

Frozen 2026-12-23, before the v393 hidden test package is committed and before
any run. v1-v391 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-58 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `80600378`.
- Selector: `--replace-region src/atomzero/consensus.py:_compatible:lines:64:66`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_consensus_compatible_raw_numeric_strings_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### consensus._compatible compares raw numeric strings

In `src/atomzero/consensus.py`, `_compatible()` compares raw `_numbers()` substrings as strings. Equal values `"10"` vs `"10.0"`, `"1,000"` vs `"1000"`, `"1,5"` vs `"1.5"`, `"0.5"` vs `"0.50"` are treated as incompatible, splitting the same claim into two clusters (`cluster_count=2`, `consensus_clusters=0`, `conflict_count=0`).

Normalize each raw number with `contradictions._number_value` (Decimal or None) before set comparison.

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
