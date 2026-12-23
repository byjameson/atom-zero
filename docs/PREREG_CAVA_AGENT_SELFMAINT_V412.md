# Pre-registration: Cava Agent self-maintenance gate v412

Frozen 2026-12-23, before the v412 hidden test package is committed and before
any run. v1-v411 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-63 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a97832b9`.
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.sync_directory:lines:1071:1071`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doc_memory_sync_directory_dot_empty_prefix_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doc_memory.sync_directory '.' empty default prefix

In `src/atomzero/doc_memory.py`, `DocMemory.sync_directory()` computes the default prefix as `prefix or root.name`. For a valid relative directory path `.` (or `Path('.')`), `root.name` is the empty string, so `_clean_collection_prefix('')` raises `ValueError('prefix cannot be empty')` instead of syncing the current directory. Syncing a relative directory such as `.` must resolve a non-empty default prefix from the real directory name; explicit prefix override, recursive/prune behavior, absolute paths and invalid path errors stay unchanged.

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
