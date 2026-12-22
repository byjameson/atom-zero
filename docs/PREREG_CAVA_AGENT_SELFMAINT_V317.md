# Pre-registration: Cava Agent self-maintenance gate v317

Frozen 2026-12-22, before the v317 hidden test package is committed and before
any run. v1-v315 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-36 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `9c6a4233`.
- Selector: `--replace-region src/atomzero/knowledge_gaps.py:KnowledgeGapStore.stats:lines:145:149`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_knowledge_gaps_stats_status_total_collision_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### KnowledgeGapStore.stats status='total' overwrites aggregate total

`stats()` expands status counts into the returned dict and a persisted gap with status `"total"` overwrites the aggregate `total` key: statuses `["total", "pending", "pending"]` return `{"total": 1, "pending": 2}` instead of `{"total": 3, "pending": 2}`.

`stats()` must keep the aggregate `total` field as the number of stored gaps; status expansion must not overwrite `total` (reserve/skip `"total"` status key or reapply aggregate), preserving all normal status counts.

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
