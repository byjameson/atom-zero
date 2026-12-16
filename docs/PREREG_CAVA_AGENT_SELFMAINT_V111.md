# Pre-registration: Cava Agent self-maintenance gate v111

Frozen 2026-12-16, before the v111 hidden test package is committed and
before any run. v1-v110 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/hungry.py:clean_question:find:return text[:300]`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### clean_question drops the trailing question mark when truncating

`clean_question` in `src/atomzero/hungry.py` normalizes a question, appends a
trailing `?` when one is missing, rejects empty questions and questions shorter
than 8 characters, and then returns `text[:300]`. Because truncation happens
after the `?` is appended, any normalized input longer than 300 characters is
cut before the new terminal `?` arrives (or before an original `?` beyond
position 300), so the returned question can end mid-word without a question
mark. For example, a long question starting `What xxxx...` produces a
300-character string that does not end with `?`.

Replace the selected return statement (base line 58, selector needle
`return text[:300]`) with an expression that keeps the question at or below
300 characters and always ends with `?`: reserve one character for the
terminal question mark, trim trailing whitespace created at the cut, and only
then append `?`. Keep the existing bullet/number stripping, whitespace
collapsing, empty-input return, minimum-length (<8) return, and the added
question mark for inputs that lack one unchanged. The selected region is only
the `return text[:300]` statement.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
