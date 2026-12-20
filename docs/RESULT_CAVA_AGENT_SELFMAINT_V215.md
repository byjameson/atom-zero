# RESULT: Cava Agent self-maintenance gate v215 - 0/1

Status 2026-12-20: v215 failed **0/1** in the bounded unattended session on
the same live fresh Colab T4 endpoint exposed through a Cloudflare quick
tunnel. For the `--replace-region ...:lines:92:95` selector the model emitted
1,200 characters of repeated ```` ```python ```` fences with no usable
replacement statements; both the first edit and the repair round raised
`ValueError: empty region block`, hidden tests stayed at baseline 6 passed /
8 failed (`diff_lines: 0`). The real reference fix is applied to the product.
No capability claim follows.

- Base commit: `0d6f6c08` (package commit `0aed1b16`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed / 6 passed,
  reference hidden 14 passed, selector resolved `(92, 95)`, targeted
  `tests/test_feedback.py` 9 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/feedback.py:FeedbackStore.add:lines:92:95` (four-line
  `try: rating = int(rating) / except ...` coercion block). Contract:
  `FeedbackStore.add` must reject non-integer ratings (bool, float, numeric
  string, etc.) with `FeedbackError` without creating an item, while
  preserving valid `-1/0/1` ratings, duplicate detection, and approval rules.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v215/hidden/test_t1.py` (8 parametrized non-integer
  ratings `[True, False, 0.9, 1.9, -1.5, "1", "-1", "0"]` asserting
  `FeedbackError`, empty store and no file created; controls for valid integer
  `-1/0/1` stored as exact int, duplicate detection, negative-feedback
  correction/approval rule, out-of-range/non-numeric rejection).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://banners-high-upper-receptor.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 280.8 s; model calls 3, edit steps 2, `diff_lines: 0`;
  errors `["ValueError: empty region block", "ValueError: empty region
  block"]`.
- Trace: baseline `6 passed, 8 failed`; plan; first model raw was 1,200 chars
  of repeated fenced python openers (no statements); edit raised
  `empty region block`; repair model returned the same fence-only output;
  repair raised `empty region block`; final hidden `6 passed, 8 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (require
  `not isinstance(rating, bool) and isinstance(rating, int)`, otherwise raise
  `FeedbackError("rating must be an integer")`) is applied to
  `src/atomzero/feedback.py`; the 14 hidden tests are appended to
  `tests/test_feedback.py` (**23 passed**).
- Real-issue tally after v215: **104/193** (v214 104/192, v215 0/1).

Artifacts: `data/cava_selfmaint_v215/results/`.
