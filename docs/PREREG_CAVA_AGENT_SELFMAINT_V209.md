# Pre-registration: Cava Agent self-maintenance gate v209

Frozen 2026-12-20, before the v209 hidden test package is committed and
before any run. v1-v208 tasks are not reused. This is a single-region gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `6a91d711` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/skills.py:_validate_recipe:lines:346:349` (complete name
  statements; top-level function `_validate_recipe`).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_skills_validate_recipe_name_type_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skills._validate_recipe accepts non-string recipe names

`_validate_recipe` computes `name = str(data.get("name", "")).strip()`, so
JSON recipe names `null`, numbers and booleans are coerced to strings and
pass the name regex; `ChainRecipeRegistry.from_skills_dir` accepts them.

Reject non-string recipe name values (null, numbers, booleans, lists/objects)
with `SkillError` while preserving whitespace trimming, valid string names,
duplicate detection, and all other recipe validation.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
