# RESULT: Cava Agent self-maintenance gate v492 - 1/1 PASS

Status 2026-12-24: v492 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates49`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model added an inverted-window check to `assess_validity()` raising ValueError before status classification, and all 12 hidden tests passed on the first edit. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `1fdb5deb` (package commit `cdc791ab`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/temporal.py:assess_validity:lines:79:86`.
  Contract: inverted window (`valid_until < valid_from`) raises ValueError
  identifying window ordering for any `as_of`; equal bounds remain valid on
  that day; normal valid/not_yet/expired/single-bound/undated windows, day
  counts and `filter_as_of` controls stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v492/hidden/test_t1.py` (base 7 passed/5 failed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates49` / `noble-fox-9c` (node zesty-raven-1c,
  91.224.44.223:40500, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 90.8 s (gate 112.7 s); model calls 2, edit steps 1, errors
  `[]`, diff_lines 15.
- Model diff: `if valid_from is not None and valid_until is not None and
  valid_until < valid_from: raise ValueError("valid_until must be greater
  than or equal to valid_from") elif ...` — hidden 12/12 passed on first edit.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: clean reference fix applied to `src/atomzero/temporal.py`;
  hidden tests placed in new separate file
  `tests/test_temporal_assess_validity_inverted_window.py`.
- Targeted tests (main, fix sonrası): temporal pattern group **35 passed**;
  combined audit83 targeted group **375 passed in 99.23s**.
- Real-issue tally after v492: **225/467**.

Artifacts: `data/cava_selfmaint_v492/results/`; session summary `tmp/unattended_v492_495.json` (3/4 PASS, wall 428.8 s, stopped_reason `completed`).
