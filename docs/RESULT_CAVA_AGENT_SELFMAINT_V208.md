# RESULT: Cava Agent self-maintenance gate v208 - 0/1

Status 2026-12-20: v208 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
applied partial function edits that improved hidden tests from baseline
2 passed / 7 failed to 5 passed / 4 failed, then the final repair returned an
identical body rejected by the no-op guard (`ValueError: no-op guard`).
`diff_lines: 22`. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `e9fb809a` (package commit `22666cfa`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed / 2 passed,
  reference hidden 9 passed, targeted `tests/test_defect_scan.py` 16
  passed).
- Selector: `--replace src/atomzero/defect_scan.py:duplicate_dict_keys`
  (top-level whole function; contract: recognize all literal constant keys
  Python accepts — unary plus/minus numbers and constant/nested tuples —
  ignore computed/unhashable keys and preserve negative/None findings).
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v208/hidden/test_t1.py` (6 parametrized duplicate
  literal keys `+1`, `+1.5`, tuples/nested/negative tuples; negative/None
  control; unique/computed/unhashable control; scan_paths tagging control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://sas-gallery-enclosure-kijiji.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 313.7 s; model calls 4, edit steps 2, `diff_lines: 22`,
  errors `[ValueError: no-op guard: returned body is identical to the current
  function]`.
- Trace: baseline `2 passed, 7 failed`; plan; first model edit applied
  (`edit passed: False`), repair round 1 applied and hidden improved to
  `5 passed, 4 failed`; next repair returned identical function body,
  rejected with no-op guard; final hidden `5 passed / 4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (normalize literal dict keys via
  `ast.literal_eval` requiring hashable, supporting unary plus/minus and
  constant/nested tuples) is applied to `src/atomzero/defect_scan.py`; the
  hidden tests are added to `tests/test_defect_scan.py` (25 passed).
- Real-issue tally after v208: **100/186** (v207 100/185, v208 0/1).

Artifacts: `data/cava_selfmaint_v208/results/`.
