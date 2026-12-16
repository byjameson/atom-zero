# Pre-registration: Cava Agent self-maintenance gate v118

Frozen 2026-12-16, before the v118 hidden test package is committed and
before any run. v1-v117 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/aisc_coverage.py:evidence_files:find:lstrip("./")`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### evidence_files strips hidden-name and parent-relative path prefixes

`evidence_files` in `src/atomzero/aisc_coverage.py` extracts `.py` paths from
an AISC component's evidence text and normalizes Windows separators with
`match.replace("\\", "/")`. It then calls `.lstrip("./")`, which removes any
leading run of `.` and `/` characters rather than just a single `./` prefix.
As a result, evidence such as `.tools/check.py` becomes `tools/check.py`,
`.hidden.py` becomes `hidden.py`, and `../shared/tool.py` becomes
`shared/tool.py`. `component_coverage` then checks the wrong path and reports
real evidence as missing (or checks an unrelated file inside the project root).

Replace only the normalization step so separators still become `/`, but only a
leading `./` is removed as a path prefix. Leading dots that are part of hidden
file or directory names and parent-relative `../` prefixes must be preserved.
Keep the extraction regex, empty-evidence early return, deduplication, output
order and return type unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
