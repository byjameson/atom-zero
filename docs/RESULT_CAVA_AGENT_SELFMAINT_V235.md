# RESULT: Cava Agent self-maintenance gate v235 - 1/1 passed

Status 2026-12-21: v235 **passed 1/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
On the first edit the model returned a `while any(marker in content ...)`
loop re-scanning all three markers until none reconstruct; all hidden tests
passed with no repair. The real reference fix is applied to the product. No
capability claim follows from this single maintenance gate.

- Base commit: `88922fe2` (package commit `3e9b2a45`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 4 passed,
  reference hidden 8 passed, selector resolved `(4012, 4015)` 4 lines, targeted
  `tests/test_chat_server.py tests/test_prompt_markers.py` 6 passed before
  hidden append).
- Selector: `--replace-region
  src/atomzero/chat_server.py:chat_prompt:lines:4012:4015` (marker-strip
  comments and single-pass for loop). Contract: `chat_prompt` must strip all
  control markers (`<|user|>`, `<|assistant|>`, `<|end|>`) from message content
  until none can be reconstructed, while preserving normal prompt formatting,
  role tags, last-8-turn slicing and empty fallback.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v235/hidden/test_t1.py` (4 nested marker cases
  user/assistant/end/double-nested asserting only role tags remain and content
  word preserved; controls for plain prompt format, simple marker removal,
  last-8-turn slicing/roles, empty messages and non-marker text preserved).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://dressed-professional-tuning-summit.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 96.7 s; model calls 2, edit steps 1, `diff_lines: 18`,
  `errors: []`.
- Trace: baseline `4 passed, 4 failed`; plan; model raw 214 chars returned
  `while any(marker in content for marker in (...)): for marker in (...):
  content = content.replace(marker, "")`; edit passed True and hidden tests
  reported `8 passed in 7.97s`; no repair steps.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (`markers = (...)` + `while any(marker in
  content for marker in markers): for marker in markers: content =
  content.replace(marker, "")`) is applied to `src/atomzero/chat_server.py`;
  the 8 hidden tests are appended to `tests/test_prompt_markers.py`
  (**14 passed** with `tests/test_chat_server.py`).
- Real-issue tally after v235: **110/213** (v234 109/212, v235 1/1).

Artifacts: `data/cava_selfmaint_v235/results/`.
