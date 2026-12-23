# RESULT: Cava Agent self-maintenance gate v389 - 1/1 PASS

Status 2026-12-23: v389 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `726700d2` (package commit `08160be6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/escalation.py:summarize_growth:lines:497:503`.
  Contract: `escalation_summarize_growth_lowercase_z_timestamp` — the event validator and `_format_timestamp` accept lowercase `z` as UTC and normalize timestamps to canonical uppercase `Z`; `summarize_growth` must order events by actual instant and return the normalized `last_at`.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v389/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates23` / `noble-raven-9a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 59.6 s; wall 93.0 s; model calls 2, edit steps 1, errors `[]`, diff_lines 24.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/escalation.py`; hidden tests placed in
  NEW separate file `tests/test_escalation_summarize_growth_lowercase_z_timestamp.py`.
- Targeted tests: `tests/test_escalation*.py` **106 passed** (existing + 10 hidden).
- Real-issue tally after v389: **181/367**.

Artifacts: `data/cava_selfmaint_v389/results/`.
