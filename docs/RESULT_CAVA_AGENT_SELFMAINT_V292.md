# RESULT: Cava Agent self-maintenance gate v292 - 0/1 FAIL

Status 2026-12-22: v292 **failed 0/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model edit
applied but kept the original first-boundary split, so its abbreviation/initial
regex ran only on the already-truncated first fragment and never matched; the
hidden failures were unchanged and repair produced no change. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `73465fce` (package commit `6546351f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed / 5 passed,
  reference hidden 13 passed, selector resolved `(100, 101)` 2 lines, targeted
  format_router tests 23 passed).
- Selector: `--replace-region src/atomzero/format_router.py:_one_sentence:lines:100:101`.
  Contract: `_one_sentence` must not split at common title abbreviations
  (Dr./Mr./Mrs./Ms./Prof./Sr./Jr./St./Vs./Etc.) or dot-separated initials
  (J. K., U.S.) when followed by a capitalized word; it must return the first
  real sentence, preserving normal splitting, lowercase e.g., decimals like
  3.14, the 35-word cap, missing final punctuation handling, and empty input.
- Hidden tests: 13 collected tests in
  `data/cava_selfmaint_v292/hidden/test_t1.py` (8 defect tests + 5 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://bean-vic-strip-priest.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 510.0 s; wall 534.3 s; model calls 3, edit steps 2,
  `diff_lines: 21`, errors `["ValueError: edit produced no change"]`.
- Trace: baseline `8 failed, 5 passed`; plan; model edit kept
  `parts = _SENTENCE_END.split(text, maxsplit=1); first = parts[0].strip()` and
  then searched `title_abbreviations`/`initials` inside `first` (already
  truncated to e.g. `Dr`), so the while loop never recovered the real sentence
  and duplicated the limit logic; hidden stayed `8 failed, 5 passed`; repair
  returned the same block and failed `ValueError: edit produced no change`;
  final hidden remained `8 failed, 5 passed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix (scan `_SENTENCE_END.finditer(text)` and skip
  boundaries whose prefix token matches title abbreviations or dot-separated
  initials, then strip) applied to `src/atomzero/format_router.py`; hidden
  tests placed in NEW separate file
  `tests/test_format_router_abbreviations.py`; targeted
  `tests/test_format_router.py tests/test_format_router_refusal_order.py
  tests/test_real_issue_regressions.py::test_format_router_opener_requires_word_boundary
  tests/test_format_router_abbreviations.py` **36 passed** (23 prior + 13
  hidden).
- Real-issue tally after v292: **129/270** (v291 129/269, v292 0/1 fail).

Artifacts: `data/cava_selfmaint_v292/results/`.
