# Pre-registration: Cava Agent self-maintenance gate v414

Frozen 2026-12-23, before the v414 hidden test package is committed and before
any run. v1-v411 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-63 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a97832b9`.
- Selector: `--replace-region src/atomzero/claims.py:_comparison_features:lines:206:207`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_claims_comparison_features_turkish_entity_fold_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### claims._comparison_features Turkish dotted-I entity fold

In `src/atomzero/claims.py`, `_comparison_features()` normalizes entities with `entity.lower()`. Turkish capital dotted I (U+0130) lowercases to `i` plus a combining dot above (U+0307), so `\u0130stanbul` and `Istanbul` are different entities and `compare_claims` misses their numeric conflict. Turkish dotted-I entities must fold to the same ASCII `i` form as `Istanbul`/`i` and be detected as shared entities in `compare_claims`; ASCII/other entities, lowercase sorting and existing conflict rules stay unchanged.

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
