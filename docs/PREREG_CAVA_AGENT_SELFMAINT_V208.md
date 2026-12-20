# Pre-registration: Cava Agent self-maintenance gate v208

Frozen 2026-12-20, before the v208 hidden test package is committed and
before any run. v1-v207 tasks are not reused. This is a single-function gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict function semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e9fb809a` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/defect_scan.py:duplicate_dict_keys`
  (top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_defect_scan_duplicate_dict_constant_keys_t1.py`
  before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one function edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### defect_scan.duplicate_dict_keys misses unary-plus and tuple constant keys

`duplicate_dict_keys` misses Python-accepted literal constant keys such as
unary-plus numbers (`{+1: "a", 1: "b"}`) and constant/nested tuples
(`{(1, 2): ..., (1, 2): ...}`), returning `[]`.

Recognize all literal constant keys Python accepts (unary plus/minus numbers
and constant/nested tuples), ignoring computed/unhashable keys and preserving
negative/None-key findings.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
