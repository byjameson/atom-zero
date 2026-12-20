# RESULT: Cava Agent self-maintenance gate v218 - 0/1

Status 2026-12-20: v218 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The model output contained two candidate blocks for the confidence region;
the applied edit used `if not math.isfinite(confidence): confidence = 0.5`
while `memory_extractor.py` imports only `json` and `re` (no `math`), so
every hidden test failed with `NameError` (0 passed / 15 failed,
`diff_lines: 13`). The repair round returned the same already-applied block
and was rejected with `ValueError: edit produced no change`; final hidden
stayed 0 passed / 15 failed. The real reference fix is applied to the
product. No capability claim follows.

- Base commit: `42184a43` (package commit `ee2a0a14`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 10 passed,
  reference hidden 15 passed, selector resolved `(85, 93)` 9 lines, targeted
  `tests/test_memory_extractor.py` 13 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/memory_extractor.py:parse_proposals:lines:85:93` (confidence
  extraction/float/min-max clamp block). Contract: `parse_proposals` must map
  non-finite confidence values to `0.5` while preserving valid finite
  rounding, finite out-of-range clamping (`1.4 -> 1.0`, `-0.4 -> 0.0`),
  bool/non-numeric fallback, dedupe, and `max_items`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v218/hidden/test_t1.py` (5 non-finite literals
  `NaN/Infinity/-Infinity/1e400/-1e400` fallback to 0.5 and finite; 7 finite
  clamping controls; bool/non-numeric/string controls; huge-integer and
  max_items controls; dedupe/closed-schema control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://deadline-taught-patrick-efforts.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 160.1 s; model calls 3, edit steps 2, `diff_lines: 13`;
  errors `["ValueError: edit produced no change"]`.
- Trace: baseline `10 passed, 5 failed`; plan; first model raw 767 chars
  contained a no-check block followed by a block using undefined
  `math.isfinite`; applied edit made hidden `0 passed, 15 failed` (output
  `15 failed in 1.12s`); repair model raw 387 chars repeated the same block
  with `math.isfinite`, rejected no-change; final hidden `0 passed, 15 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (after float conversion, if
  `not (confidence == confidence and abs(confidence) != float("inf"))` set
  `confidence = 0.5`) is applied to `src/atomzero/memory_extractor.py`; the
  15 hidden tests are appended to `tests/test_memory_extractor.py`
  (**28 passed**).
- Real-issue tally after v218: **104/196** (v217 104/195, v218 0/1).

Artifacts: `data/cava_selfmaint_v218/results/`.
