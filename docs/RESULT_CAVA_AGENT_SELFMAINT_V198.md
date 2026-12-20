# RESULT: Cava Agent self-maintenance gate v198 - 0/1

Status 2026-12-20: v198 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
and repair returned fence-only empty region blocks and were rejected with
`ValueError: empty region block` (`diff_lines: 0`). The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `4a7e355d` (package commit `b966716f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 2 failed / 3 passed,
  reference hidden 5 passed, selector span `(333,336)`, targeted
  contradictions+claims 28 passed).
- Selector: `--replace-region
  src/atomzero/contradictions.py:extract_claims:lines:333:336` (complete
  statements; contract: `extract_claims(docs, source)` must find claims of a
  source indexed after the first 5000 global chunks via source-specific
  evidence merged with the generic scan, preserving missing-source error and
  short-source/fake-store behavior).
- Hidden tests: 5 tests in `data/cava_selfmaint_v198/hidden/test_t1.py`
  (late source claims found; compare_sources explicit late source; short
  source control; missing/empty source control; fake docs without
  source_evidence control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://chubby-fraction-graphics-marco.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 312.6 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `3 passed, 2 failed`; plan; model returned fence-only
  empty blocks, edit failed with `ValueError: empty region block`; repair
  model returned another empty fence block and repair failed identically;
  final hidden report stayed `3 passed / 2 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (source-specific evidence supplement for
  `extract_claims`, deduped with generic chunks scan) is applied to
  `src/atomzero/contradictions.py`; the hidden tests are added to
  `tests/test_contradictions.py` (33 passed across test_contradictions.py +
  test_claims.py).
- Real-issue tally after v198: **95/176** (v197 95/175, v198 0/1).

Artifacts: `data/cava_selfmaint_v198/results/`.
