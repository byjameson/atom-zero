# Pre-registration: Cava Agent self-maintenance gate v341

Frozen 2026-12-23, before the v341 hidden test package is committed and before
any run. v1-v339 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-44 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `57cdb997`.
- Selector: `--replace-region src/atomzero/doc_ingest.py:_HTMLBlocks._flush:lines:104:108`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_ingest_html_inline_tag_spacing_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_ingest._HTMLBlocks._flush inserts spurious spaces around inline tags

_flush joins buffered text chunks with spaces so '<p>The code is <b>W-7781</b>.</p>' extracts as 'The code is W-7781 .' instead of 'The code is W-7781.'; same for code/a/em/strong inline elements.

_HTMLBlocks._flush must preserve source whitespace between buffered data chunks rather than inserting spaces, preserving block/heading/title/skip/entity/markdown behavior.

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
