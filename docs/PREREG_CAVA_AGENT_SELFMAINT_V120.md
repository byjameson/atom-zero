# Pre-registration: Cava Agent self-maintenance gate v120

Frozen 2026-12-16, before the v120 hidden test package is committed and
before any run. v1-v119 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/self_code.py:_ast_code_findings:find:owner = func.value`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Bare now()/today() call crashes the self-code audit

`_ast_code_findings` in `src/atomzero/self_code.py` classifies callables with
`name = func.id if isinstance(func, ast.Name) else (func.attr if
isinstance(func, ast.Attribute) else "")`. For a test file, the wall-clock
branch then runs:

```python
            if is_test and name in {"now", "today"}:
                owner = func.value
```

That lookup assumes the callable is an `ast.Attribute`. A bare `now()` or
`today()` call is an `ast.Name`, so `func.value` raises
`AttributeError: 'Name' object has no attribute 'value'`. Because
`audit_tree` calls `_ast_code_findings` for every Python file, one such call in
any `tests/` file aborts the whole repository audit instead of returning
findings.

Replace only the selected `owner = func.value` statement (base line 139,
selector needle `owner = func.value`) so the attribute value is read only when
`func` is an `ast.Attribute`, for example
`owner = func.value if isinstance(func, ast.Attribute) else None`. Preserve
the `owner` variable and the existing `owner_name` logic. `datetime.now()` and
`date.today()` on test paths must still produce the `wall_clock_test` finding,
while a bare `now()`/`today()` must be ignored without crashing. All other
finding kinds, line numbers, messages and evidence must stay unchanged. The
selected region is only this single assignment statement.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
