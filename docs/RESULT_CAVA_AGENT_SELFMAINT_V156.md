# RESULT: Cava Agent self-maintenance gate v156 - 1/1

Status 2026-12-18: v156 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The real fix
passed. No capability claim follows.

- Base commit: `48f98ab4`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `src/atomzero/scoreboard.py:parse_aisc_summary:find:if counted > total:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v156/hidden/test_t1.py` (2 tests: an inconsistent
  summary is rejected, a consistent one is accepted).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://concord-over-prepared-arranged.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 58.2 s; model calls 2, edit steps 1, `diff_lines: 15`.
- Trace: baseline `1 failed, 1 passed`. The edit changed the check to
  `if counted != total:` with a clearer message, and the hidden suite
  reported `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to
  `src/atomzero/scoreboard.py` with a regression test in
  `tests/test_scoreboard.py`.
- Real-issue tally after v156: **79/134** (v155 78/133, v156 1/1).

Artifacts: `data/cava_selfmaint_v156/results/`.
