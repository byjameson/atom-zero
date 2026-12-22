# RESULT: Cava Agent self-maintenance gate v277 - 0/1

Status 2026-12-22: v277 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first edit
replaced the two-line branch with a placeholder comment, deleting
`docs = _state.get("docs")`; hidden regressed from baseline 5 failed / 6 passed
to 7 failed / 4 passed. The repair returned empty fence noise rejected as
`ValueError: empty region block`; final hidden stayed 7 failed / 4 passed with
`diff_lines: 14`. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `4c6ab6ac` (package commit `8432081b`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 6 passed,
  reference hidden 11 passed, selector resolved `(4967, 4968)` 2 lines, targeted
  `tests/test_chat_server*.py` 77 passed).
- Selector: `--replace-region
  src/atomzero/chat_server.py:Handler.do_POST:lines:4967:4968` (search route
  branch). Contract: `Handler.do_POST` must dispatch POST
  `/v1/documents/search` using the parsed URL path (`route`) so valid query
  strings still run document search, while preserving query-less search, auth,
  invalid-JSON and unknown-route behavior.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v277/hidden/test_t1.py` (query-string paths/filters/
  empty result not generation; query-less search, unknown route with query,
  invalid/non-object JSON, no docs, API-key auth controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://joins-pickup-jane-logs.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 340.7 s; wall 355.9 s (run summary 364.7 s); model calls 3,
  edit steps 2, `diff_lines: 14`, errors `["ValueError: empty region block"]`.
- Trace: baseline `6 passed, 5 failed`; plan; edit replaced branch with
  placeholder comment deleting docs lookup -> `4 passed / 7 failed`; repair
  empty fence noise rejected `empty region block`; final `4 passed / 7 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`if route == "/v1/documents/search":`) applied
  to `src/atomzero/chat_server.py`; hidden tests placed in NEW separate file
  `tests/test_chat_server_query_route.py`; targeted
  `tests/test_chat_server.py tests/test_chat_server_docs.py
  tests/test_chat_server_improvement_ledger_unicode.py
  tests/test_chat_server_resolve_adapter.py tests/test_chat_server_query_route.py`
  **88 passed** (11 hidden).
- Real-issue tally after v277: **121/255** (v276 121/254, v277 0/1).

Artifacts: `data/cava_selfmaint_v277/results/`.
