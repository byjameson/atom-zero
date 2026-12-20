# RESULT: Cava Agent self-maintenance gate v209 - 0/1

Status 2026-12-20: v209 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
edited the selected name-validation region with a type check placed after the
`str(...)` coercion (so non-string names still passed), hidden tests stayed at
baseline 7 passed / 12 failed, and the repair round returned an unchanged
body rejected with `ValueError: edit produced no change` (`diff_lines: 13`).
The real reference fix is applied to the product. No capability claim follows.

- Base commit: `6a91d711` (package commit `65e00930`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 12 failed / 7 passed,
  reference hidden 19 passed, targeted skills+recipe 54 passed).
- Selector: `--replace-region
  src/atomzero/skills.py:_validate_recipe:lines:346:349` (complete name
  statements; lines `(346, 349)`). Contract: `skills._validate_recipe` must
  reject non-string recipe name values (null, numbers, booleans, lists/objects)
  with `SkillError` while preserving whitespace trimming, valid string names,
  duplicate detection, and all other recipe validation.
- Hidden tests: 19 collected tests in
  `data/cava_selfmaint_v209/hidden/test_t1.py` (6 parametrized non-string
  `_validate_recipe` rejections, 6 registry-load rejections, valid/trim/load
  control, 5 unchanged invalid string-name controls, steps/boolean control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://status-administrator-spouse-presentation.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` after 74 `URLError` polls.
- Wall time: task 162.0 s; model calls 3, edit steps 2, `diff_lines: 13`;
  errors `["ValueError: edit produced no change"]`.
- Trace: baseline `7 passed, 12 failed`; plan; first model output echoed the
  prompt and emitted `name = str(data.get("name", "")).strip()` followed by
  `if not isinstance(name, str): raise SkillError(...)` — always false after
  `str()` coercion; edit applied but hidden remained 7/12 failed; repair round
  returned the same post-coercion check and was rejected as no-change; final
  hidden `7 passed, 12 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix requires `raw_name = data.get("name")` to be
  a `str` before stripping, raising `SkillError("{path.name}: recipe name must
  be a string")` otherwise; applied to `src/atomzero/skills.py`. The 19 hidden
  tests are appended to `tests/test_skills.py` (65 collected tests); targeted
  `tests/test_skills.py` + `tests/test_skills_recipe_regression.py` +
  `tests/test_skills_recipe_ui_regression.py` **67 passed**.
- Real-issue tally after v209: **100/187** (v208 100/186, v209 0/1).

Artifacts: `data/cava_selfmaint_v209/results/`.
