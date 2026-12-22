# RESULT: Cava Agent self-maintenance gate v312 - 1/1 PASS

Status 2026-12-22: v312 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit fixed the targeted defect
and all 14 hidden tests passed. The real reference fix is applied to
the product. No capability claim follows.

- Base commit: `55472fcd` (package commit `dd61c74a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 6 passed; reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/chat_human.py:ChatHuman.format_skill:lines:493:500`. Contract: task `chat_human_format_skill_count_boundary`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v312/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 83.2 s; wall 109.7 s; model calls
  2, edit steps 1, `diff_lines: 26`,
  errors `[]`.
- Trace: Model edit anchored the count regex with word boundaries and wrapped numeric target conversion in try/except returning None/fallback (diff_lines 26); all 14 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: `src/atomzero/chat_human.py` `ChatHuman.format_skill` requires a word boundary around `count ... to N` and catches numeric conversion errors returning None for huge targets; hidden tests placed in NEW separate file `tests/test_chat_human_format_skill_count_boundary.py`.
- Targeted tests: tests/test_chat_human.py tests/test_chat_human_format.py tests/test_chat_human_format_skill_count_boundary.py **28 passed** (14 prior + 14 hidden).
- Real-issue tally after v312: **143/290** (v311 142/289, v312 1/1 pass).

Artifacts: `data/cava_selfmaint_v312/results/`.
