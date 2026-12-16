# Pre-registration: Cava Agent self-maintenance gate v135

Frozen 2026-12-16, before the v135 hidden test package is committed and
before any run. v1-v134 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/instruction_check.py:sentences:find:SENTENCE_RE.split(text or "")`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### sentences counts decimals and URLs as sentence ends

`sentences` in `src/atomzero/instruction_check.py` splits on every run of
`.`, `!` or `?` with `SENTENCE_RE = re.compile(r"[.!?]+")`. A decimal number
("3.14"), a domain ("example.com") or an abbreviation therefore creates an
extra sentence: "It costs 3.14 dollars." counts as 2. The `one_sentence` rule
then rejects a perfectly valid one-sentence answer ("It costs 3.14 dollars."
returns `(False, 'words=5')`).

Replace the selected `return` statement so a punctuation mark only ends a
sentence when it is followed by whitespace or the end of the text. Real
sentence boundaries must keep counting as before and empty fragments must
still be filtered out.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
