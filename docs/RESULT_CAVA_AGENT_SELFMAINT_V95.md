# RESULT: Cava Agent self-maintenance gate v95 - 1/1

Status 2026-12-16: **v95 PASSED 1/1** in the VPS-relayed bounded unattended
session (v93-v95; `threshold 0`, `max-failures 2`).

- Base commit: `5d7deb0b`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `src/atomzero/timeline.py:extract_timeline:find:key = (event["source"], event["date"], event["text"])`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v95/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 159.7 s, gate 164.9 s; model calls 2 (plan + edit), edit
  steps 1, errors none.
- Model fix: `extract_timeline` dedup key includes `event["page"]` and
  `event["section"]` in addition to source, date and text. Both hidden tests
  passed on the first edit.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/timeline.py` and regression test
  `test_timeline_dedup_keeps_page_and_section_provenance` added to
  `tests/test_real_issue_regressions.py`; targeted tests 144 passed.
- Real-issue tally after v95: **49/73** (v94 1/1 -> 48/72, v95 1/1 -> 49/73).

Artifacts: `data/cava_selfmaint_v95/results/`.
