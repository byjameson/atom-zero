# ToolRegistry.save writes into the current directory when no directory exists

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
