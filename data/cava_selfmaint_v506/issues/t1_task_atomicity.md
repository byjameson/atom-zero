# tool_registry._validate_entry provenance type

In `src/atomzero/tool_registry.py`, `_validate_entry()` never type-validates provenance: falsy non-dicts are silently coerced to {} via `dict(data.get('provenance') or {})`, while truthy non-dicts leak raw ValueError instead of ToolRegistryError.

Non-None non-dict provenance must raise ToolRegistryError from both ToolRegistry.save and from_dir; omitted/None provenance still defaults to {}; valid dict provenance round-trips and existing validation behavior stay unchanged.
