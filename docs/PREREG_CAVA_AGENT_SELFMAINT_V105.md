# Pre-registration: Cava Agent self-maintenance gate v105

Frozen 2026-12-16, before the v105 hidden test package is committed and before
any run. v1-v104 tasks are not reused. This is a **single-region opener
word-boundary** gate on `src/atomzero/format_router.py` `_with_opener`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/format_router.py:_with_opener:find:if text.lower().startswith(word.lower()):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### format_router.py `_with_opener` matches whole opener word

`_with_opener` in `src/atomzero/format_router.py` checks whether a required
opening word is already present with `text.lower().startswith(word.lower())`,
a prefix test. For a prompt asking for opener `Sure`, a reply beginning
`Surely ...` is returned unchanged and the requested opener is never added;
the same happens for `No` and `Nobody ...`.

Required behavior:

- Replace the `if text.lower().startswith(word.lower()):` / `return text`
  early return with a whole-word prefix check: the opener counts as present
  only when it matches at the start and is not followed by a word character
  (for example `re.match(rf"{re.escape(word)}(?![\w'])", text,
  re.IGNORECASE)`).
- Keep the unchanged return on a real match, including a match followed by
  punctuation, and keep the existing prepend path for a missing opener.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
