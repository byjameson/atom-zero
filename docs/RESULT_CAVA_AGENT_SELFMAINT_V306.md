# RESULT: Cava Agent self-maintenance gate v306 - 0/1 FAIL

Status 2026-12-22: v306 **failed 0/1** in the bounded unattended session; the model did not produce a passing edit, so baseline/final hidden remained failing. The real reference fix is applied to the product. The skill packages are on Lium RTX 4090
(same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to
`http://127.0.0.1:18001/generate`). No capability claim follows.

- Base commit: `e2ccb7e8` (package commit `eb70aead`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 3 passed; reference hidden 11 passed).
- Selector: `--replace-region src/atomzero/skill_tools.py:parse_exact_skill:lines:182:186`. Contract: task `skill_tools_parse_huge_numeric_operand`.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v306/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 137.3 s; wall 167.4 s; model calls
  3, edit steps 2, `diff_lines: 0`,
  errors `['ValueError: empty region block', 'ValueError: empty region block']`.
- Trace: Both model/repair attempts returned empty fenced blocks (`ValueError: empty region block`, `ValueError: empty region block`); `diff_lines: 0`, final hidden stayed 3 passed / 8 failed (baseline 3 passed / 8 failed).
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: `src/atomzero/skill_tools.py` `parse_exact_skill` moves `int()` conversions inside the try and catches `(SkillToolError, ValueError, OverflowError)`, returning None for huge/malformed tokens; hidden tests placed in NEW separate file `tests/test_skill_tools_parse_huge_numeric_operand.py`.
- Targeted tests: tests/test_skill_tools.py tests/test_skill_tools_parse_huge_numeric_operand.py **27 passed** (16 prior + 11 hidden).
- Real-issue tally after v306: **138/284** (v305 138/283, v306 0/1 fail).

Artifacts: `data/cava_selfmaint_v306/results/`.
