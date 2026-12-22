# RESULT: Cava Agent self-maintenance gate v309 - 1/1 PASS

Status 2026-12-22: v309 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 14 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `675035eb` (package commit `ef94a53f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 6 passed;
  reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/instruction_check.py:_word_forms:lines:67:72`.
  Contract: task `instruction_check_word_forms_sibilant_plural`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v309/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 59.2 s; wall 86.4 s; model calls 2, edit steps 1,
  `diff_lines: 28`, errors `[]`.
- Trace: model edit added -es sibilant plural forms and guarded the +s branch
  (diff_lines 28); all 14 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/instruction_check.py`
  (`_word_forms` adds `value + "es"` for sibilant endings and guards the +s
  branch); hidden tests placed in NEW separate file
  `tests/test_instruction_check_word_forms_sibilant_plural.py`.
- Targeted tests: `tests/test_instruction_verifier.py
  tests/test_instruction_repair.py tests/test_verifier_pipeline.py
  tests/test_instruction_check_word_forms_sibilant_plural.py` **154 passed**
  (140 prior + 14 hidden).
- Real-issue tally after v309: **140/287** (v308 139/286, v309 1/1 pass).

Artifacts: `data/cava_selfmaint_v309/results/`.
