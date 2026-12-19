# Pre-registration: Cava Agent self-maintenance gate v172

Frozen 2026-12-19, before the v172 hidden test package is committed and
before any run. v1-v171 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/defect_scan.py:duplicate_dict_keys`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Duplicate dict keys with negative or None constants are missed

`duplicate_dict_keys` in `src/atomzero/defect_scan.py` only treats
`ast.Constant` nodes as keys and skips any key whose value is `None`. A
negative literal such as `-1` is an `ast.UnaryOp` around a numeric constant,
and `None` collides with the helper's invalid-key sentinel, so
`X = {-1: 'a', -1: 'b'}` and `X = {None: 1, None: 2}` report nothing even
though Python silently keeps only the last value.

Report duplicate negative numeric constant keys and duplicate `None` keys,
while computed/non-constant keys and unique literals stay clean.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
