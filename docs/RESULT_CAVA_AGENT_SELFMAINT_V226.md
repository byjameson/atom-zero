# RESULT: Cava Agent self-maintenance gate v226 - 0/1

Status 2026-12-21: v226 failed **0/1** in the bounded unattended session on
the fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. For the
`--replace-region ...:lines:894:905` selector the model emitted 1,200
characters of repeated `# Your replacement code here` placeholder fences with
no real statements. The applied comment-only region replacement removed the
existing exact-match threshold check (`diff_lines: 24`), so hidden tests
regressed from baseline 4 passed / 9 failed to 3 passed / 10 failed (the
below-exact-threshold / missing-exact control now failed); the repair round
returned an identical body rejected with `ValueError: edit produced no
change`, leaving final hidden 3 passed / 10 failed. The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `938aa457` (package commit `b59bf19c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed / 4 passed,
  reference hidden 13 passed, selector resolved `(894, 905)` 12 lines, targeted
  `tests/test_adapter_candidates.py` 33 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/adapter_candidates.py:promote_candidate:lines:894:905` (the
  exact-match threshold block). Contract: `promote_candidate` must validate
  both exact-match and key-copy rate thresholds/values as finite numbers in
  `[0,1]`, rejecting non-finite/out-of-range/missing/below-threshold values
  with `ValueError` without writing the active registry, while preserving
  optional thresholds, boundary equality, existing gate checks, and valid
  promotion records.
- Hidden tests: 13 collected tests in
  `data/cava_selfmaint_v226/hidden/test_t1.py` (8 parametrized invalid rate
  params: exact nan/inf/1.5, min exact nan, key 0.1, key nan/inf, min key nan;
  missing key-copy rate when threshold set; controls for valid boundary
  promotion, optional thresholds omitted, below/missing exact rejection,
  gate status/reasons/family_separation checks).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://tomorrow-tribes-rocket-boom.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (fresh endpoint warm).
- Wall time: task 312.9 s; model calls 3, edit steps 2, `diff_lines: 24`;
  errors `["ValueError: edit produced no change"]`.
- Trace: baseline `4 passed, 9 failed`; plan; first model raw 1,200 chars
  of repeated `# Your replacement code here` fences; region replacement
  removed the exact-threshold check -> hidden `3 passed, 10 failed`;
  repair model raw identical placeholder fences rejected no-change; final
  hidden `3 passed, 10 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (iterate over `("min_exact_match",
  "adapter_exact_match")` and `("min_key_copy_rate", "adapter_key_copy_rate")`,
  validate threshold/value as non-bool finite rates in [0,1], reject below
  threshold) is applied to `src/atomzero/adapter_candidates.py`; the 13 hidden
  tests are appended to `tests/test_adapter_candidates.py` (**46 passed**).
- Real-issue tally after v226: **105/204** (v225 105/203, v226 0/1).

Artifacts: `data/cava_selfmaint_v226/results/`.
