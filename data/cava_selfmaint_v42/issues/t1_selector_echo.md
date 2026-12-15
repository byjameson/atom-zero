# V42-T1 region blocks keep selector-echo lines

Repair the body extraction inside `extract_region_block` in
`research/cava_function_agent.py` (`find:body = textwrap.dedent(`).

## Current defect

When the model pastes the selector text into its replacement block (for
example `find:tasks = json.loads(...)`), the block is valid Python (a variable
annotation), so it parses and is applied. The v41 run corrupted a function this
way.

## Required behavior

- Lines whose stripped form starts with `find:` are removed from a region block
  before parsing.
- A block that contains only echo lines raises `ValueError` (empty region
  block).
- Legitimate statement blocks are unchanged.
- Only the body-extraction statement changes.

Run `python -m pytest tests/test_cava_v42_t1.py -q`.
