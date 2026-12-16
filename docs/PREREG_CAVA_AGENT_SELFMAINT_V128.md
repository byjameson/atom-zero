# Pre-registration: Cava Agent self-maintenance gate v128

Frozen 2026-12-16, before the v128 hidden test package is committed and
before any run. v1-v127 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/verifier_pipeline.py:verify_prompt:find:candidates[chosen] == flat[chosen]`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### verify_prompt reports the wrong source after repair de-duplicates answers

`verify_prompt` in `src/atomzero/verifier_pipeline.py` runs deterministic
repairs over the flattened adapter answers and then reports which source
produced the chosen answer. `repair_candidates` appends repairs and drops exact
duplicates, so the repaired list is often shorter than the original flattened
list. The source check still indexes the original `flat`/`names` lists with the
position from the repaired list, so after a duplicate is removed an unchanged
answer is mislabelled: the CLI can print `[repair#1:...]` for an answer that
came from the `hard` adapter without any modification.

Replace the selected `if chosen < len(flat) ... else:` statement so an
unchanged candidate is attributed to the adapter that produced it even after
duplicates were removed, a genuinely repaired candidate stays labelled
`repair`, and retry answers keep their `json_retry`/`<kind>_retry` labels.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
