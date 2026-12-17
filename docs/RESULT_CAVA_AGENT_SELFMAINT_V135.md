# RESULT: Cava Agent self-maintenance gate v135 - 0/1

Status 2026-12-17: v135 failed **0/1** in the VPS-relayed bounded unattended session (v132-v150; `threshold 0`, `max-failures 2`). Model failure; the task is consumed. No capability claim follows.

- Base commit: `273fec15`; `gate_loop --validate` reported `verdict: ok` before the run.
- Selector: `src/atomzero/instruction_check.py:sentences:find:SENTENCE_RE.split(text or "")`.
- Hidden test: human-authored from the prepared candidate in `data/cava_selfmaint_v135/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 238.7 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Errors: ValueError: empty region block; ValueError: empty region block
- Decision: record **0/1**; do not reuse this task.
- Real-issue tally after v135: **68/113**

Artifacts: `data/cava_selfmaint_v135/results/`.
