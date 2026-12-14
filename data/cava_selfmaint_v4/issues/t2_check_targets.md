# V4-T2 - check targets

Add `check_targets(packet)` to `src/atomzero/agent_bridge.py`.

## Behavior

- Validate `packet["checks"]` with the same rules the module already uses for
  task packets (`_check_entry`).
- Return the sorted, de-duplicated target strings: everything after the first
  `:` in each check, with surrounding whitespace removed.
- A missing, empty or non-list `checks` value raises `ValueError`; an
  unsupported prefix or a bad target also raises `ValueError`.
- Do not change `render_markdown` or the packet builder.

Run `python -m pytest tests/test_cava_v4_t2.py -q`.
