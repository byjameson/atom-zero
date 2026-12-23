# RESULT: Cava Agent self-maintenance gate v409 - 1/1 FAIL

Status 2026-12-23: v409 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts failed with `SyntaxError: expected 'except' or 'finally' block (<unknown>, line 491)`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `f5163c74` (package commit `a82195ee`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/copy_tool.py:main:lines:491:491`.
  Contract: invalid UTF-8 in `--text-file` must print `error: could not read input file: ...` and return 2 like OSError; valid files/text, missing files and copy parsing stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v409/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates28` / `calm-comet-27` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 71.8 s; wall 107.0 s; model calls 3, edit steps 2, errors `["SyntaxError: expected 'except' or 'finally' block (<unknown>, line 491)", "SyntaxError: expected 'except' or 'finally' block (<unknown>, line 491)"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/copy_tool.py` (`except (OSError, UnicodeDecodeError)` around `read_text`); hidden tests placed in
  new separate file `tests/test_copy_tool_main_text_file_unicode_error.py`.
- Targeted tests: `tests/test_copy_tool*.py` **81 passed** (existing + 10 hidden).
- Real-issue tally after v409: **187/387**.

Artifacts: `data/cava_selfmaint_v409/results/`; session summary `tmp/unattended_v408_411.json` (stopped_reason `completed`, wall 477.3 s).
