# Pre-registration: Cava Agent self-maintenance gate v117

Frozen 2026-12-16, before the v117 hidden test package is committed and
before any run. v1-v116 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/web_research.py:fetch_url:find:if len(raw) > MAX_BYTES:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### fetch_url checks only the initial URL, not the redirect target

`fetch_url` in `src/atomzero/web_research.py` calls `_check_public(url,
allow_private)` before opening a request, which rejects loopback, private,
link-local and reserved hosts. `urllib.request.urlopen` follows HTTP redirects
by default, and `fetch_url` stores the final URL in `final` via
`response.geturl()` but never revalidates it. A public URL can therefore
redirect to `http://127.0.0.1/...`, a private LAN address or another blocked
target, and the guarded fetch still returns the redirected body. The SSRF
guard must apply to the URL that actually answered the request.

After the response is read, revalidate the final URL with
`_check_public(final, allow_private)` before the function returns. Keep the
existing initial URL check, the `MAX_BYTES` limit, UTF-8 decoding and the
`(final, text, ctype)` return shape. `allow_private=True` must keep permitting
explicit private fetches, and a redirect that ends on a public URL must still
return the page.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
