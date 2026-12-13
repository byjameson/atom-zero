# REJECT: v37 full tool-call adapter (next-command gate)

Status: **rejected** by `docs/PREREG_TERMINAL_TOOL_V37_TRAIN.md`. Research-only;
Terminal-Bench 4.1.0 remains held out. Full-task rollouts were not run in this
step, so no task-success or capability claim is made.

## Data used

| item | value |
|---|---|
| teacher kernel | `gkhanava/atom-zero-v37-teacher-7b-inspect` |
| teacher model | `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4, greedy |
| passed trajectories | 2/4 (`count_negatives`, `is_anagram`) |
| failed trajectories | 2/4 (`swap_pairs`, `truncate_text`), excluded from SFT |
| transcripts SHA-256 | `75b1eab5c619ccfe3db79c6fc67bae97f8756857bfb765ea14584f3499446499` |
| train mix | `data/terminal_tool_v37/train_mix.jsonl`, 248 rows |
| train mix SHA-256 | `df52ac8faa1c432fa0071ab645e647d9709ca7807c16c5416a2d433548b8e5ae` |
| terminal SFT rows | 8 (count_negatives 3, is_anagram 5) |
| replay / small rows | 160 / 80 |
| validation | `data/terminal_tool_v37/validation.jsonl`, 20 rows |
| validation SHA-256 | `ea032526009f26f2d0f73dadfe815a72cc5874ae13e6b6ca91ac6540005a5ca0` |
| mix manifest | `data/terminal_tool_v37/train_mix_manifest.json` |
| mix manifest SHA-256 | `f97e76ab7ebb743272a6a6b4bca19377965caab655ab2a9bea5f0e4503d5bcb3` |

The 20 validation rows are canonical next-command states built from the four
frozen task prompts: two code trajectories with seven steps each and two shell
trajectories with three steps each. The frozen seed-row SHA-256 is
`3932d530e3fdc614da61f306205f07663b6d30b787f30ec863f93f9218814ff5`.

## Training

Init and KL reference were the rejected v36 adapter. Recipe: 300 steps, rank 32
/ alpha 64, lr 2e-5, warmup 20, KL beta 0.2, seq 512, batch 1, grad
accumulation 8, seed 70, 4-bit base on the local RTX 3050 GPU. An initial run
hit a CUDA OOM at step 52; after freeing the GPU, the frozen recipe was rerun
unchanged and completed all 300 steps (one allocator warning, no fatal OOM).

| item | value |
|---|---|
| output | `tmp/terminal_tool_adapter_v37/adapter` |
| adapter SHA-256 | `bdefce192acebd52a28c23ea1ffb10ad737a74131f1afee60517fd50baff5190` |
| steps | 300 |
| tokens | 296,865 |
| final loss | 0.0047 (max logged 0.0138) |
| elapsed | 2,742.9 s |
| `train_meta.pt` | step 300, rank 32, alpha 64, base `byjameson/atom-zero-1.5b` |

## Gate result

The frozen thresholds were fence >= 15/20 and exact >= 9/20, with both counts
required to be strictly better than the v36 adapter on the same 20 rows.

| metric | v36 baseline | v37 candidate | threshold | result |
|---|---:|---:|---:|---|
| fenced next command | 13/20 | **20/20** | >= 15/20 | pass |
| exact next command | 4/20 | **6/20** | >= 9/20 | **fail** |
| strictly better than v36 | — | yes (both) | required | pass |

Gate payload: `all_passed: false`, reason
`candidate_exact_below_9`. Candidate rate: 1.0 fenced, 0.3 exact.
Baseline rate: 0.65 fenced, 0.2 exact.

Artifacts:

- `research/results/terminal_tool_v37_baseline.json`, SHA
  `c51f3b1861589e11995c2d61069285b992dfe6e91506db22ac371f966b4cc90d`
- `research/results/terminal_tool_v37_candidate.json`, SHA
  `9fa3bd816215b8f6995321f12bf86c717ea81e32ac94daca784974e36c3f97c3`
- `research/results/terminal_tool_v37_gate.json`, SHA
  `b61f6d845b9a9a9b9b48378200bb06add12d883ba32cf220146128847d28eae4`

## Failing examples

The candidate solved the format but not enough state-conditioned actions.

| state | expected | candidate |
|---|---|---|
| first code inspection | `ls -la` | `sed -i 's\|"/dev/shm", 0\|"/tmp"', 0' buggy.py` |
| code test inspection | `cat test_buggy.py` | `sed -i 's\|return number % 2 == 0\|...\|' buggy.py` |
| pytest invocation | `python -m pytest test_buggy.py -q` | `python3 -m pytest test_buggy.py -q` |
| fixed-source heredoc | `cat > buggy.py <<'PY' ... PY` | one-line `sed` edit |
| completion marker | `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` | extra `sed` edit or `sed` + marker |
| shell branch query | `git branch --show-current` | `git status --short` |
| shell size ordering | `ls -lS \| awk 'NR>1{print $NF}' \| head -3` | `cat $(sort -nr --key=size:bytes file*)` |

The full list of 14 exact misses is in the gate payload under
`metrics.candidate_failing_examples`.

## Test suite

`PYTHONPATH=src python -m pytest tests -q` on CPU:

**2737 passed in 343.74 s**, exit code 0. This is the v36 record of 2735 plus
the two new v37 gate tests. No new failures.

## Decision

Reject the v37 adapter. The fence rate improved to 100%, and exact next-command
accuracy improved from 4/20 to 6/20, but the pre-registered exact threshold of
9/20 was missed. Do not promote, register or release this adapter. Do not claim
full-task terminal capability. No Terminal-Bench rerun was performed or
authorized.
