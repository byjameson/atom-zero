# Pre-registration: v52 repo scaffold with isolated verifier

Status: **frozen before the run**. v51 scored 0/3 but exposed two harness
problems, fixed here (see `docs/REJECT_TERMINAL_TOOL_V51_REPO.md`):

1. the model could edit `tests/` and the verifier would accept it;
2. long repo history caused 3B OOM on the 6 GB local GPU.

The same repos, policy and scaffold are reused; only the harness changes.

## Changes since v51

| item | v51 | v52 |
|---|---|---|
| hidden tests | ran the mutated `tests/` | pristine `tests/` copied to `.verify_tests`; verifier runs only that |
| history in prompt | all steps, 4000-char outputs | last 3 steps, 1500-char outputs |
| everything else | same | same |

The pristine copy is made on the VM at setup, before the model runs.

## Candidate and holdout (unchanged)

- model `Qwen/Qwen2.5-Coder-3B-Instruct`, 4-bit nf4, greedy, 192 tokens
- adapter v41 3B, SHA
  `4af5a6a953c0ab8691311de5714458969c02bb6c4338f3b119ec6cdc10e70319`
- repos `data/terminal_tool_v51/repos/`, bundle
  `30a52448945d5e1104be32aa6cfd1cf025034d4fde16579a28e7858c8da00553`
  (storekit, textstat, gridworld; 2 failing tests each, fixed overlay passes)
- scaffold: `ls -la`, `find . -maxdepth 3 -type f | sort | head -60`,
  `cat README.md | head -80`, full `pytest -q`
- 10 turns total (4 scaffold + up to 6 model), 30 s commands
- success = isolated `.verify_tests` pytest exit 0; marker recorded separately

## Decision bands

- **>= 1/3 repos green:** repo-level repair is real; scale the scaffold/holdout
  before any Terminal-Bench consideration.
- **0/3:** record the blocker; do not jump to Terminal-Bench.

One run, no reruns or cherry-picking. Transcripts:
`data/terminal_tool_v52/rollout/`.

No Terminal-Bench run, release, capability, safety or ASI/RSI claim.
