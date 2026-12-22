# Pre-registration: Cava Agent self-maintenance gate v332

Frozen 2026-12-22, before the v332 hidden test package is committed and before
any run. v1-v330 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-41 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `8aec2d5c`.
- Selector: `--replace-region src/atomzero/web_research.py:_Text.handle_starttag:lines:29:33`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_web_research_html_to_text_svg_title_leak_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### web_research.html_to_text leaks <title> inside SVG/noscript into page title

`_Text.handle_starttag` sets title mode on any `<title>` tag even when `_skip` is nonzero, so `<svg><title>Icon Title</title></svg>` or noscript title is appended to the page title (e.g. `('Page TitleIcon Title', 'Body')`, SVG-only title `('Icon', 'Body')`).

`_Text.handle_starttag` must ignore `<title>` while inside skipped elements (`_skip > 0`) and only capture the document title outside svg/script/style/noscript, preserving normal HTML/text handling.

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
