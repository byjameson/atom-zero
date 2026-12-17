# RESULT: Cava Agent self-maintenance gate v140 - 0/1

Status 2026-12-17: v140 failed **0/1** in the VPS-relayed bounded unattended session (v132-v150; `threshold 0`, `max-failures 2`). Model failure; the task is consumed. No capability claim follows.

- Base commit: `5bbaaf11`; `gate_loop --validate` reported `verdict: ok` before the run.
- Selector: `src/atomzero/accepted_tools.py:load_tools:find:tools = {}`.
- Hidden test: human-authored from the prepared candidate in `data/cava_selfmaint_v140/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 245.1 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Errors: ValueError: empty region block; ValueError: empty region block
- Decision: record **0/1**; do not reuse this task.
- Real-issue tally after v140: **69/118**

Artifacts: `data/cava_selfmaint_v140/results/`.
