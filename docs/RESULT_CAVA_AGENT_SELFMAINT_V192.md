# RESULT: Cava Agent self-maintenance gate v192 - 0/1

Status 2026-12-20: v192 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
and repair returned a class-method `calculate(self, expression: str)` instead
of the top-level function, so edits were rejected with `signature changed`
(`diff_lines: 0`). The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `f7f46dca` (package commit `787a5346`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 2 passed,
  reference hidden 8 passed, targeted `tests/test_agent_runtime.py` 40
  passed).
- Selector: `--replace src/atomzero/agent_runtime.py:calculate` (top-level,
  lines 63-73; contract: validate evaluated value before stringifying, reject
  non-real/complex results and magnitude >10**12 including bare literals and
  unary expressions, while preserving valid arithmetic, 10**12 boundary,
  existing 9**9**9 rejection, and 1/0 ZeroDivisionError).
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v192/hidden/test_t1.py` (6 oversized literal/unary/
  parenthesized/binary cases; complex-result rejection; valid arithmetic and
  existing errors control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://certified-tickets-bumper-most.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 223.9 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `2 passed, 6 failed`; plan; model returned `def
  calculate(self, expression: str)` with custom tree eval, edit failed with
  `ValueError: signature changed`; repair model returned another
  `calculate(self, expression: str)`, repair failed with the same signature
  error; final hidden report stayed `2 passed / 6 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (reject non-real/bool values and
  `abs(value) > 10**12` in `calculate` before stringifying) is applied to
  `src/atomzero/agent_runtime.py`; the hidden tests are added to
  `tests/test_agent_runtime.py` (48 passed).
- Real-issue tally after v192: **93/170** (v191 93/169, v192 0/1).

Artifacts: `data/cava_selfmaint_v192/results/`.
