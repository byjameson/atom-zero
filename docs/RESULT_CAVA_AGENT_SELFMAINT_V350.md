# RESULT: Cava Agent self-maintenance gate v350 - 1/1 FAIL

Status 2026-12-23: v350 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model added `if len(word) == 2 and word[0].isalpha() and word[1] == ".": return True`, but `word` is the regex group before the trailing period, so only `len(word) == 1` (the reference fix) works; hidden tests stayed 4 failed / 2 passed and the repair produced no change (`ValueError: edit produced no change`). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `e3520763` (package commit `e87a7c16`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4-10 failed, reference
  hidden passed).
- Selector: `--replace-region src/atomzero/relations.py:_is_abbreviation_end:lines:73:79`. Contract: `relations_abbreviation_end_single_letter_initial`.
- Hidden tests: 6 collected tests in
  `data/cava_selfmaint_v350/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates14` / `brave-eagle-87` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 69.3 s; wall 96.8 s; model calls 3, edit steps 2,
  errors `['ValueError: edit produced no change']`.
- Trace: baseline 4 failed / 2 passed; first edit (diff_lines 14) used the wrong `len(word) == 2` condition, tests 4 failed / 2 passed; repair produced no change (same error); final 4 failed / 2 passed.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/relations.py`;
  hidden tests placed in NEW separate file `tests/test_relations_abbreviation_end_single_letter_initial.py`.
- Targeted tests: `tests/test_relations.py tests/test_relations_abbreviation_end_single_letter_initial.py` **16 passed** (10 prior + 6 hidden).
- Real-issue tally after v350: **160/328**.

Artifacts: `data/cava_selfmaint_v350/results/`.
