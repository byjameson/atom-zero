# RESULT: Cava Agent self-maintenance gate v137 - 0/1

Status 2026-12-17: v137 failed **0/1** in the VPS-relayed bounded unattended session (v132-v150; `threshold 0`, `max-failures 2`). Model failure; the task is consumed. No capability claim follows.

- Base commit: `273fec15`; `gate_loop --validate` reported `verdict: ok` before the run.
- Selector: `src/atomzero/chat_human.py:extract_facts:find:("name",`.
- Hidden test: human-authored from the prepared candidate in `data/cava_selfmaint_v137/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 186.6 s; model calls 3, edit steps 2, `diff_lines: 13`.
- Errors: ValueError: edit produced no change
- Decision: record **0/1**; do not reuse this task.
- Real-issue tally after v137: **68/115**

Artifacts: `data/cava_selfmaint_v137/results/`.
