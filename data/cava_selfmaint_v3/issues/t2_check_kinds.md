# V3-T2 - check kinds

Add `check_kinds(packet)` to `src/atomzero/agent_bridge.py` and show it in
`render_markdown(packet)`.

## Behavior

- Validate `packet["checks"]` like the module does: a non-empty list of
  supported `kind:target` strings; otherwise raise `ValueError`.
- Return the sorted unique kinds, e.g. `["aisc", "manual", "pytest"]`.
- `render_markdown` gains a `Check kinds` line listing the same kinds.
- Do not change `build_task_packet` output.

Run `python -m pytest tests/test_cava_v3_t2.py -q`.
