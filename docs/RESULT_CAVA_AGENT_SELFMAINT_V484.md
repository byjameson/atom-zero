# RESULT: Cava Agent self-maintenance gate v484 - 1/1 PASS

Status 2026-12-24: v484 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates47`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit stopped mapping ASCII `I` to dotless `ı` and folded both `I` and `İ` to `i`, and all 12 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `a3062f86` (package commit `e1daa2e7`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/safety.py:_tokens:lines:203:203`.
  Contract: ASCII I must lowercase to `i` so capitalized English semantic
  prompts match lowercase (hate/illegal/violence); dotted Turkish `İ` still
  folds to `i`; lowercase/benign/non-str/negation controls unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v484/hidden/test_t1.py` (base 6 failed/6 passed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates47` / `gentle-hawk-ae` (node eager-hawk-2d,
  105.30.48.146:20010, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 82.1 s (session wall 106.4 s); model calls 3, edit steps 1,
  errors `["ValueError: edit produced no change"]`, diff_lines 13.
- Model diff: `normalized = str(value or "").replace("I", "i").replace("İ",
  "i")` (instead of mapping I to `ı`).
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/safety.py`
  (`normalized = str(value or "").replace("\u0130", "i")`; `.lower()` maps
  ASCII I to i); hidden tests placed in new separate file
  `tests/test_safety_tokens_uppercase_ascii_i_semantic_bypass.py`.
- Targeted tests (main, fix sonrası): safety pattern group **145 passed**
  (combined audit81 targeted group 417 passed in 29.00s).
- Real-issue tally after v484: **222/459**.

Artifacts: `data/cava_selfmaint_v484/results/`; session summary `tmp/unattended_v484_487.json` (2/4 PASS, wall 425.6 s, stopped_reason `completed`).
