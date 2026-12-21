# RESULT: Cava Agent self-maintenance gate v257 - 0/1

Status 2026-12-21: v257 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
model edit used `json.loads(..., parse_float=float, parse_int=int,
object_pairs_hook=_json_no_duplicates)` but did not reject non-standard JSON
constants, so hidden stayed at baseline 5 passed / 5 failed. The repair
returned a body using a top-level `math.isnan/isinf` scan over
`parsed.values()`, which was applied and worsened hidden to 2 passed / 8 failed
(duplicate-key/malformed/control paths broke); the second repair round
resubmitted the same body and was rejected (`ValueError: edit produced no
change`); final hidden stayed 2 passed / 8 failed. The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `34302722` (package commit `0f3e7f0c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 5 passed,
  reference hidden 10 passed, selector resolved `(421, 424)` 4 lines, targeted
  `tests/test_copy_tool.py` 34 passed).
- Selector: `--replace-region src/atomzero/copy_tool.py:parse_rendered:lines:421:424`
  (`json.loads` try/except block). Contract: `copy_tool.parse_rendered` must
  reject the non-standard JSON constants `NaN`, `Infinity` and `-Infinity`
  with `ValueError`, while preserving valid JSON object parsing, duplicate-key
  rejection, non-object rejection, malformed-JSON errors and KV/YAML parsing.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v257/hidden/test_t1.py` (NaN/Infinity/-Infinity at top
  level, nested and in list; valid/duplicate/non-object/escaped/finite
  controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://levels-actively-chicago-entertaining.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 142.2 s; wall 162.3 s (run summary 164.3 s); model calls 4,
  edit steps 2, `diff_lines: 17`, errors `["ValueError: edit produced no
  change"]`.
- Trace: baseline `5 passed, 5 failed`; plan; first raw used
  `parse_float=lambda x: float(x), parse_int=lambda x: int(x)` without
  constant rejection -> `5 passed, 5 failed`; repair added top-level
  `math.isnan/isinf` scan over `parsed.values()` -> `2 passed, 8 failed`;
  repeated repair body rejected no-change; final `2 passed, 8 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`parse_constant=` raising `ValueError` passed
  to `json.loads`) is applied to `src/atomzero/copy_tool.py`; hidden tests
  placed in NEW separate file `tests/test_copy_tool_json_constants.py`;
  targeted `tests/test_copy_tool.py tests/test_copy_tool_json_constants.py`
  **44 passed** (10 hidden).
- Real-issue tally after v257: **115/235** (v256 115/234, v257 0/1).

Artifacts: `data/cava_selfmaint_v257/results/`.
