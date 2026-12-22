# RESULT: Cava Agent self-maintenance gate v319 - 1/1 PASS

Status 2026-12-22: v319 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 15 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `b2a4d34e` (package commit `ea381203`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed, 8 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/web_research.py:_check_public:lines:70:74`.
  Contract: task `web_research_non_public_ip_blocking`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v319/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates3` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 55.1 s; wall 89.1 s; model calls 2, edit steps 1,
  `diff_lines: 15`, errors `[]`.
- Trace: model edit added `not ip.is_global or ip.is_multicast` rejection and
  non-public message (diff_lines 15); all 15 hidden tests passed on first
  attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/web_research.py`; hidden
  tests placed in NEW separate file
  `tests/test_web_research_non_public_ip_blocking.py`.
- Targeted tests: `tests/test_web_research_content_type_case.py
  tests/test_web_research_non_public_ip_blocking.py` **23 passed** (8 prior +
  15 hidden).
- Real-issue tally after v319: **148/297** (v318 147/296, v319 1/1 pass).

Artifacts: `data/cava_selfmaint_v319/results/`.
