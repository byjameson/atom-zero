# RESULT: Cava Agent self-maintenance gate v150 - 0/1

Status 2026-12-17: v150 failed **0/1** in the VPS-relayed bounded unattended session (v132-v150; `threshold 0`, `max-failures 2`). Model failure; the task is consumed. No capability claim follows.

- Base commit: `1b9202c6`; `gate_loop --validate` reported `verdict: ok` before the run.
- Selector: `src/atomzero/conversation_memory.py:ConversationMemory.add_record:find:if state not in ALLOWED[type]:`.
- Hidden test: human-authored from the prepared candidate in `data/cava_selfmaint_v150/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 49.8 s; model calls 1, edit steps 2, `diff_lines: 0`.
- Errors: model request failed: Server disconnected without sending a response.; RuntimeError: model request failed: [WinError 10054] Varolan bir bağlantı uzaktaki bir ana bilgisayar tarafından zorla kapatıldı; RuntimeError: model request failed: [WinError 10054] Varolan bir bağlantı uzaktaki bir ana bilgisayar tarafından zorla kapatıldı
- Decision: record **0/1**; do not reuse this task.
- Real-issue tally after v150: **75/128**

Artifacts: `data/cava_selfmaint_v150/results/`.
