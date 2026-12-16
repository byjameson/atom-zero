# Pre-registration: Cava Agent self-maintenance gate v121

Frozen 2026-12-16, before the v121 hidden test package is committed and
before any run. v1-v120 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/tool_registry.py:ToolRegistry.save:find:if not str(folder):`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### ToolRegistry.save writes into the current directory when no directory exists

`ToolRegistry.save` in `src/atomzero/tool_registry.py` begins with:

```python
        folder = Path(directory or self.directory).expanduser()
        if not str(folder):
            raise ToolRegistryError("no registry directory")
```

`Path("")` is the path `.`, and `str(Path("."))` is `"."`, which is always
truthy. The guard is therefore dead. Calling `ToolRegistry().save(entry)` with
neither a `directory` argument nor a configured directory silently creates
`<entry name>.json` in the process current working directory instead of
raising the intended `ToolRegistryError("no registry directory")`. This can
pollute or overwrite files in whatever directory the caller happens to be in.

Replace only the selected two-line guard (base lines 88-89, selector needle
`if not str(folder):`) so the raw directory value is checked before it is
converted to `Path`: raise `ToolRegistryError("no registry directory")` when
neither `directory` nor `self.directory` is a non-empty string/path. Preserve
`ToolRegistryError` and the existing entry validation, hash computation,
atomic temp-file replace, in-memory registry update and returned path. Saving
with an explicit directory or with `ToolRegistry(directory=...)` must still
write the JSON file and return its path. The selected region is only this
guard block.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
