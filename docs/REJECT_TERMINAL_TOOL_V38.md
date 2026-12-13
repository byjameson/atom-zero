# REJECT: v38 full-tool-call adapter

Status: **rejected** by `docs/PREREG_TERMINAL_TOOL_V38.md`.
Research-only; Terminal-Bench 4.1.0 remains held out.

## Result on the frozen 20-row validation

| metric | v37 baseline | v38 candidate | threshold |
|---|---|---|---|
| fenced command | 19/20 | **19/20** | ≥15/20 ✅ |
| exact next command | 6/20 | **5/20** | ≥9/20 ❌ |

Gate: `research/results/terminal_tool_v38_gate.json`, `all_passed: false`, reasons:

- `candidate_exact_below_9`
- `candidate_fence_not_better_than_baseline`
- `candidate_exact_not_better_than_baseline`

- Teacher: Qwen2.5-Coder-7B-Instruct on free Colab Tesla T4 with forced
  `cat buggy.py` / `cat test_buggy.py` inspection; **6/16** trajectories passed.
- Train mix: 260 rows (20 terminal steps from the 6 passed trajectories +
  160 replay + 80 small), SHA `7656bec1...`.
- Training: 300 steps, final loss 0.0014, init/KL v37.
- Adapter SHA `aeca633b96efb616857a6446e967604a9fb95e3559858847a711d65b26771561`.

## What changed

- Terminal SFT rows rose from 8 (v37) to **20** (6 trajectories).
- Fence stayed high at 19/20; the one unfenced response was prose, not a
  format collapse.
- Exact next-command accuracy did **not** improve: 6/20 baseline → 5/20
  candidate on the same fresh rows.

## Remaining failures

- Emits `sed -i` edits before inspecting (`ls -la`, `cat buggy.py`,
  `cat test_buggy.py`) on the canonical first steps.
- Near-miss shell commands: `git describe --abbrev=8` vs the required
  `git describe --tags --abbrev=0`; `grep '^-' ./` instead of the frozen
  `find ... | wc -l` pipeline.
- The learned policy is still mostly a `sed` command emitter; scaling
  imitated trajectories with the same state distribution does not teach
  state-conditioned action selection.

## Decision

v38 does not enter the canonical registry. The next branch must change the
signal rather than only the count:

1. include the executed setup/inspection steps (`cat buggy.py`,
   `cat test_buggy.py`) and canonical first-command rows in the SFT mix;
2. use the larger frozen v39 collection (11/16 passed, 32 terminal rows)
   under a new pre-registration;
3. keep the planner + command formatter split as the fallback if exact
   selection still fails.

Terminal-Bench 4.1.0 stays held out until a fresh pre-registered gate passes.
No release/capability/ASI claim. Full suite after v38: **2739 passed**.
