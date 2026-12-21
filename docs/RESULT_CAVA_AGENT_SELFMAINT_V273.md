# RESULT: Cava Agent self-maintenance gate v273 - 0/1

Status 2026-12-22: v273 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first edit
replaced the selected tag-audit parsing block with only a `try: limit =
int(tokens[index]) except ...` snippet, losing the `limit` keyword branch and
the bare-decimal progression; hidden improved slightly from baseline 5 passed /
5 failed to 6 passed / 4 failed (valid numeric/keyword limit and trailing-word
controls still failed). The repair resubmitted the same body and was rejected
(`ValueError: edit produced no change`); final hidden stayed 6 passed / 4
failed. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `87f1f013` (package commit `21029361`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 5 passed,
  reference hidden 10 passed, selector resolved `(2086, 2097)` 12 lines,
  targeted `tests/test_agent_runtime.py` 56 passed).
- Selector: `--replace-region
  src/atomzero/agent_runtime.py:AgentSession._chat:lines:2086:2097` (tag-audit
  limit parsing block). Contract: the tag-audit parser in `AgentSession.chat`
  must only accept tokens `int()` can parse (decimal digits), returning its
  existing error replies for `isdigit()`-only characters such as U+00B2,
  U+00B3 and U+2460 instead of letting `ValueError` escape, while preserving
  valid `tag audit` commands and other chat routes.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v273/hidden/test_t1.py` (superscript/circled digits with
  limit and bare forms -> error replies; valid numeric/keyword limit, action
  filter, trailing word, help/time, plain text controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://charged-flex-spot-riders.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 219.9 s; wall 235.6 s (run summary 237.7 s); model calls 3,
  edit steps 2, `diff_lines: 30`, errors `["ValueError: edit produced no
  change"]`.
- Trace: baseline `5 passed, 5 failed`; plan; edit replaced block with try/int
  only -> `6 passed / 4 failed`; repair same body rejected no-change; final
  `6 passed / 4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`.isdecimal()` on both limit token checks)
  applied to `src/atomzero/agent_runtime.py`; hidden tests placed in NEW
  separate file `tests/test_agent_runtime_unicode_digits.py`; targeted
  `tests/test_agent_runtime.py tests/test_agent_runtime_unicode_digits.py`
  **66 passed** (10 hidden).
- Real-issue tally after v273: **120/251** (v272 120/250, v273 0/1).

Artifacts: `data/cava_selfmaint_v273/results/`.
