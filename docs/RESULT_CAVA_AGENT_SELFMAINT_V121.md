# RESULT: Cava Agent self-maintenance gate v121 - 1/1

Status 2026-12-16: **v121 PASSED 1/1** in the VPS-relayed bounded unattended
session (v120-v122; `threshold 0`, `max-failures 2`).

- Base commit: `3253d5b8`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector:
  `src/atomzero/tool_registry.py:ToolRegistry.save:find:if not str(folder):`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v121/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 273.8 s, gate 280.4 s; model calls 3 (plan + edit + repair),
  edit steps 1; first edit rejected with `ValueError: empty region block`, the
  repair applied, `diff_lines: 13`.
- Model fix: the dead `str(Path("."))` guard is replaced by a check on the raw
  configured/explicit directory string, so `ToolRegistry().save(entry)` raises
  `ToolRegistryError("no registry directory")` and writes nothing, while
  configured and explicit directory paths still save. All hidden tests passed
  after the repair.
- Decision: record **1/1 PASS**; task consumed.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/tool_registry.py` and regression test
  `test_tool_registry_save_without_directory_raises` added to
  `tests/test_real_issue_regressions.py`; targeted tests 156 passed.
- Real-issue tally after v121: **65/99** (v120 64/98, v121 1/1).

Artifacts: `data/cava_selfmaint_v121/results/`.
