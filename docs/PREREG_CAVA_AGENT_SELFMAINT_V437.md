# Pre-registration: Cava Agent self-maintenance gate v437

Frozen 2026-12-24, before the v437 hidden test package is committed and before
any run. v1-v435 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-69 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `5850a22d`.
- Selector: `--replace-region src/atomzero/scoreboard.py:parse_benchmark_summary:lines:119:122`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_scoreboard_parse_benchmark_summary_deep_json_recursion_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### scoreboard.parse_benchmark_summary deep JSON recursion

In `src/atomzero/scoreboard.py`, `parse_benchmark_summary()` only catches `json.JSONDecodeError` around `json.loads`; deeply nested JSON reports raise `RecursionError`, escaping instead of treating the input as non-JSON and falling back to the summary regex or `ValueError('no benchmark totals found in output')`. Deeply nested JSON must be handled like malformed JSON: use the text summary regex if present (last match), else raise `ValueError('no benchmark totals found in output')`; valid JSON, bool/range rejection, malformed fallback and non-string errors stay unchanged.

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
