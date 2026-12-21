# RESULT: Cava Agent self-maintenance gate v237 - 0/1

Status 2026-12-21: v237 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
For the `--replace-region ...:lines:42:43` selector the first model output was
1,200 characters of repeated fenced python openers with no statements, rejected
with `ValueError: empty region block`. The repair round emitted a 1,060-char
mispasted block that duplicated the function body and used an invalid
`isinstance(messages, (str, dict, tuple, list)) and len(messages) == 2`
branch, rejected with `IndentationError: unexpected indent (<unknown>, line
67)`. Hidden stayed at baseline 3 passed / 4 failed (`diff_lines: 0`). The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `bf70df25` (package commit `0da76617`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 3 passed,
  reference hidden 7 passed, selector resolved `(42, 43)`, targeted
  `tests/test_hf_backend.py tests/test_hf_chat.py` 10 passed before hidden
  append).
- Selector: `--replace-region
  src/atomzero/hf_backend.py:normalize_messages:lines:42:43` (`out` init and
  `for item in messages or []` loop header). Contract: `normalize_messages`
  must treat a top-level string, message dict or `(role, content)` pair as one
  message instead of iterating its characters, keys or tuple elements, while
  preserving list-based normalization and empty input handling.
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v237/hidden/test_t1.py` (4 parametrized top-level
  values string, dict, pair, dict with content parts; controls for
  None/empty inputs, mixed list normalization, None content and content parts
  in list).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://dressed-professional-tuning-summit.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 204.9 s; wall 225.8 s; model calls 3, edit steps 2,
  `diff_lines: 0`; errors `["ValueError: empty region block",
  "IndentationError: unexpected indent (<unknown>, line 67)"]`.
- Trace: baseline `3 passed, 4 failed`; plan; first model raw 1,200 chars of
  repeated fenced openers; edit rejected empty region block; repair raw 1,060
  chars `out: list[dict] = [] / if isinstance(messages, (str, dict, tuple,
  list)) and len(messages) == 2: role, content = messages ...` rejected
  IndentationError line 67; final hidden `3 passed, 4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`if isinstance(messages, str): messages =
  [messages] if messages.strip() else []; elif isinstance(messages, dict):
  messages = [messages]; elif isinstance(messages, tuple) and len(messages) ==
  2: messages = [messages]`) is applied to `src/atomzero/hf_backend.py`; the 7
  hidden tests are appended to `tests/test_hf_backend.py` (**17 passed** with
  `tests/test_hf_chat.py`).
- Real-issue tally after v237: **110/215** (v236 110/214, v237 0/1).

Artifacts: `data/cava_selfmaint_v237/results/`.
