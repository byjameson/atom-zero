# RESULT: Cava Agent self-maintenance gate v133 - 0/1

Status 2026-12-17: v133 failed **0/1** in the VPS-relayed bounded unattended session (v132-v150; `threshold 0`, `max-failures 2`). Model failure; the task is consumed. No capability claim follows.

- Base commit: `8a9eb4d1`; `gate_loop --validate` reported `verdict: ok` before the run.
- Selector: `src/atomzero/instruction_check.py:list_items:find:if len(pieces) == 2 and words(pieces[0]) and words(pieces[1]):`.
- Hidden test: human-authored from the prepared candidate in `data/cava_selfmaint_v133/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 97.5 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Errors: ValueError: collateral change: preserved region token missing: pieces, words; ValueError: collateral change: preserved region token missing: pieces, words
- Decision: record **0/1**; do not reuse this task.
- Real-issue tally after v133: **68/111**

Artifacts: `data/cava_selfmaint_v133/results/`.
