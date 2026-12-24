# RESULT: Cava Agent self-maintenance gate v460 - 1/1 PASS

Status 2026-12-24: v460 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates41`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). After one rejected edit attempt (`region block does not parse`), the model edit changed unknown-key collection to `sorted(str(key) for key in set(data) - INPUT_KEYS)`, so non-string keys raise the documented ValueError, and all 10 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `7b89a93e` (package commit `d734089a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/teacher_verification.py:_payload:lines:312:315`.
  Contract: non-string unknown keys must raise the documented ValueError with stringified keys (never TypeError); valid payloads, missing answer/hits, non-mapping input and plain string-key error messages stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v460/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates41` / `lunar-comet-3d` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 78.1 s; model calls 3, edit steps 1, errors
  `["ValueError: region block does not parse: invalid syntax (<unknown>, line 1)"]`,
  diff_lines 13.
- Model diff: `unknown = sorted(str(key) for key in set(data) - INPUT_KEYS)`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/teacher_verification.py`
  (`sorted(..., key=str)` + `", ".join(map(str, unknown))`); hidden tests
  placed in new separate file
  `tests/test_teacher_verification_payload_nonstring_keys.py`.
- Targeted tests: teacher_verification group (4 existing + 10 hidden)
  **91 passed**.
- Real-issue tally after v460: **210/435**.

Artifacts: `data/cava_selfmaint_v460/results/`; session summary `tmp/unattended_v460_463.json` (3/4 PASS, wall 392.5 s, stopped_reason `completed`).
