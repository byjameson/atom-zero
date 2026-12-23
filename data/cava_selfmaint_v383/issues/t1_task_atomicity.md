# self_code._ast_code_findings bare except missed

In `src/atomzero/self_code.py`, ast.ExceptHandler.type is None for a bare except:, so names is empty and broad_exception findings miss the broadest handler form.

Flag `handler is None` in addition to `names & _BROAD_EXCEPTIONS`.
