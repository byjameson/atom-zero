# RESULT: Cava Agent self-maintenance gate v301 - 1/1 PASS

Status 2026-12-22: v301 **passed 1/1** in the bounded unattended session on the
Lium RTX 4090 endpoint (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server,
SSH port-forwarded to `http://127.0.0.1:18001/generate`). The single model edit
fixed the targeted defect and all 10 hidden tests passed on the first attempt
with no repair round. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `804f59c6`; `gate_loop --validate` reported `verdict: ok`
  before the run (base hidden failed, reference hidden 10 passed, selector resolved).
- Selector: `--replace-region src/atomzero/skills.py:SkillRegistry.from_dir:lines:118:122`. Contract: task `skills_from_dir_non_utf8_skill_error`.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v301/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 79.8 s; wall 97.9 s; model calls 2, edit steps 1, `diff_lines: 13`,
  errors `[]`.
- Trace: baseline failed; plan; one `replace_region` edit (`except (OSError, json.JSONDecodeError)` -> `except (OSError, json.JSONDecodeError, UnicodeDecodeError)` in SkillRegistry.from_dir so non-UTF-8 skill files raise SkillError naming the file instead of leaking UnicodeDecodeError.).
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: `src/atomzero/skills.py` catches `UnicodeDecodeError` alongside `OSError`/`json.JSONDecodeError` and raises `SkillError(f"{path.name}: {exc}")`; hidden tests placed in NEW separate file `tests/test_skills_from_dir_non_utf8_error.py`.
- Targeted tests: tests/test_skills.py tests/test_skills_from_dir_non_utf8_error.py **75 passed** (65 prior + 10 hidden).
- Real-issue tally after v301: **135/279** (v300 134/278, v301 1/1 pass).

Artifacts: `data/cava_selfmaint_v301/results/`.
