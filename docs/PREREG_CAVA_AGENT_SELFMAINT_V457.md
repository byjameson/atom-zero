# Pre-registration: Cava Agent self-maintenance gate v457

Frozen 2026-12-24, before the v457 hidden test package is committed and before
any run. v1-v455 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-74 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `7d5147e4`.
- Selector: `--replace-region src/atomzero/experts.py:LocalRegistry.list:lines:187:195`.
- Hidden tests (9 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_experts_list_deep_json_manifest_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### experts.LocalRegistry.list deep JSON manifest recursion

In `src/atomzero/experts.py`, `LocalRegistry.list()` catches (OSError, UnicodeDecodeError, JSONDecodeError, ValueError) around `json.loads`; deeply nested valid JSON raises RecursionError, aborting the whole listing instead of returning a row with error='malformed manifest'. Deep manifest JSON must become a malformed-manifest row without aborting other rows; valid manifests, malformed/non-object JSON, invalid UTF-8, path fields and directory-order behavior stay unchanged.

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
