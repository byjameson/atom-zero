# RESULT: Cava Agent self-maintenance gate v102 - 0/1

Status 2026-12-16: v102 failed **0/1** in the VPS-relayed bounded unattended
session (v102-v104; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `c34aac90`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/instruction_verifier.py:main:find:report = {}`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v102/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 276.8 s, gate 283.1 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors both times `ValueError: empty region block`,
  `diff_lines: 0`.
- Failure mode: the first model output was a long run of empty fenced blocks
  instead of statements; the repair returned system-prompt fragments wrapped
  in empty fences. Both blocks were empty after region extraction, so nothing
  was applied and the hidden tests stayed failed.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/instruction_verifier.py` (define
  `ROOT = Path(__file__).resolve().parents[2]` before `report = {}`) and
  regression test `test_instruction_verifier_main_resolves_repo_root` added
  to `tests/test_real_issue_regressions.py`. Not a gate pass.
- Real-issue tally after v102: **53/80** (v99-v101 53/79, v102 0/1).

Artifacts: `data/cava_selfmaint_v102/results/`.
