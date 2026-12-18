# RESULT: Cava Agent self-maintenance gate v157 - 1/1

Status 2026-12-18: v157 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The real fix
passed. No capability claim follows.

- Base commit: `169e46d0`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/teacher_verification.py:_read_json:find:raw = sys.stdin.read()`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v157/hidden/test_t1.py` (2 tests: a BOM on stdin is
  accepted, plain stdin still works).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://arrived-penn-satisfaction-spec.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 64.9 s; model calls 2, edit steps 1, `diff_lines: 13`.
- Trace: baseline `1 failed, 1 passed`. The edit decodes stdin through
  `utf-8-sig` (`read().encode('utf-8').decode('utf-8-sig')`), and the hidden
  suite reported `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix (`lstrip("\ufeff")`) is applied to
  `src/atomzero/teacher_verification.py` with a regression test in
  `tests/test_teacher_verification.py`.
- Real-issue tally after v157: **80/135** (v156 79/134, v157 1/1).

Artifacts: `data/cava_selfmaint_v157/results/`.
