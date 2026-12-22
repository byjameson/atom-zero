# Pre-registration: Cava Agent self-maintenance gate v284

Frozen 2026-12-22, before the v284 hidden test package is committed and before
any run. v1-v282 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-25 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `ccea9bc7`.
- Selector: `--replace-region src/atomzero/research_queue.py:ResearchQueue._load:lines:95:99`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_research_queue_load_non_utf8_queue_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### research_queue.ResearchQueue._load leaks UnicodeDecodeError for non-UTF-8 queue files

`_load` catches `(OSError, json.JSONDecodeError)` but not `UnicodeDecodeError` from `read_text(encoding="utf-8-sig")`, so a UTF-16 or invalid-UTF-8-bytes queue file crashes construction with raw `UnicodeDecodeError` instead of raising `ResearchQueueError`.

`ResearchQueue._load` must catch `UnicodeDecodeError` together with read/JSON errors and raise `ResearchQueueError("cannot read research queue: ...")` without modifying the file, while preserving valid UTF-8/BOM loading, missing-file empty queue, deep-copy behavior, and existing malformed-JSON/non-list/non-object-entry errors.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
