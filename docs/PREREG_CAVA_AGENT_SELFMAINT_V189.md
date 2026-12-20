# Pre-registration: Cava Agent self-maintenance gate v189

Frozen 2026-12-20, before the v189 hidden test package is committed and
before any run. v1-v188 tasks are not reused. This is a single-function gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict function semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `52028ed9` (the prereg commit that adds this
  package).
- Selector: `--replace src/atomzero/skills.py:_boolean` (top-level helper,
  lines 37-47).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_skills_boolean_skill_error_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one function edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skills._boolean raises ValueError instead of SkillError and crashes the CLI

In `src/atomzero/skills.py`, `_boolean` raises plain `ValueError` for invalid
boolean fields (`enabled`, `provider`, `use_context`, `carry_context`), while
every other skill validation failure raises `SkillError`. `SkillRegistry.from_dir`
and `ChainRecipeRegistry.from_skills_dir` leak a raw `ValueError`, and the
skills CLI `main` only catches `SkillError` around those calls, so malformed
skill or recipe JSON produces an uncaught traceback instead of the clean JSON
error with exit code 1.

Make `_boolean` raise `SkillError` for invalid boolean values while keeping
valid string booleans and existing validation behavior intact.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
