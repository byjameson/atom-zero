# Pre-registration: Cava Agent self-maintenance gate v388

Frozen 2026-12-23, before the v388 hidden test package is committed and before
any run. v1-v387 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-57 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `726700d2`.
- Selector: `--replace-region src/atomzero/knowledge_graph.py:build_graph:lines:103:140`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_knowledge_graph_build_graph_turkish_dotted_i_identity_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### knowledge_graph.build_graph Turkish dotted-I entity split

In `src/atomzero/knowledge_graph.py`, `build_graph` uses plain `.lower()`, which turns `İ` into `i` plus a combining dot. The same entity appearing as `İstanbul` and `Istanbul` across chunks becomes two nodes and two edges of weight 1; `min_edge=2` then drops the edge entirely.

Normalize every node key, edge key, sort key, allowed-set value and node id in `build_graph` with `turkish_lower` from `atomzero.morphology`.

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
