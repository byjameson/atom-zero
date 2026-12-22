# Pre-registration: Cava Agent self-maintenance gate v340

Frozen 2026-12-23, before the v340 hidden test package is committed and before
any run. v1-v339 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-44 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `57cdb997`.
- Selector: `--replace-region src/atomzero/knowledge_graph.py:extract_entities:lines:71:80`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_knowledge_graph_extract_entities_turkish_dedup_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### knowledge_graph.extract_entities duplicates Turkish dotted-I vs ASCII-I entities

extract_entities uses entity.lower() for dedup; Python lower() turns Turkish dotted capital I into i+combining dot while ASCII I becomes i, so equivalent spellings of the same entity are both returned instead of collapsing to the first occurrence.

extract_entities must normalize dedup keys with repository turkish_lower, preserving English entities, years, codes, first-occurrence order, single dotted-I entities, empty/non-string inputs and deterministic output.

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
