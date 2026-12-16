# Pre-registration: Cava Agent self-maintenance gate v126

Frozen 2026-12-16, before the v126 hidden test package is committed and
before any run. v1-v125 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/instruction_check.py:check_reply:find:if not any(form in low for form in _word_forms(item))`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### contains_all accepts a required word inside a longer word

`check_reply` in `src/atomzero/instruction_check.py` checks a `contains_all`
rule by testing whether any singular/plural form of each required word appears
as a raw substring of the lowercased reply. Because the forms are matched
without word boundaries, a reply can pass without containing the requested
word at all: the requirement `cat` is satisfied by "category", and the
requirement `gas` is satisfied by "gather" (the trailing "s" is stripped to the
stem "ga").

Replace the selected `missing = [...]` statement so each form only matches as
a whole word, keeping the existing singular/plural forms and the
`missing=...` note. A reply that really contains the word (or its plural) must
still pass.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
