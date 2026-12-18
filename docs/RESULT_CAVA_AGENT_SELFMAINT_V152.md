# RESULT: Cava Agent self-maintenance gate v152 - 1/1

Status 2026-12-18: v152 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The real fix
passed. No capability claim follows.

- Base commit: `b8afd283`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/agent_bridge.py:main:find:if args.json:`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v152/hidden/test_t1.py` (2 tests: a cp1254 stdout does
  not crash and receives UTF-8 bytes, a normal stdout still prints the JSON).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://sox-auto-states-revision.trycloudflare.com`, `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 73.8 s; model calls 2, edit steps 1, `diff_lines: 22`.
- Trace: baseline `1 failed, 1 passed`. The edit wraps both output branches in
  `try/except UnicodeEncodeError` and writes UTF-8 bytes to
  `sys.stdout.buffer` on failure; the hidden suite reported `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to
  `src/atomzero/agent_bridge.py` with a regression test in
  `tests/test_agent_bridge.py`.
- Real-issue tally after v152: **76/130** (v151 75/129, v152 1/1).

Artifacts: `data/cava_selfmaint_v152/results/`.
