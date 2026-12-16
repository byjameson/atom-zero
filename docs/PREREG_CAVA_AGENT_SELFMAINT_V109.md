# Pre-registration: Cava Agent self-maintenance gate v109

Frozen 2026-12-16, before the v109 hidden test package is committed and
before any run. v1-v108 tasks are not reused. This is a **single-region
Turkish case-folding** gate on `src/atomzero/morphology.py`
`strip_query_stopwords`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/morphology.py:strip_query_stopwords:find:word.lower() not in TURKISH_STOPWORDS`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### morphology.py `strip_query_stopwords` folds Turkish case correctly

`strip_query_stopwords` in `src/atomzero/morphology.py` filters an already
tokenized query with `word.lower() not in TURKISH_STOPWORDS`. Python's
`str.lower()` maps capital dotted `I` to `i` followed by a combining dot, so
uppercase Turkish stopwords such as `ICIN`, `GIBI`, `DEGIL`, `COK`, `ONCE`,
`SEY` and `VE` do not match the lowercase stopword set and survive filtering.
Lowercase `icin` is dropped correctly, so the result depends only on input
casing. The module already provides `turkish_lower`, which replaces the
dotted capital I and the dotless capital I with `i` before lowercasing.

Required behavior:

- Replace the selected return statement (selector needle
  `word.lower() not in TURKISH_STOPWORDS`) so the membership check uses
  `turkish_lower(word)` while returning the original tokens and still
  filtering against `TURKISH_STOPWORDS`.
- Lowercase behavior and content-word preservation must stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
