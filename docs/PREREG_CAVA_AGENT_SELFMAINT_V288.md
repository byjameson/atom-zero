# Pre-registration: Cava Agent self-maintenance gate v288

Frozen 2026-12-22, before the v288 hidden test package is committed and before
any run. v1-v285 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-26 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `00dfc179`.
- Selector: `--replace-region src/atomzero/web_research.py:index_url:lines:98:99`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_web_research_index_url_content_type_case_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### web_research.index_url treats uppercase/mixed-case HTML Content-Type as plain text

`index_url` checks `if "html" in ctype:` case-sensitively; HTTP Content-Type media types are case-insensitive, so `TEXT/HTML` or `APPLICATION/XHTML+XML` responses are stored as raw markup with URL title instead of parsed HTML, and short uppercase HTML is accepted instead of raising `"page has no usable text"`.

`web_research.index_url` must lowercase (and stringify/guard) `ctype` before checking for `"html"` so case variants run `html_to_text`, preserving plain-text handling, explicit title override, lowercase HTML parsing, and returned chunk counts.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
