# Pre-registration: Cava Agent self-maintenance gate v302

Frozen 2026-12-22, before the v302 hidden test package is committed and before
any run. v1-v300 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-31 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `804f59c6`.
- Selector: `--replace-region src/atomzero/copy_tool.py:_decode_value:lines:193:197`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_copy_tool_malformed_quoted_value_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### copy_tool._decode_value accepts malformed quoted values

`_decode_value` only checks that a quoted value starts and ends with the quote character, so interior unescaped quotes or trailing characters (`a="foo"bar"`, `a="x" b="y"`, `a='x'y'`) are silently folded into the parsed value instead of raising `ValueError`.

`_decode_value` must scan for the first unescaped matching closing quote, require it to be the final character of the value, and raise the existing `ValueError` for unterminated/interior-quote/trailing-text cases while preserving escaped quotes, separators, empty values, unquoted embedded quotes and round trips.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server and a Cloudflare quick tunnel. Model, prompt, MAX_NEW, timeout and decision bands are unchanged.
- Transport note (frozen before run): the Cloudflare quick tunnel hostname did not resolve, so gates use a local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model and config unchanged.
