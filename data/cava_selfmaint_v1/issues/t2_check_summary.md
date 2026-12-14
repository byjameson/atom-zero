# T2 - packet check summary

Add `check_summary(packet)` to `src/atomzero/agent_bridge.py` and show the
summary in `render_markdown(packet)`.

## Behavior

- Validate `packet["checks"]` exactly like the rest of the module: it must be a
  non-empty list of supported `kind:target` strings (`pytest:`, `aisc:`,
  `manual:`); otherwise raise `ValueError`.
- Return a dictionary with exactly:
  `{"total": int, "pytest": int, "aisc": int, "manual": int}`.
- `render_markdown` gains a `Check summary` line containing the same total and
  per-kind counts.
- Do not change `build_task_packet` output.

Run `python -m pytest tests/test_cava_t2.py -q`.
