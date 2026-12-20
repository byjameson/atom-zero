# RESULT: Cava Agent self-maintenance gate v206 - 0/1

Status 2026-12-20: v206 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
applied partial region edits that regressed hidden tests (baseline 3 passed /
3 failed -> 1 passed / 5 failed); the final repair returned the same block
and was rejected by the no-op guard (`ValueError: edit produced no change`).
The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `021e8af5` (package commit `4316fad5`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 3 passed,
  reference hidden 6 passed, selector span `(386,403)`, targeted
  doc_memory + jepa_doc_memory 60 passed).
- Selector: `--replace-region
  src/atomzero/doc_memory.py:dedupe_hits:lines:386:403` (complete statement
  block; contract: suppress identical chunks after whitespace/case
  normalization even for stopword-only chunks, keep distinct chunks, return
  [] for limit <= 0, preserve near-duplicate suppression, ordering,
  positive/None-limit behavior).
- Hidden tests: 6 tests in `data/cava_selfmaint_v206/hidden/test_t1.py`
  (stopword-only identical chunks suppressed; whitespace/case normalized
  duplicates suppressed; distinct stopword chunks kept; limit 0/negative
  returns empty; positive limit caps; near-duplicate/empty input controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://configured-inquiry-satisfy-inclusive.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 161.2 s; model calls 4, edit steps 2, `diff_lines: 32`,
  errors `[ValueError: edit produced no change]`.
- Trace: baseline `3 passed, 3 failed`; plan; model region edit applied
  (`edit passed: False`), hidden run dropped to `1 passed, 5 failed`; repair
  model returned a revised block applied (`repair_test 1 passed / 5
  failed`); next repair returned identical block rejected with
  `ValueError: edit produced no change`; final hidden report `1 passed /
  5 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (normalize chunk text for stopword-only
  duplicate checks; return [] when limit <= 0 before appending) is applied
  to `src/atomzero/doc_memory.py`; the hidden tests are added to
  `tests/test_doc_memory.py` (64 passed across test_doc_memory.py; 66 with
  test_jepa_doc_memory.py).
- Real-issue tally after v206: **99/184** (v205 99/183, v206 0/1).

Artifacts: `data/cava_selfmaint_v206/results/`.
