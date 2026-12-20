# RESULT: Cava Agent self-maintenance gate v196 - 0/1

Status 2026-12-20: v196 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
model edit applied a 31-line region change (tests failed, hidden moved from
baseline 3 passed / 1 failed to 2 passed / 2 failed), and the repair model
returned empty fence-only blocks rejected with `ValueError: empty region
block`. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `89a35c20` (package commit `be4a108d`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 1 failed / 3 passed,
  reference hidden 4 passed, selector span `(58,60)`, targeted
  `tests/test_timeline.py` 7 passed).
- Selector: `--replace-region
  src/atomzero/timeline.py:extract_timeline:lines:58:60` (complete
  statements; contract: `extract_timeline(source=...)` scans source-specific
  evidence via source_evidence + matching chunks deduped rather than only the
  capped first 5000 global chunks, preserving missing-source SourceNotFound
  and short-source behavior).
- Hidden tests: 4 tests in `data/cava_selfmaint_v196/hidden/test_t1.py`
  (source after generic chunk scan found with date/provenance; short source
  control; missing source raises SourceNotFound; unfiltered early timeline
  control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://characters-stickers-beach-remained.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 241.9 s; model calls 3, edit steps 2, `diff_lines: 31`,
  errors `[ValueError: empty region block]`.
- Trace: baseline `3 passed, 1 failed`; plan; model region edit applied
  (`edit passed: False`), hidden run dropped to `2 passed, 2 failed`; repair
  model returned empty fenced blocks, repair failed with
  `ValueError: empty region block`; final hidden report `2 passed / 2 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (source-specific evidence supplement for
  `extract_timeline`, same pattern as fixed `relations.extract_relations`) is
  applied to `src/atomzero/timeline.py`; the hidden tests are added to
  `tests/test_timeline.py` (11 passed).
- Real-issue tally after v196: **94/174** (v195 94/173, v196 0/1).

Artifacts: `data/cava_selfmaint_v196/results/`.
