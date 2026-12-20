# RESULT: Cava Agent self-maintenance gate v200 - 0/1

Status 2026-12-20: v200 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
produced the semantically right replacement (`if mapping is None: mapping =
fit_isotonic(scores, labels)`) for all three functions, but each two-line
replacement expanded a one-line region and shifted subsequent fixed line
selectors; later edits hit shifted lines/outside functions/syntax errors and
repairs consumed the budget. Final hidden stayed 5 passed / 5 failed
(`diff_lines: 39`). The real reference fix is applied to the product; no
capability claim follows.

- Base commit: `b299a5cc` (package commit `8160bc4a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 5 passed,
  reference hidden 10 passed, three selector spans matched, targeted
  `tests/test_calibrate.py` 41 passed).
- Selectors: `--replace-region` on `metrics:lines:153:153`,
  `threshold_report:lines:195:195`, `recommend_threshold:lines:219:219`
  (contract: only `mapping=None` fits a default map; explicit falsy/malformed
  mappings raise ValueError; valid explicit mappings preserved).
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v200/hidden/test_t1.py` (explicit `{}` rejected by all
  three APIs; other falsy non-dicts parametrized; omitted/None control;
  explicit valid mapping control; malformed non-empty mapping controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://wars-diffs-dispatched-pink.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 220.1 s; model calls 10, edit steps 8, `diff_lines: 39`,
  errors include `ValueError: lines region outside function
  recommend_threshold: lines:219:220`, `ValueError: edit produced no change`,
  `SyntaxError: invalid syntax (line 197)`.
- Trace: baseline `5 passed, 5 failed`; plan; model emitted correct 2-line
  `if mapping is None` blocks for lines 153, 195, 219, but first edit
  expanded line 153 by +1, so later fixed selectors referenced wrong lines
  (`lines:219:220` outside function etc.); repair rounds looped and final
  hidden report stayed `5 passed / 5 failed`. Lesson: multi-target line
  selectors in one file must use selectors whose replacement keeps line
  count, or `--replace`/stable `find` selectors, or re-resolve line numbers
  after each line-changing edit.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (three `mapping = mapping or fit_isotonic`
  -> `if mapping is None: mapping = fit_isotonic`) is applied to
  `src/atomzero/calibrate.py`; the 10 hidden tests are added to
  `tests/test_calibrate.py` (51 passed).
- Real-issue tally after v200: **96/178** (v199 96/177, v200 0/1).

Artifacts: `data/cava_selfmaint_v200/results/`.
