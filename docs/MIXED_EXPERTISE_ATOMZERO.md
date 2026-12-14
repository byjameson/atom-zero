# Mixed expertise inside Atom Zero: terminal experiments

The operator rule is to combine specialties rather than push one branch. This
note records what was actually measured on the frozen terminal validation rows
and holdout tasks.

## 1. Majority vote over three adapters (negative)

Same frozen v39 20-row next-command set; each adapter generated its own answer.

| policy | fenced | exact |
|---|---:|---:|
| v37 alone | 18/20 | 5/20 |
| v38 alone | 19/20 | 7/20 |
| v39 alone | 19/20 | 10/20 |
| majority vote (v37+v38+v39) | — | **8/20** |

Rows where all three agreed: 13/20. The ensemble is **worse** than v39 alone:
the adapters share a base and their errors are correlated; voting cannot
recover a command none of them knows.

## 2. Learned policy + scripted heredoc expert (positive)

v40 showed the v39 policy never rewrites a file with a heredoc and loops on
`sed`. A single prompt-level expert hint was pre-registered in
`docs/PREREG_TERMINAL_TOOL_V42_HEREDOC_PROMPT.md` and measured once on the same
7-task holdout:

| policy | marked successes | pytest passes | heredoc used |
|---|---:|---:|---:|
| v39 plain | 0/7 | 0/7 | 0/7 |
| v39 + hint | **4/7** | **5/7** | **6/7** |

The useful mixture adds a behavior the learned policy lacks. It is not output
averaging.

## 3. Capacity arm (positive) + 3B/hint mixture

`docs/PREREG_TERMINAL_TOOL_V41_3B.md` trained a 3B research student on the same
frozen v39 mix on Colab (300 steps, final loss 0.0163, 291 tok/s). On the same
7-task rollout:

| policy | marked | pytest | heredoc |
|---|---:|---:|---:|
| 1.5B plain | 0/7 | 0/7 | 0/7 |
| 1.5B + hint | 4/7 | 5/7 | 6/7 |
| 3B plain | 1/7 | 1/7 | 0/7 |
| **3B + hint** | **6/7** | **6/7** | **7/7** |
| **1.5B v44 self-distill + hint** | **6/7** | **6/7** | **7/7** |

Capacity alone barely helps; capacity plus the rewrite expert is the first
configuration to clear 4/7. See `docs/PASS_TERMINAL_TOOL_V43_3B_HINT.md`.

The same 3B+hint policy then solved **11/12** fresh multi-line v42 repair tasks
(all heredoc, 4-6 turns). Those trajectories were distilled into the 1.5B
student (`docs/PASS_TERMINAL_TOOL_V44_DISTILL.md`), which now matches the 3B
teacher at 6/7 while remaining the 1.5B product model.

On harder fresh sets the capacity gap returns:

| set | 3B+hint | 1.5B v44+hint |
|---|---:|---:|
| v42 (11/12 teacher data) | 11/12 | 7/12 |
| v45 holdout (fresh) | 6/12 | 1/12 |
| v46 holdout (fresh) | **7/12** | 1/12 (v44), 1/12 (v47) |
| v50 holdout (fresh) | - | 1/12 (v44), 0/12 (v49 DAgger) |

v47 appended the six v45 teacher successes and did not improve the 1.5B
(1/12). Continuing the 3B on the same mix (v48) regressed to 6/12. DAgger
(v49) queried the 3B on 86 student states (51 teacher disagreements) and
scored 0/12, losing the baseline's only pass. The best research policy is
**3B v41 + hint**; the 1.5B agent path needs an architectural change, not more
data.

## 5. Repo-level scaffold (v51/v52)

Three small repos (storekit, textstat, gridworld) with 2 failing tests each.

v51: 0/3 and it exposed test tampering; v52 uses a pristine isolated verifier:
0/3, all turn limits, no OOM. v53 adds a deterministic planner (failing tests,
traceback targets, target/test contents): 0/3 again. v54 replaces shell output
with a constrained python-function formatter (AST-validated application, four
attempts): 0/3; the 3B repeats the same wrong function, and one repo was
localized to the wrong function. v55 combines a **7B code model** with a
test-name/body-first localizer and the formatter: **2/3** fresh repos repaired.
v56 adds call-graph/method descent: 1/3 (the 7B still needed a second try on
some candidates). v57 adds **per-candidate retries**: **3/3** fresh repos,
including a caller→helper fix (`pop_next → rank`) and a retry that descended
from `next_workday` to `is_weekend`. v58 scales to **6 multi-module repos:
4/6**; the misses are `depsolve` (topological ordering rewrites failed) and
`jsonptr` (localizer picked `walk` and the `parse_pointer` replies were not
function-only blocks). Repo repair works on the larger set; the next priority
is the planner/discovery Terminal-Bench agent.

## Bottom line

Simple output voting does not help. Useful mixtures must add **new behavior**
(a rewrite expert, a stronger student, a deterministic scaffold), not re-average
correlated 1.5B policies.
