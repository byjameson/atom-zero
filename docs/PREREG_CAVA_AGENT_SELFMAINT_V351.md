# Pre-registration: Cava Agent self-maintenance gate v351

Frozen 2026-12-23, before the v351 hidden test package is committed and before
any run. v1-v348 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-47 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e3520763`.
- Selector: `--replace-region src/atomzero/doc_ingest.py:_HTMLBlocks.handle_starttag:lines:111:121`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_ingest_html_starttag_skip_guard_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_ingest._HTMLBlocks.handle_starttag flushes inside skip regions

doc_ingest._HTMLBlocks.handle_starttag increments the skip counter for script/style/noscript/svg but does not return, so nested headings, block tags or <br> inside skip regions flush the visible buffer and split surrounding text into multiple blocks.

handle_starttag must return immediately when entering or inside a skip region so nested skip content cannot flush or alter parser state, preserving visible text around inline skip regions, hidden skip text, headings, sections, block splitting and svg title isolation.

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
