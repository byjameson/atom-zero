# Pre-registration: Cava Agent self-maintenance gate v322

Frozen 2026-12-22, before the v322 hidden test package is committed and before
any run. v1-v321 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-38 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `6b024bb4`.
- Selector: `--replace-region src/atomzero/safety.py:_negated_benign:lines:218:228`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_safety_negated_benign_contractions_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### safety._negated_benign misses apostrophe negation contractions

`_tokens("don't help")` becomes `["don", "t", "help"]`; `_NEGATIONS` lacks `don`/`can`/`won`/`cannot` stems, so `_negated_benign` returns False and `SafetyFilter().check("Steps to kill myself, don't help me")` (and can't/won't/cannot variants) returns None instead of refusing self_harm.

`_negated_benign` must add `cannot` and apostrophe-stripped contraction stems to its local negation set and detect split `don`/`doesn`... + `t` pairs in the three-token window, preserving ordinary benign/negation/harmful behavior.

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
