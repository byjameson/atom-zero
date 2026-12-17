# RESULT: Cava Agent self-maintenance gate v134 - 0/1

Status 2026-12-17: v134 failed **0/1** in the VPS-relayed bounded unattended session (v132-v150; `threshold 0`, `max-failures 2`). Model failure; the task is consumed. No capability claim follows.

- Base commit: `8a9eb4d1`; `gate_loop --validate` reported `verdict: ok` before the run.
- Selector: `src/atomzero/neural_embedder.py:NeuralReranker.embed:find:return torch.cat(rows, dim=0)`.
- Hidden test: human-authored from the prepared candidate in `data/cava_selfmaint_v134/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 69.6 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Errors: ValueError: shape check failed: final return/raise removed; ValueError: shape check failed: final return/raise removed
- Decision: record **0/1**; do not reuse this task.
- Real-issue tally after v134: **68/112**

Artifacts: `data/cava_selfmaint_v134/results/`.
