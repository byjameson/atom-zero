# Pre-registration: Cava Agent self-maintenance gate v506

Frozen 2026-12-24, before the v506 hidden test package is committed and before
any run. v1-v503 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-86 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `63d09b1f`.
- Selector: `--replace-region src/atomzero/tool_registry.py:_validate_entry:lines:45:55`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_tool_registry_validate_entry_provenance_type_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### tool_registry._validate_entry provenance type

In `src/atomzero/tool_registry.py`, `_validate_entry()` never type-validates provenance: falsy non-dicts are silently coerced to {} via `dict(data.get('provenance') or {})`, while truthy non-dicts leak raw ValueError instead of ToolRegistryError. Non-None non-dict provenance must raise ToolRegistryError from both ToolRegistry.save and from_dir; omitted/None provenance still defaults to {}; valid dict provenance round-trips and existing validation behavior stay unchanged.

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
