# REJECT: v49 DAgger on-policy distillation (0/12)

Status: **0/12 on the fresh v50 holdout**, below the v44 baseline of 1/12. Per
the pre-registered bands, DAgger at this scale is insufficient.

## Result

| policy | v50 holdout |
|---|---:|
| v44 baseline | **1/12** (`template_render`) |
| v49 DAgger | **0/12** |

- v49 statuses: `passed: 0`, `turn_limit: 11`, `parse_error: 1`
- v49 lost `template_render`, the only task the baseline solved.
- Adapter SHA-256:
  `fa04d6c5374a7d62c19929d904fa102b94683061ba42dbf78341aa6073215589`
- Training: 300 steps, final loss 0.0026, 1,921 s, 204 tok/s, init/KL v44.
- Transcript SHA-256:
  `d008f0c364e8fcfd4259760ad4d4c039e4f188c39e77a17f4b5077ef4cf7a0f9`
- Local copy: `data/terminal_tool_v49/rollout_v50/`

## DAgger data

- 86 unique states from the v44 student's v45 rollout.
- 3B v41 teacher produced 85 valid commands; **51 differed** from the student's
  action at that state.
- Mixed into the frozen v47 mix: 453 rows total, SHA `59dbf17d...`.

Despite the teacher disagreement signal, the 1.5B did not gain recovery
behavior; it became more conservative/looping and lost the one solved task.

## Decision

- **Stop 1.5B agent distillation** (BC v44/v47 and DAgger v49 all fail to
  generalize). The 1.5B stays the chat/product model; it is not the terminal
  research agent.
- **3B v41 + heredoc hint** remains the research policy: 7/12 on v46, 6/12 on
  v45, 11/12 on v42.
- Any future 1.5B agent attempt needs an architectural change
  (planner/formatter split, retrieval, or constrained repair), not more SFT
  rows or DAgger at this scale.
- No Terminal-Bench run or release. TB 4.1.0 remains **0/3** and held out.
