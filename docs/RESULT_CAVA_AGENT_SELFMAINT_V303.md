# RESULT: Cava Agent self-maintenance gate v303 - 1/1 PASS

Status 2026-12-22: v303 **passed 1/1** in the bounded unattended session on the
Lium RTX 4090 endpoint (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server,
SSH port-forwarded to `http://127.0.0.1:18001/generate`). The single model edit
fixed the targeted defect and all 10 hidden tests passed on the first attempt
with no repair round. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `804f59c6`; `gate_loop --validate` reported `verdict: ok`
  before the run (base hidden failed, reference hidden 10 passed, selector resolved).
- Selector: `--replace-region src/atomzero/jobs.py:JobSpec.validate:lines:104:105`. Contract: task `jobs_spec_input_hash_trailing_newline`.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v303/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 55.2 s; wall 75.5 s; model calls 2, edit steps 1, `diff_lines: 13`,
  errors `[]`.
- Trace: baseline failed; plan; one `replace_region` edit (`HEX64_RE.match(value.lower())` -> `HEX64_RE.fullmatch(value.lower())` so hashes with a trailing newline are rejected while 64-hex case-insensitive inputs remain accepted.).
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: Reference fix applied to `src/atomzero/jobs.py`; hidden tests placed in NEW separate file `tests/test_jobs_spec_input_hash_newline.py`.
- Targeted tests: tests/test_jobs.py tests/test_jobs_spec_input_hash_newline.py **50 passed** (40 prior + 10 hidden).
- Real-issue tally after v303: **137/281** (v302 136/280, v303 1/1 pass).

Artifacts: `data/cava_selfmaint_v303/results/`.
