# RESULT: Cava Agent self-maintenance gate v304 - 0/1 FAIL

Status 2026-12-22: v304 **failed 0/1** in the bounded unattended session; the model did not produce a passing edit, so baseline/final hidden remained failing. The real reference fix is applied to the product. The skill packages are on Lium RTX 4090
(same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to
`http://127.0.0.1:18001/generate`). No capability claim follows.

- Base commit: `e2ccb7e8` (package commit `eb70aead`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 5 passed; reference hidden 11 passed).
- Selector: `--replace-region src/atomzero/format_router.py:_arith:lines:71:75`. Contract: task `format_router_arith_operand_boundaries`.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v304/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 97.1 s; wall 116.1 s; model calls
  4, edit steps 2, `diff_lines: 23`,
  errors `['ValueError: edit produced no change']`.
- Trace: Model edit added digit/decimal adjacency guards (diff_lines 23) but repair produced no change (`ValueError: edit produced no change`); final hidden stayed 8 passed / 3 failed (baseline 6 passed / 5 failed).
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: `src/atomzero/format_router.py` `_arith` now rejects match spans adjacent to a digit or decimal point on the left/right while allowing a sentence-ending period; hidden tests placed in NEW separate file `tests/test_format_router_arith_operand_boundaries.py`.
- Targeted tests: tests/test_format_router.py tests/test_format_router_refusal_order.py tests/test_format_router_abbreviations.py tests/test_format_router_arith_operand_boundaries.py **46 passed** (35 prior + 11 hidden).
- Real-issue tally after v304: **137/282** (v303 137/281, v304 0/1 fail).

Artifacts: `data/cava_selfmaint_v304/results/`.
