# V2-T2 - packet check breakdown

Add `check_breakdown(packet)` to `src/atomzero/agent_bridge.py` and show it in
`render_markdown(packet)`.

## Behavior

- Validate `packet["checks"]` like the module does: a non-empty list of
  supported `kind:target` strings (`pytest:`, `aisc:`, `manual:`); otherwise
  raise `ValueError`.
- Return exactly `{"total": int, "pytest": int, "aisc": int, "manual": int}`.
- `render_markdown` gains a `Check breakdown` line with the same counts.
- Do not change `build_task_packet` output.

Run `python -m pytest tests/test_cava_v2_t2.py -q`.
