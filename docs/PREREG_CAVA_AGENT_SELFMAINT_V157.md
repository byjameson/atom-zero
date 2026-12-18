# Pre-registration: Cava Agent self-maintenance gate v157

Frozen 2026-12-18, before the v157 hidden test package is committed and
before any run. v1-v156 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/teacher_verification.py:_read_json:find:raw = sys.stdin.read()`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Piped JSON with a UTF-8 BOM is rejected

`_read_json` in `src/atomzero/teacher_verification.py` reads a file with
`encoding="utf-8-sig"`, which strips a UTF-8 BOM, but passes stdin to
`json.loads` raw. The same payload therefore succeeds with
`--answer-json file.json` and fails with `--answer-json -`
(`error: invalid JSON in stdin: Unexpected UTF-8 BOM`), which matters because
PowerShell pipes commonly carry the BOM.

Replace the selected `raw = sys.stdin.read()` statement so a leading BOM is
stripped from stdin exactly like the file path does. File input and the error
messages must stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
