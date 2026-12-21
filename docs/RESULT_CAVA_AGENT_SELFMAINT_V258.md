# RESULT: Cava Agent self-maintenance gate v258 - 0/1

Status 2026-12-21: v258 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
attempts returned placeholder fenced code (`# Your replacement code here`) with
no statements, so the region edit failed with `IndentationError: expected an
indented block after function definition on line 104` twice; baseline and final
hidden stayed at 4 passed / 6 failed with `diff_lines: 0`. The real reference
fix is applied to the product. No capability claim follows.

- Base commit: `34302722` (package commit `0f3e7f0c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 4 passed,
  reference hidden 10 passed, selector resolved `(105, 121)` 17 lines, targeted
  `tests/test_instruction_verifier.py tests/test_verifier_pipeline.py` 95
  passed).
- Selector: `--replace-region
  src/atomzero/instruction_verifier.py:_parse_json_keys:lines:105:121`
  (JSON key scan loop). Contract: `instruction_verifier.parse_check` must
  recognize JSON instructions that specify a single key/field and return
  `("json_keys", {"keys": [...]})`, while preserving multi-key parsing, family
  precedence, and non-JSON prompts returning no `json_keys` rule.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v258/hidden/test_t1.py` (single-key prompts across
  name/title/stock/book; selector chooses/skips single-key candidates; controls
  for multi-key, family precedence and non-JSON prompts).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://levels-actively-chicago-entertaining.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 195.8 s; wall 213.4 s (run summary 215.5 s); model calls 3,
  edit steps 2, `diff_lines: 0`, errors `["IndentationError: expected an
  indented block after function definition on line 104 (<unknown>, line 111)",
  "IndentationError: expected an indented block after function definition on
  line 104 (<unknown>, line 111)"]`.
- Trace: baseline `4 passed, 6 failed`; plan; first raw repeated placeholder
  `# Your replacement code here` fences -> edit rejected IndentationError;
  repair same placeholder body rejected IndentationError; final hidden
  `4 passed, 6 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (fall back to single-key regex matches when
  `_KEY_RUN_RE` finds none and prompt mentions json) is applied to
  `src/atomzero/instruction_verifier.py`; hidden tests placed in NEW separate
  file `tests/test_instruction_single_json_key.py` (avoids
  `research.instruction_verifier` binding override in existing test file);
  targeted `tests/test_instruction_verifier.py
  tests/test_verifier_pipeline.py tests/test_instruction_single_json_key.py`
  **105 passed** (10 hidden).
- Real-issue tally after v258: **115/236** (v257 115/235, v258 0/1).

Artifacts: `data/cava_selfmaint_v258/results/`.
