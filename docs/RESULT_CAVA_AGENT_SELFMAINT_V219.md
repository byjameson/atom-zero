# RESULT: Cava Agent self-maintenance gate v219 - 0/1

Status 2026-12-20: v219 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model edit replaced `_clean_pages` with `if not isinstance(pages,
int): raise ...` (missing `isinstance(pages, bool)`), so bool inputs `True`
still passed; hidden tests improved from baseline 2 passed / 9 failed to
9 passed / 2 failed (`diff_lines: 19`). The repair round merged the range
check but kept the bool bug, and the next repair returned an identical body
rejected with `ValueError: no-op guard`; final hidden stayed 9 passed / 2
failed. The real reference fix is applied to the product. No capability
claim follows.

- Base commit: `ee2a0a14` (package commit `4312cbaf`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed / 2 passed,
  reference hidden 11 passed, selector resolved the 8-line function, targeted
  `tests/test_research_queue.py` 11 passed before hidden append).
- Selector: `--replace src/atomzero/research_queue.py:_clean_pages` (complete
  top-level function). Contract: `_clean_pages` must accept only actual `int`
  values in `1..5` and reject bools, floats, numeric strings, `None`/others
  with `ResearchQueueError` without writing a queue item, while preserving
  valid integer pages and range errors.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v219/hidden/test_t1.py` (6 parametrized non-integer
  `_clean_pages` rejections `[True, 1.9, 2.0, "2", " 3 ", 5.0]`, 3 queue.add
  coerced-page rejections asserting empty queue, valid integer pages control,
  invalid pages `(0, 6, -1, "abc", None, [], False, nan)` rejection control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://deadline-taught-patrick-efforts.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 120.9 s; model calls 4, edit steps 2, `diff_lines: 19`;
  errors `["ValueError: no-op guard: returned body is identical to the current
  function; change the failing condition instead of copying it"]`.
- Trace: baseline `2 passed, 9 failed`; plan; first model raw 299 chars
  returned a `_clean_pages` body omitting bool rejection; edit applied ->
  hidden `9 passed, 2 failed` (both `True` bool cases failed); repair 1 merged
  the range check but still accepted bools (`9 passed, 2 failed`); repair 2
  returned identical body rejected by no-op guard; final hidden `9 passed,
  2 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`if isinstance(pages, bool) or not
  isinstance(pages, int): raise ResearchQueueError("pages must be an
  integer")`) is applied to `src/atomzero/research_queue.py`; the 11 hidden
  tests are appended to `tests/test_research_queue.py` (**22 passed**).
- Real-issue tally after v219: **104/197** (v218 104/196, v219 0/1).

Artifacts: `data/cava_selfmaint_v219/results/`.
