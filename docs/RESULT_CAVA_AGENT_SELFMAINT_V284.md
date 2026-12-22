# RESULT: Cava Agent self-maintenance gate v284 - 1/1 PASS

Status 2026-12-22: v284 **passed 1/1** in the bounded unattended session on the
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single
model edit added `UnicodeDecodeError` to the queue loader's catch tuple, and all
10 hidden tests passed on the first attempt with no repair round. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `ccea9bc7` (package commit `1d45029c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 6 passed,
  reference hidden 10 passed, selector resolved `(95, 99)` 5 lines, targeted
  `tests/test_research_queue.py` 22 passed).
- Selector: `--replace-region
  src/atomzero/research_queue.py:ResearchQueue._load:lines:95:99`. Contract:
  `ResearchQueue._load` must report unreadable/non-UTF-8 queue files
  (UTF-16/legacy encoding or invalid UTF-8 bytes) as the store's
  `ResearchQueueError` like other malformed index files, without modifying the
  file, while preserving valid UTF-8/BOM loading, missing-file empty queue, and
  existing malformed-JSON/non-list/non-object-entry errors.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v284/hidden/test_t1.py` (UTF-16 empty, invalid UTF-8,
  UTF-16 with entries, unchanged bytes; plus missing/BOM/deep-copy/malformed
  JSON/non-list/non-object/malformed-entry controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://blues-reach-citizen-namely.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 77.1 s; wall 92.3 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: baseline `4 failed, 6 passed`; plan; model edit returned a fenced
  try/except block adding `UnicodeDecodeError` to
  `except (OSError, json.JSONDecodeError, UnicodeDecodeError)`; edit passed
  and hidden was `10 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: the reference fix applied to `src/atomzero/research_queue.py`;
  hidden tests placed in NEW separate file
  `tests/test_research_queue_non_utf8.py`; targeted
  `tests/test_research_queue.py tests/test_research_queue_non_utf8.py`
  **32 passed** (22 prior + 10 hidden).
- Real-issue tally after v284: **124/262** (v283 123/261, v284 1/1 pass).

Artifacts: `data/cava_selfmaint_v284/results/`.
