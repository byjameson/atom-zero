# RESULT: Cava Agent self-maintenance gate v291 - 1/1 PASS

Status 2026-12-22: v291 **passed 1/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single model
edit reordered the `FeedbackStore.stats` return dictionary so the reserved
`total` wins over status counts, and all 8 hidden tests passed on the first
attempt with no repair round. The real reference fix is applied to the
product. No capability claim follows.

- Base commit: `bbaa6a17` (package commit `4889be5e`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 4 passed,
  reference hidden 8 passed, selector resolved `(135, 135)` 1 line, targeted
  feedback tests 25 passed).
- Selector: `--replace-region src/atomzero/feedback.py:FeedbackStore.stats:lines:135:135`.
  Contract: `FeedbackStore.stats()` must always keep the reserved aggregate
  `total` field equal to the number of stored feedback items, even when a
  persisted item has status literally `"total"` (status count expansion must
  not overwrite `total`), while counts for all normal/other statuses, empty
  stores and reloads of externally edited files remain unchanged.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v291/hidden/test_t1.py` (4 defect tests + 4 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://adams-utilization-enjoy-integrate.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 82.6 s; wall 101.5 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: baseline `4 failed, 4 passed`; plan; model edit returned
  `return {**counts, "total": len(items)}`; edit passed and hidden was `8
  passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/feedback.py`; hidden
  tests placed in NEW separate file
  `tests/test_feedback_stats_total_collision.py`; targeted
  `tests/test_feedback.py
  tests/test_bom_json_stores.py::test_feedback_store_reads_bom_json
  tests/test_real_issue_regressions.py::test_feedback_store_non_utf8_is_a_feedback_error
  tests/test_feedback_stats_total_collision.py` **33 passed** (25 prior +
  8 hidden).
- Real-issue tally after v291: **129/269** (v290 128/268, v291 1/1 pass).

Artifacts: `data/cava_selfmaint_v291/results/`.
