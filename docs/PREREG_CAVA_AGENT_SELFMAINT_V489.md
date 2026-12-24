# Pre-registration: Cava Agent self-maintenance gate v489

Frozen 2026-12-24, before the v489 hidden test package is committed and before
any run. v1-v487 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-82 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a80bbf1f`.
- Selector: `--replace-region src/atomzero/briefing.py:_pending_gaps:lines:1010:1014`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_briefing_pending_gaps_malformed_store_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### briefing._pending_gaps malformed gap store

In `src/atomzero/briefing.py`, `_pending_gaps()` assumes `gaps.list()` returns an iterable of dicts: `None` raises TypeError, strings/dicts iterate non-dict entries and crash on `.get`, and non-dict/null entries crash `.get`, breaking `build_briefing()`. Non-list/tuple `gaps.list()` results (None/str/dict/generator), exceptions from `gaps.list()`, objects without `list()`, and non-dict entries must safely yield `[]`/filtered pending dicts with no exception; valid lists/tuples of pending dicts are preserved in order and non-pending/missing statuses excluded; `build_briefing` with a malformed store returns `pending_gaps: []`, `pending_gap_count: 0`.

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
