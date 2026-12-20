# RESULT: Cava Agent self-maintenance gate v221 - 0/1

Status 2026-12-21: v221 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
For the whole-function `--replace ...:_validate_entry` selector both the
model edit and the repair returned a `ToolRegistryError`/`ToolRegistry` class
snippet with a different/omitted `_validate_entry` signature (1,200-char
raws), rejected with `ValueError: signature changed`; hidden stayed at
baseline 4 passed / 11 failed (`diff_lines: 0`). The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `ab0fc4ce` (package commit `9201f797`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 11 failed / 4 passed,
  reference hidden 15 passed, selector resolved the 35-line function, targeted
  `tests/test_tool_registry.py` 6 passed before hidden append).
- Selector: `--replace src/atomzero/tool_registry.py:_validate_entry`
  (complete top-level function). Contract: `_validate_entry` and
  `ToolRegistry.from_dir` must require `name` to be a string and `version` to
  be a non-bool integer (raising `ToolRegistryError` otherwise), while
  preserving trimming, defaults, valid entries, status/triggers/code/hash
  validation, and malformed JSON/non-object rejection.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v221/hidden/test_t1.py` (4 non-string name params
  `[123, True, False, 0]`; 7 non-integer version params `[None, "x", True,
  False, 1.5, 3.0, "2"]`; controls for valid entries/defaults, invalid string
  names, status/triggers/code/hash validation, malformed JSON/non-object).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://deadline-taught-patrick-efforts.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 293.9 s; model calls 3, edit steps 2, `diff_lines: 0`;
  errors `["ValueError: signature changed", "ValueError: signature changed"]`.
- Trace: baseline `4 passed, 11 failed`; plan; first model raw 1,200 chars
  was a `class ToolRegistryError` + `class ToolRegistry` stub with
  `from_dir` implementation omitted; edit rejected `signature changed`;
  repair model raw 1,200 chars repeated class-stub format; repair rejected
  `signature changed`; final hidden `4 passed, 11 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (validate raw name is `str`, validate raw
  version is non-bool `int`, raise `ToolRegistryError` for both) is applied to
  `src/atomzero/tool_registry.py`; the 15 hidden tests are appended to
  `tests/test_tool_registry.py` (**21 passed**).
- Real-issue tally after v221: **104/199** (v220 104/198, v221 0/1).

Artifacts: `data/cava_selfmaint_v221/results/`.
