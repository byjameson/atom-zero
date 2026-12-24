# Pre-registration: Cava Agent self-maintenance gate v490

Frozen 2026-12-24, before the v490 hidden test package is committed and before
any run. v1-v487 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-82 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a80bbf1f`.
- Selector: `--replace-region src/atomzero/web_research.py:_Text.handle_data:lines:43:48`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_web_research_html_handle_data_skip_title_leak_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### web_research._Text.handle_data skip leak into title

In `src/atomzero/web_research.py`, `_Text.handle_data()` appends data to the title before checking `_skip`, so text inside `script`/`style`/`noscript`/`svg` elements nested inside `<title>` leaks into the extracted title. Data inside skipped elements (`script`/`style`/`noscript`/`svg`, case-insensitive, including nested or inside `<title>`) must be dropped before title/body accumulation; normal titles, body text, skipped body elements, `svg`-wrapped titles, inline markup inside titles and empty input stay unchanged.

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
