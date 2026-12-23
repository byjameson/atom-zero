# Pre-registration: Cava Agent self-maintenance gate v349

Frozen 2026-12-23, before the v349 hidden test package is committed and before
any run. v1-v348 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-47 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e3520763`.
- Selector: `--replace-region src/atomzero/copy_tool.py:_normalize_pairs:lines:340:361`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_copy_tool_normalize_pairs_none_key_value_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### copy_tool._normalize_pairs stringifies None key/value to 'None'

copy_tool._normalize_pairs converts None keys/values with str(), so render_pairs([('a', None)]) returns {'a':'None'} and [(None,'x')] returns {'None':'x'} instead of raising ValueError for missing key/value.

_normalize_pairs must check None key/value before string conversion and raise ValueError naming missing key/value, preserving literal string 'None', non-None scalars, duplicate/empty-pair errors and round-trip rendering in json/kv/yaml.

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
