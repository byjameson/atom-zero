# RESULT: Cava Agent self-maintenance gate v170 - 1/1

Status 2026-12-19: v170 passed **1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`, HF token injected in the server cell). The real fix passed. No
capability claim follows.

- Base commit: `4e93746f`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/relations.py:relation_path:find:relations = data.get("relations", [])`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v170/hidden/test_t1.py` (1 test: a `capital_of` edge
  survives a crowd of 5002 `born_in` relations and is found in one hop).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://memphis-sphere-references-authorization.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 78.1 s; model calls 2, edit steps 1, `diff_lines: 16`.
- Trace: baseline `1 failed`. The edit replaced the single capped sorted list
  with a loop over `RELATION_NAMES` extracting each type separately; the
  hidden suite reported `1 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to `src/atomzero/relations.py`
  with a regression test in `tests/test_relations.py` (6 passed).
- Real-issue tally after v170: **88/148** (v169 87/147, v170 1/1).

Artifacts: `data/cava_selfmaint_v170/results/`.
