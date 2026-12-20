# Pre-registration: Cava Agent self-maintenance gate v205

Frozen 2026-12-20, before the v205 hidden test package is committed and
before any run. v1-v204 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit (current HEAD at package
  creation; recorded in `run_gate.py`).
- Selector: `--replace-region src/atomzero/skills.py:_validate_skill:lines:53:53`
  (complete assignment statement; top-level function).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_skills_validate_name_type_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skills._validate_skill coerces non-string names instead of rejecting them

`_validate_skill` computes `name = str(data.get("name", "")).strip()`, so
JSON `name` values `null`, numbers and booleans are coerced to strings and
pass the name regex; `SkillRegistry.from_dir` accepts them as valid names.

Reject non-string `name` values (null, numbers, booleans, lists/objects) with
`SkillError` while preserving whitespace trimming, valid string names,
duplicate detection, and all other skill validation.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
