# Terminal-Bench 4.1.0 Atom Zero smoke baseline

Status: **completed smoke baseline**, not a leaderboard result. Atom Zero 4.13.0
scored **0/3** on the frozen three-task subset. The harness, Docker environment,
oracle path and verifier all worked; the model failed the tasks.

## Why this benchmark

Terminal-Bench evaluates an agent's ability to work inside a real terminal:
inspect a repo, run commands, edit files, run tests and finish. It does not test
the eight exact-skill tools or the chat policy. This run is therefore an
**agent/harness** baseline, not an exact-skill claim.

Terminal-Bench **4.1.0** was the latest stable release at run time (66 tasks;
the CPU-only dataset has 63). The legacy Terminal-Bench-Core v0.1.1 and the
earlier Terminal-Bench 2.0 harness were not used.

## Frozen evaluation set

Pre-registration: `docs/PREREG_TERMINAL_BENCH_4.1.md`.

| task | task ref |
|---|---|
| `terminal-bench/html-js-filter` | `sha256:7dbe36e6...` |
| `terminal-bench/music-harmony` | `sha256:b77713c7...` |
| `terminal-bench/wal-recovery-ordering` | `sha256:79ba48ef...` |

The consumed smoke `terminal-bench/interleaved-vigenere` is excluded from the
three-task mean.

## Setup

- Ubuntu 26.04 VMware VM: 4 vCPU / 4 GB, Docker Engine 29.1.3, Docker Compose
  2.40.3, Harbor 0.28.0, CPU-only.
- Host GPU serves the Atom Zero 4.13.0 chat pair through
  `research/terminal_bench/atomzero_openai_server.py` (4-bit nf4, greedy,
  192 max new tokens).
- `research/terminal_bench/atomzero_agent.py:AtomZeroAgent` asks for one bash
  command per turn, runs it with `timeout 30s ... < /dev/null`, and records the
  transcript.
- Oracle smoke on one task: **reward 1.0** in 85 s, proving the dataset,
  Docker images and verifier.

## Results

| task | reward | tokens in/out | commands | main failure |
|---|---|---|---|---|
| `html-js-filter` | 0.0 | 4,601 / 319 | 7 | wrote Python source instead of a shell command; repeated an invalid unittest invocation |
| `music-harmony` | 0.0 | 17,809 / 500 | 7 | tried to install/use `poetry` without inspecting the repo; echoed prompt text; submitted early |
| `wal-recovery-ordering` | 0.0 | 7,887 / 125 | 8 | repeated a request to skip static checks instead of solving the task |

- **Mean reward 0.0**, pass@1 **0.0**, 3 trials, **0 exceptions**.
- First consumed smoke (`interleaved-vigenere`): reward 0.0; model executed
  `python cracker.py "$@"` without creating the file.
- Raw record: `research/results/terminal_bench_4_1_atomzero_eval3.json`.

## Failure taxonomy

1. **Shell-format miss**: the 1.5B model sometimes emits Python source or
   instruction text where a single bash command is required.
2. **Repository blindness**: it does not list/read the task files first, so it
   guesses paths and tools.
3. **Looping**: after an error it repeats the same command with no new
   hypothesis.
4. **Premature submission**: it runs the completion marker before the verifier
   could pass.
5. **Goal substitution**: on `wal-recovery-ordering` it tried to disable checks
   rather than implement the recovery ordering.

## What this does and does not show

- Shows: the Terminal-Bench 4.1.0 harness is reproducible here; the model can
  emit commands; the failure modes are harness/model-loop problems rather than
  Docker or verifier problems.
- Does not show: general terminal competence, leaderboard performance,
  exact-skill quality, safety, or any ASI/RSI property.
- No training or prompt tuning was done on these tasks.

## Next steps

- Build a teacher-assisted terminal trajectory dataset on **other** tasks and
  train a tool-use adapter; keep Terminal-Bench 4.1.0 as held-out.
- Re-run the same frozen three tasks only after a new pre-registration, and
  disclose the original 0/3 baseline.
- Keep the oracle smoke as the environment check for every future run.
