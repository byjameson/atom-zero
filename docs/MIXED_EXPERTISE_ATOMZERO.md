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

## 3. Capacity arm (in flight)

`docs/PREREG_TERMINAL_TOOL_V41_3B.md`: a 3B research student trained on the
same frozen v39 mix on Colab; same 7-task rollout. This tests whether the
failure is capacity rather than format.

## 4. Portfolio design (next if the arms stay at 0)

For terminal repair, run a **portfolio of policies in isolated copies of the
task** and let the hidden pytest select the first passing trajectory. Success of
the portfolio is the union of the members' successes, so it cannot be worse
than the best member. Members: v39 1.5B, v41 3B, and a deterministic
inspect/verify scaffold. This is the compute-for-reliability mixture; it will
be pre-registered before any run.

## Bottom line

Simple output voting does not help. Useful mixtures must add **new behavior**
(a rewrite expert, a stronger student, a deterministic scaffold), not re-average
correlated 1.5B policies.
