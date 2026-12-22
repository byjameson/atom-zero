# RESULT: Cava Agent self-maintenance gate v274 - 0/1

Status 2026-12-22 (resumed day): v274 failed **0/1** in the bounded unattended
session on the live Colab T4 endpoint exposed through a Cloudflare quick
tunnel. The first edit switched to `content.split('\n')` but also wrapped each
`json.loads` in `try/except (ValueError, TypeError): continue`, silently
swallowing malformed JSON; hidden improved from baseline 5 failed / 6 passed to
10 passed / 1 failed (`test_control_malformed_json_still_raises_json_error`).
The repair resubmitted the same body and was rejected (`ValueError: edit
produced no change`); final hidden stayed 10 passed / 1 failed. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `52a245a6` (package commit `63986b02`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 6 passed,
  reference hidden 11 passed, selector resolved `(6444, 6447)` 4 lines, targeted
  `tests/test_chat_server.py tests/test_chat_server_docs.py` 56 passed).
- Selector: `--replace-region
  src/atomzero/chat_server.py:Handler._improvement_ledger:lines:6444:6447`
  (JSONL read loop). Contract: `Handler._improvement_ledger` must split JSONL
  only on `"\n"` so valid JSON records whose strings/keys contain Unicode line
  separators (`U+2028`, `U+2029`, `U+0085`) parse intact, while preserving
  normal/CRLF/blank-line/missing/malformed-file behavior.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v274/hidden/test_t1.py` (Unicode separators in string/
  key/nested; normal order/non-separator Unicode+escaped newline/blank lines/
  CRLF/missing/malformed controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://farmers-chemistry-forget-elsewhere.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 242.2 s; wall 257.6 s (run summary 269.0 s); model calls 3,
  edit steps 2, `diff_lines: 23`, errors `["ValueError: edit produced no
  change"]`.
- Trace: baseline `6 passed, 5 failed`; plan; edit split('\n') with try/except
  continue -> `10 passed / 1 failed` (malformed control); repair same body
  rejected no-change; final `10 passed / 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (replace `splitlines()` with `split("\n")`
  only, no exception swallowing) applied to `src/atomzero/chat_server.py`;
  hidden tests placed in NEW separate file
  `tests/test_chat_server_improvement_ledger_unicode.py`; targeted
  `tests/test_chat_server.py tests/test_chat_server_docs.py
  tests/test_chat_server_improvement_ledger_unicode.py` **67 passed**
  (11 hidden).
- Real-issue tally after v274: **120/252** (v273 120/251, v274 0/1).

Artifacts: `data/cava_selfmaint_v274/results/`.
