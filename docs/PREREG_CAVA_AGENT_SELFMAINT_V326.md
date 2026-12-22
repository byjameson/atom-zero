# Pre-registration: Cava Agent self-maintenance gate v326

Frozen 2026-12-22, before the v326 hidden test package is committed and before
any run. v1-v324 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-39 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `cd485e93`.
- Selector: `--replace-region src/atomzero/copy_router.py:_detect_format:lines:122:130`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_copy_router_negated_format_phrase_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### copy_router._detect_format selects explicitly negated formats

`route_copy('Copy these pairs, not in JSON: a=1; b=2')` and `not as JSON`/`instead of JSON`/`rather than JSON`/YAML variants return `format='json'` (or `'yaml'`) and render the negated format instead of default kv.

`_detect_format` must strip negated format phrases (`not/no/do not/never [use] [in|as|into|of] <format>` and `instead of/rather than <format>`, including simple conjunctions) before the positive JSON/YAML search, preserving existing behavior.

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
