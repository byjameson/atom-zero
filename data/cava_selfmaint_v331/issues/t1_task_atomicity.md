# tool_planner._extract_json descends into nested 'steps' objects

In `src/atomzero/tool_planner.py`, `_extract_json` scans every `[`/`{` position and `json.loads`/raw_decode accepts nested objects, so provider payload `{'outer': {'steps': [{'tool':'time'}]}}` yields the nested `{'steps': ...}` object and `propose_plan` accepts it; list-wrapped `[{'steps': ...}]` is also accepted.

`_extract_json` must not descend into an already-decoded JSON value to find nested 'steps' objects; only top-level plan objects/plain step lists/prose/fenced JSON keep existing behavior.
