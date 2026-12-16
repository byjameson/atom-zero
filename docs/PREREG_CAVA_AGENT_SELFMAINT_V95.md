# Pre-registration: Cava Agent self-maintenance gate v95

Frozen 2026-12-16, before the v95 hidden test package is committed and before
any run. v1-v94 tasks are not reused. This is a **single-region deduplication
key** gate on `src/atomzero/timeline.py` `extract_timeline`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/timeline.py:extract_timeline:find:key = (event["source"], event["date"], event["text"])`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### timeline.py `extract_timeline` dedup key keeps page/section provenance

`extract_timeline` in `src/atomzero/timeline.py` deduplicates events with
`key = (event["source"], event["date"], event["text"])`. Because page and
section are missing from the key, the same dated sentence appearing on two
different pages or sections of one source collapses to the first event,
silently dropping provenance.

Required behavior:

- Include `event["page"]` and `event["section"]` in the dedup key so distinct
  page/section placements survive.
- Keep exact duplicate rows on the same source/date/text/page/section
  deduplicated and keep final sorting unchanged.
- Replace only the `key = ...` assignment statement in `extract_timeline`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
