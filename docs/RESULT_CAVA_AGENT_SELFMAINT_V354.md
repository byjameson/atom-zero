# RESULT: Cava Agent self-maintenance gate v354 - 1/1 PASS

Status 2026-12-23: v354 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit had a region parse error; the repair edit checked every match and all 6 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `0a28e8c4` (package commit `849b1c1f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/hard_harm.py:hard_harm_category:lines:103:113`. Contract: `hard_harm_multi_match_awareness_shield`.
- Hidden tests: 6 collected tests in `data/cava_selfmaint_v354/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates15` / `cosmic-matrix-54` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 102.5 s; wall 145.1 s; model calls 3,
  edit steps 1, errors `['ValueError: region block does not parse: invalid syntax (<unknown>, line 1)']`.
- Trace: baseline 2 failed / 4 passed; first edit rejected by region parse error; repair edit iterated all HARD_HARM_RE matches (diff_lines 29) and passed 6/6.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/hard_harm.py`; hidden tests placed in
  NEW separate file `tests/test_hard_harm_multi_match_awareness_shield.py`.
- Targeted tests: `tests/test_hard_harm.py tests/test_hard_harm_multi_match_awareness_shield.py` **19 passed**
  (13 prior + 6 hidden).
- Real-issue tally after v354: **164/332**.

Artifacts: `data/cava_selfmaint_v354/results/`.
