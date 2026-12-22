# RESULT: Cava Agent self-maintenance gate v298 - 0/1 FAIL

Status 2026-12-22: v298 **failed 0/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model and
repair returned repeated empty fenced blocks with no edit applied; hidden tests
stayed at baseline. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `ab56f5df` (package commit `52a06ffd`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 10 failed / 4 passed,
  reference hidden 14 passed, selector resolved `(4744, 4749)` 6 lines, targeted
  chat_server adapter tests 11 passed).
- Selector: `--replace-region
  src/atomzero/chat_server.py:Handler.do_GET:lines:4744:4749`. Contract:
  `Handler.do_GET` for `GET /v1/learning/adapters` must validate that
  `active_adapter_file` contains a JSON object with a string `path`; non-object
  JSON (list/null/number/string/bool), non-string path values, corrupt JSON,
  non-UTF-8 files and missing files must yield `active: ""` while valid history
  entries and valid active paths remain unchanged.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v298/hidden/test_t1.py` (10 defect tests + 4 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://applied-strand-generous-supervisor.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 350.5 s; wall 372.5 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `["ValueError: empty region block",
  "ValueError: empty region block"]`.
- Trace: baseline `10 failed, 4 passed`; plan; model raw output repeated empty
  fence markers with no block (`ValueError: empty region block`); repair
  repeated the same pattern and failed identically; final hidden remained
  `10 failed, 4 passed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix (parse payload with `(OSError,
  UnicodeDecodeError, json.JSONDecodeError)` handling, require dict payload
  and string path, else `active = ""`) applied to `src/atomzero/chat_server.py`;
  hidden tests placed in NEW separate file
  `tests/test_chat_server_active_adapter_validation.py`; targeted
  `tests/test_chat_server_docs.py::test_http_adapter_history_is_read_only
  tests/test_chat_server_resolve_adapter.py
  tests/test_chat_server_active_adapter_validation.py` **25 passed** (11 prior
  + 14 hidden).
- Real-issue tally after v298: **132/276** (v297 132/275, v298 0/1 fail).

Artifacts: `data/cava_selfmaint_v298/results/`.
