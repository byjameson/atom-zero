# Pre-registration: Cava Agent self-maintenance gate v403

Frozen 2026-12-23, before the v403 hidden test package is committed and before
any run. v1-v399 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-60 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `dbc1a90f`.
- Selector: `--replace-region src/atomzero/experts.py:LocalRegistry.get:lines:202:215`.
- Hidden tests (13 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_experts_registry_get_oversized_int_json_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### experts.LocalRegistry.get oversized-int manifest JSON

In `src/atomzero/experts.py`, `LocalRegistry.get()` parses `manifest.json` with `json.loads()` inside `except (OSError, UnicodeDecodeError, json.JSONDecodeError)`. A manifest containing a valid JSON integer with more than Python's 4300-digit conversion limit makes `json.loads()` raise a plain `ValueError` (not `JSONDecodeError`), escaping `get()` and `verify()` raw instead of `RegistryError`, while `list()` already reports that file as a malformed manifest. `LocalRegistry.get()` must raise `RegistryError` when `manifest.json` cannot be decoded because a JSON integer literal overflows Python's digit limit (plain `ValueError` from `json.loads`), matching the other malformed-JSON cases; valid manifests and existing schema/JSON errors stay unchanged.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
