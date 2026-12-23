# RESULT: Cava Agent self-maintenance gate v437 - 1/1 PASS

Status 2026-12-24: v437 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates35`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit matched the intended fix (`except (json.JSONDecodeError, RecursionError)`) and all 12 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `5850a22d` (package commit `94fca59b`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/scoreboard.py:parse_benchmark_summary:lines:119:122`.
  Contract: deeply nested JSON must be handled like malformed JSON: use the text summary regex if present (last match), else raise `ValueError('no benchmark totals found in output')`; valid JSON, bool/range rejection, malformed fallback and non-string errors stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v437/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates35` / `zesty-eagle-70` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 62.2 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Model diff: `except json.JSONDecodeError:` -> `except (json.JSONDecodeError, RecursionError):`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/scoreboard.py`; hidden tests placed in
  new separate file `tests/test_scoreboard_parse_benchmark_summary_deep_json_recursion.py`.
- Targeted tests: scoreboard pattern group (5 files including 12 hidden) **101 passed** (mirror subset 88 passed + 1 environment-only git-repo failure both mirrors).
- Real-issue tally after v437: **196/413**.

Artifacts: `data/cava_selfmaint_v437/results/`; session summary `tmp/unattended_v436_439.json`.
