# RESULT: Cava Agent self-maintenance gate v185 - 0/1

Status 2026-12-20: v185 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
could not produce a usable fenced replacement block for `extract_relations`
on either attempt (`diff_lines: 0`). The real reference fix is applied to the
product. No capability claim follows.

- Base commit: `5eddd2cf`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `src/atomzero/relations.py:extract_relations`.
- Hidden tests: 2 tests in `data/cava_selfmaint_v185/hidden/test_t1.py`
  (relations beyond the first 50 chunks of a source are scanned; short
  source relation is still found).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://physician-hopes-encyclopedia-traveling.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 285.7 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 passed, 1 failed`; plan, model replace on
  `extract_relations`, then edit failed with
  `ValueError: no fenced block with the requested function`; repair model
  call returned the same class of failure on the repair edit, and final
  hidden report stayed `1 passed, 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (supplement `source_evidence(limit=50)`
  with matching rows from `docs.chunks(5000)`, deduped by
  source/page/section/chunk, so long sources are fully scanned while
  short/unknown-source behavior is unchanged) is applied to
  `src/atomzero/relations.py`; the two hidden tests are added to
  `tests/test_relations.py` (10 passed).
- Real-issue tally after v185: **91/163** (v184 91/162, v185 0/1).

Artifacts: `data/cava_selfmaint_v185/results/`.
