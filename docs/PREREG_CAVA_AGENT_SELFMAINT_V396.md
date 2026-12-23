# Pre-registration: Cava Agent self-maintenance gate v396

Frozen 2026-12-23, before the v396 hidden test package is committed and before
any run. v1-v395 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-59 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `69fd98de`.
- Selector: `--replace-region src/atomzero/knowledge_graph.py:graph_path:lines:171:207`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_knowledge_graph_graph_path_turkish_dotted_i_identity_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### knowledge_graph.graph_path Turkish dotted-I identity

In `src/atomzero/knowledge_graph.py`, `build_graph()` stores node ids with `turkish_lower()` (`"İstanbul"` -> `"istanbul"`), but `graph_path()` folds node names, query strings and edge endpoints with plain `str.lower()` (`"İstanbul"` -> `"i\u0307stanbul"`). Querying by the documented node id or ASCII spelling fails to find an existing entity and its paths.

Use `atomzero.morphology.turkish_lower` for node keys, source/target keys, edge endpoints and BFS start/goal in `graph_path()`.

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
