# Pre-registration: Cava Agent self-maintenance gate v93

Frozen 2026-12-16, before the v93 hidden test package is committed and before
any run. v1-v92 tasks are not reused. This is a **single-region parser
robustness** gate on `src/atomzero/copy_tool.py` `_bracket_blocks`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/copy_tool.py:_bracket_blocks:find:while index < length:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### copy_tool.py `_bracket_blocks` ignores `[` characters inside quoted values

`_bracket_blocks` in `src/atomzero/copy_tool.py` scans every `[` in the input
without tracking quote state outside a bracket block. For direct pairs such as
`a="x[y]"`, the `[` inside the quoted value is treated as the start of a
bracket block; collection finds no pairs in that block and `extract_pairs`
raises `ValueError: no key=value or key: value pairs found inside brackets`
instead of parsing the direct pairs.

Required behavior:

- In `_bracket_blocks`, ignore `[` characters that occur inside quoted text
  outside a bracket block, respecting quote escapes and the `_opens_quote`
  token rule.
- Preserve existing bracket-block extraction, nested and unclosed bracket
  errors, and quoted values inside brackets.
- Replace only the outer `while index < length:` scan loop statement in
  `_bracket_blocks`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
