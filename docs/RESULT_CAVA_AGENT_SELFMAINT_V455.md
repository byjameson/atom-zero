# RESULT: Cava Agent self-maintenance gate v455 - 1/1 PASS

Status 2026-12-24: v455 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates39`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit wrapped `json.loads(...)` in `load_profile()` with `try/except (json.JSONDecodeError, RecursionError)` raising `ValueError("answerability profile is nested too deeply")`, and all 9 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `e35e92f3` (package commit `7433f1f4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/answerability.py:load_profile:lines:290:291`.
  Contract: deeply nested profile JSON must raise `ValueError` so `load_profile()` and `AnswerabilityGate`/`answerability_gate_from_env` disable cleanly with an `invalid_profile` reason instead of crashing; valid profiles, malformed/non-object JSON, missing files and mode='off' stay unchanged.
- Hidden tests: 9 collected tests in `data/cava_selfmaint_v455/hidden/test_t1.py` (base 6 failed/3 passed; fixed 9 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates39` / `golden-matrix-51` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 57.7 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 18.
- Model diff: `try: profile_data = json.loads(...) except (json.JSONDecodeError,
  RecursionError) as e: raise ValueError("answerability profile is nested too
  deeply") from e`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/answerability.py`
  (`try: raw = json.loads(...) except RecursionError as exc: raise ValueError(
  "answerability profile is nested too deeply") from exc`); hidden tests placed
  in new separate file
  `tests/test_answerability_load_profile_deep_json_recursion.py`.
- Targeted tests: answerability pattern group (10 existing + 9 hidden)
  **126 passed**.
- Real-issue tally after v455: **206/430**.

Artifacts: `data/cava_selfmaint_v455/results/`; session summary `tmp/unattended_v452_455.json` (2/4 PASS, wall 427.9 s, stopped_reason `completed`).
