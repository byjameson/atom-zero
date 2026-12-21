# RESULT: Cava Agent self-maintenance gate v240 - 0/1

Status 2026-12-21: v240 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
For the `--replace-region ...:lines:285:302` selector both the first model
output and the repair round emitted 1,200 characters of repeated fenced python
openers with no replacement statements; both raised `ValueError: empty region
block`, hidden stayed at baseline 3 passed / 4 failed (`diff_lines: 0`). The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `b38e3017` (package commit `9634dc23`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 3 passed,
  reference hidden 7 passed, selector resolved `(285, 302)` 18 lines, targeted
  `tests/test_reliability.py` 40 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/reliability.py:summarize:lines:285:302` (per-source rounding/
  status through totals rounding/status). Contract: `reliability.summarize`
  must compute the `status` of each source and the totals from the same
  rounded `support_ratio` it reports, so a displayed ratio at or above 0.75 is
  `reliable` and at or above 0.4 is `mixed` (and below thresholds lower),
  while preserving exact threshold, weighted-weak and filtering behavior.
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v240/hidden/test_t1.py` (reliable boundary .74995
  -> .75 reliable; mixed boundary .399999 -> .4 mixed; totals/status match
  reported ratio both boundaries; controls for exact thresholds/weighted weak,
  min_observations filtering/totals, invalid inputs).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://pet-chairman-adipex-vcr.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 307.2 s; model calls 3, edit steps 2, `diff_lines: 0`;
  errors `["ValueError: empty region block", "ValueError: empty region
  block"]`.
- Trace: baseline `3 passed, 4 failed`; plan; first model raw 1,200 chars of
  repeated fenced openers; edit raised empty region block; repair raw repeated
  fence noise; repair raised empty region block; final hidden `3 passed,
  4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`row["status"] = _status(row[
  "support_ratio"])` and `totals["status"] = _status(totals[
  "support_ratio"])`) is applied to `src/atomzero/reliability.py`; the 7
  hidden tests are appended to `tests/test_reliability.py` (**47 passed**).
- Real-issue tally after v240: **110/218** (v239 110/217, v240 0/1).

Artifacts: `data/cava_selfmaint_v240/results/`.
