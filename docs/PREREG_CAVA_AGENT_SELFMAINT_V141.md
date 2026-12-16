# Pre-registration: Cava Agent self-maintenance gate v141

Frozen 2026-12-16, before the v141 hidden test package is committed and
before any run. v1-v140 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/copy_tool.py:extract_pairs:find:no key=value or key: value pairs found inside brackets`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### extract_pairs rejects a normal pair when the text has a bracket aside

`extract_pairs` in `src/atomzero/copy_tool.py` scans for `[...]` blocks and,
when at least one block exists but none looks like a pair block, raises
`ValueError: no key=value or key: value pairs found inside brackets`. A
perfectly normal pair containing a bracketed aside is therefore rejected:
"note: see [appendix]" and "a=1; b=see [appendix]" both fail even though the
pairs are outside the brackets.

Replace the selected `if blocks: raise ...` statement so the bracket error is
kept only when the text does not itself look like key/value pairs; otherwise
parse the text normally. Pure bracket text such as "[hello]" must still raise,
and pair blocks such as "[a=1; b=2]" must still combine.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
