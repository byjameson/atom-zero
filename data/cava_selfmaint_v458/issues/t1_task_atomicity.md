# tool_planner.propose_plan deep provider JSON recursion

In `src/atomzero/tool_planner.py`, `propose_plan()` calls `_extract_json(raw)` without a RecursionError guard; deeply nested provider JSON makes `json.JSONDecoder().raw_decode` raise RecursionError across the untrusted-provider boundary instead of ToolPlanError.

Deep provider JSON text (arrays/objects, in prose or steps) must raise ToolPlanError and never RecursionError; valid fenced/prose/direct plans, unknown tools/extra fields, invalid provider inputs and direct nested-object validation stay unchanged.
