# RESULT: Cava Agent self-maintenance gate v173 - 0/1

Status 2026-12-19: v173 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`, HF token injected in the server cell). The model iterated over the
`source_evidence` dict itself instead of its `data` list; the task is
consumed. No capability claim follows.

- Base commit: `199f0cca`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/relations.py:extract_relations:find:for item in docs.chunks(5000):`.
- Hidden test: 2 tests in `data/cava_selfmaint_v173/hidden/test_t1.py` (a
  source outside the 5000-chunk scan window is still scanned through
  `source_evidence`; an unknown source still raises `SourceNotFound`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://copyrighted-picnic-exhibit-sacrifice.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 229.3 s; model calls 3, edit steps 2, `diff_lines: 13`.
- Trace: baseline `1 failed, 1 passed`. The edit rewrote the loop header to
  `docs.source_evidence(source)` without indexing `["data"]`, so the loop
  received dict keys (strings) and the hidden suite stayed at `1 failed, 1
  passed`; the repair returned the same body and was rejected with
  `ValueError: edit produced no change`.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (`items =
  docs.source_evidence(source, limit=50)["data"]` when a source is requested
  and the store supports it, else `docs.chunks(5000)`) is applied to
  `src/atomzero/relations.py` with regression tests in
  `tests/test_relations.py` (8 passed).
- Real-issue tally after v173: **88/151** (v172 88/150, v173 0/1).

Artifacts: `data/cava_selfmaint_v173/results/`.
