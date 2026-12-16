# Pre-registration: Cava Agent self-maintenance gate v124

Frozen 2026-12-16, before the v124 hidden test package is committed and
before any run. v1-v123 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/instruction_verifier.py:_arithmetic:find:r"\b(\d+)\s+trays?\s+hold\s+(\d+)\s+parts?\b",`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### _arithmetic misses "N trays, with M parts each"

`_arithmetic` in `src/atomzero/instruction_verifier.py` parses number-only
arithmetic prompts by trying product frames in order. It recognizes
`N trays hold M parts each` and bare `M parts each`, but not the common
phrasing `A shelf has 6 trays, with 12 parts each.` The bare
`(\d+) parts each` frame has only one group, and the loop calls
`match.group(2)`, so that phrase either raises or is skipped; either way the
tray count is never multiplied by the parts count and `parse_check` returns
`None` instead of `("number_only", {"value": 72})`.

Extend the selected product-frame tuple with a pattern for
`<n> trays, with <m> parts each` (comma and with/and/holding optional)
placed before the bare `parts each` frame. Keep all existing frames and the
sum/difference logic unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
