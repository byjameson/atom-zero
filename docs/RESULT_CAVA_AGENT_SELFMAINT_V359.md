# RESULT: Cava Agent self-maintenance gate v359 - 1/1 PASS

Status 2026-12-23: v359 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit was rejected by hidden tests; the repair edit added strict integer validation and all 11 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `b9dc6cb2` (package commit `5a83b258`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/skills.py:_validate_skill:lines:82:86`. Contract: `skills_max_chunks_strict_integer`.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v359/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates16` / `lunar-comet-35` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 72.1 s; wall 101.3 s; model calls 3,
  edit steps 1, errors `[]`.
- Trace: baseline 8 failed / 3 passed; first edit failed hidden tests (3 failed / 8 passed); repair edit added strict integer validation (diff_lines 20) and passed 11/11.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/skills.py`; hidden tests placed in
  NEW separate file `tests/test_skills_max_chunks_strict_integer.py`.
- Targeted tests: `tests/test_skills.py + hidden` **76 passed** (existing + 11 hidden).
- Real-issue tally after v359: **167/337**.

Artifacts: `data/cava_selfmaint_v359/results/`.
