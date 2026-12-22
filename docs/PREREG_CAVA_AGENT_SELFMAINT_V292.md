# Pre-registration: Cava Agent self-maintenance gate v292

Frozen 2026-12-22, before the v292 hidden test package is committed and before
any run. v1-v291 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-28 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `73465fce`.
- Selector: `--replace-region src/atomzero/format_router.py:_one_sentence:lines:100:101`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_format_router_one_sentence_abbreviation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### format_router._one_sentence truncates replies at title abbreviations and initials

`_one_sentence` splits at the first regex sentence boundary, so replies beginning with a title abbreviation or dot-separated initials (e.g. `Dr. Smith went home. He rested.`, `J. K. Rowling wrote it.`, `The U.S. Army arrived.`) are truncated to `Dr.`/`J.`/`The U.S.` before real content.

`_one_sentence` must scan candidate boundaries and skip tokens matching common title abbreviations or dot-separated initials (case-insensitive), returning the complete first real sentence or the whole stripped text when no boundary remains, while preserving normal splitting, lowercase `e.g.`, decimals, 35-word cap, missing-final-punctuation and empty-input behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
