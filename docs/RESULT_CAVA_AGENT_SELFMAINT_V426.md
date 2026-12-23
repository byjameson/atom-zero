# RESULT: Cava Agent self-maintenance gate v426 - 1/1 FAIL

Status 2026-12-24: v426 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model added a numeric one-sentence regex `\b1[- ]?sentence\b` inside `_parse_one_sentence` (with a duplicated return line) but only allows zero/one separator, so hidden controls such as multiple spaces failed. `ValueError: edit produced no change` was also recorded on an attempt. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `471eec0e` (package commit `9b70bdae`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_parse_one_sentence:lines:219:219`.
  Contract: numeric `1 sentence`/`1-sentence` forms must parse as `one_sentence` with `max_words=35, single_line=True`; existing word forms, 2+/plural sentence counts, 21 sentences, empty/unrelated prompts stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v426/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates32` / `noble-raven-b6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 70.7 s; wall 99.3 s; model calls 3, edit steps 2, errors `["ValueError: edit produced no change"]`, diff_lines 14.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_verifier.py` (`_parse_one_sentence` also matches `\b1(?:-|\s+)sentence\b`); hidden tests placed in
  new separate file `tests/test_instruction_verifier_one_sentence_numeric.py`.
- Targeted tests: instruction verifier/check suites + `test_verifier_pipeline.py`, `test_real_issue_regressions.py` **305 passed** (existing + 12 hidden).
- Real-issue tally after v426: **193/404**.

Artifacts: `data/cava_selfmaint_v426/results/`; session summary `tmp/unattended_v424_427.json` (stopped_reason `too-many-failures`, wall 496.6 s).
