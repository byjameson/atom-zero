# RESULT: Cava Agent self-maintenance gate v480 - 0/1 FAIL

Status 2026-12-24: v480 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates46`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit guarded the evidence loop with `isinstance(context, (list, tuple))` and dict-item filtering, but left `if plan.get("context"): lines.append("\nEvidence:")` before validation, so malformed non-empty contexts still emit an `Evidence:` header instead of plan text only; hidden tests failed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `2391250d` (package commit `3d6ffafc`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:render_plan:lines:1510:1514`.
  Contract: only list/tuple context items that are dicts may render evidence;
  non-iterable/dict/string contexts and non-dict items must be ignored without
  raising; valid single/multiple item formatting, tuple context, defaults and
  text coercion stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v480/hidden/test_t1.py` (base 6 failed/6 passed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates46` / `brave-matrix-a3` (RTX 4090, $0.27/h),
  SSH port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 104.5 s (session wall 142.5 s); model calls 4, edit steps 1,
  errors `[]`, diff_lines 22.
- Model diff: added `try: if isinstance(plan["context"], (list, tuple)): for
  item ... if isinstance(item, dict): ... except (TypeError, ValueError):
  pass`, but kept the prior `if plan.get("context"): lines.append("\nEvidence:")`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/briefing.py`
  (validate context/type before appending Evidence, keep only dict items);
  hidden tests placed in new separate file
  `tests/test_briefing_render_plan_context_types.py`.
- Targeted tests (main, fix sonrası): briefing pattern group **173 passed**
  (combined audit80 targeted group 747 passed in 71.23s).
- Real-issue tally after v480: **219/455**.

Artifacts: `data/cava_selfmaint_v480/results/`; session summary `tmp/unattended_v480_483.json` (2/4 PASS, wall 481.9 s, stopped_reason `completed`).
