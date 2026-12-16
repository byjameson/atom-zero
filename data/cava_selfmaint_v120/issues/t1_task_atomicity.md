# Bare now()/today() call crashes the self-code audit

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
