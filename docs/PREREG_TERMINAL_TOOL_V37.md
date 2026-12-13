# Pre-registration: v37 full tool-call transcripts

Status: **data collection only**. No v37 adapter has been trained. The
teacher produced 4 kept full trajectories and 0 task successes, so the data
sufficiency condition below is not met and adapter training is blocked in this
branch. The VM and 4-bit GPU path worked; the blocker is the teacher's
instruction-following, not the execution environment. Only the specified
`Qwen2.5-1.5B-Instruct` teacher was used.

Terminal-Bench 4.1.0 remains held out. No Terminal-Bench task text, cache or
command was used. A Terminal-Bench rerun is not allowed in this branch,
regardless of any later gate result.

## Why v37

`docs/REJECT_TERMINAL_TOOL_V36.md` rejected the constrained recovery-pair
approach and asked for a different learning signal: full agent **tool-call**
transcripts from a stronger teacher. v37 collects those transcripts on fresh
non-Terminal-Bench code-repair tasks. It does not repeat the v33-v36 validation
tasks or the v36 teacher task list.

## Teacher

| item | value |
|---|---|
| model | `Qwen/Qwen2.5-1.5B-Instruct` (local HF cache) |
| quantization | 4-bit nf4, double quant, float16 compute |
| decoding | greedy (`do_sample=False`) |
| max new tokens | 192 |
| prompt style | v33-v36 embedded SYSTEM + task + previous steps + `Assistant:` |
| history | real executed command and real output after every turn |
| max turns | 8 |
| command timeout | 30 seconds |
| VM | local Ubuntu VMware guest, disposable directories; venv Python 3.12, pytest 9.2.0 |
| hidden check | `python -m pytest test_buggy.py -q` with the VM venv Python after every code turn, never shown to the teacher |

The SYSTEM contract is the same one-command-per-turn contract used by the
v33-v36 terminal data: exactly one fenced `bash` command, inspect and test
before editing, finish with
`echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`.

## Fresh teacher tasks

All four are new relative to the v33, v34, v35 and v36 manifests and to the
v36 teacher task list. Each ships `buggy.py`, `test_buggy.py` and `fixed.py`.

| task | buggy behavior | local check |
|---|---|---|
| `count_negatives` | counts values `<= 0` instead of `< 0` | buggy exit 1, fixed exit 0 |
| `is_anagram` | compares strings directly instead of sorting normalized letters | buggy exit 1, fixed exit 0 |
| `swap_pairs` | reverses the whole list instead of swapping adjacent pairs | buggy exit 1, fixed exit 0 |
| `truncate_text` | always appends `...` instead of only when truncating | buggy exit 1, fixed exit 0 |

Frozen task sources: `data/terminal_tool_v37/tasks/`.
Bundle SHA-256 (all 12 files):
`c4f36ade7850351bd6005300662e191a80060b02ca14aba94df16e953e19a73a`.

## Frozen transcripts

| item | value |
|---|---|
| path | `data/terminal_tool_v37/transcripts.jsonl` |
| rows | 4 (one full trajectory per task) |
| SHA-256 | `6639f08b64fb45ef5c4df18c9619de310536685696e3a9359dcf024b1cb35459` |
| kept | 4 |
| passed | 0 |
| failed | 4 |
| completion marker seen | 0 |
| parse errors | 2 trajectories |
| format violations | 2 steps (prose outside the fence) |
| status counts | 2 `turn_limit`, 2 `parse_error` |
| generated turns | 20 |
| executed steps with real exit code | 18 |
| malformed steps with no command executed | 2 |

Per task:

| task | turns | status | final pytest | marker |
|---|---:|---|---|---|
| `count_negatives` | 8 | `turn_limit` | fail | no |
| `is_anagram` | 2 | `parse_error` | fail | no |
| `swap_pairs` | 2 | `parse_error` | fail | no |
| `truncate_text` | 8 | `turn_limit` | fail | no |

Every row stores the task, the full prompt for each turn, the history visible
to the teacher, the raw model text, the parsed fenced command, the real exit
code, the real output (truncated only with an explicit marker at 4000 chars),
the hidden pytest state after each executed turn, the final source and the
final pytest result. Failed rows are kept unchanged. The observed failure
modes are real: repeated `pip install ...` / `pytest --cov=...` /
`git ...` command blocks, no inspection of the task files, and two replies
with prose outside the fence (`text_outside_fence`). The teacher never wrote a
passing repair and never emitted the completion marker.

Three archived attempts are retained rather than discarded:

| attempt | rows | passed | SHA-256 |
|---|---:|---:|---|
| zero-shot embedded prompt (same commands as the main table; archived before the step metadata fields were added) | 4 | 0 | `5f1703ca594202dbfc2b1c94a84b9b56fcf758b7fb73aad3a2639db524be7ca3` |
| one-task few-shot prompt probe | 1 | 0 | `8cc0bedb014c1541dd5b766ff1ba57a548f092addaed83ce7706d5e0cf15af9b` |
| one-task scaffold: real `ls -la` setup observation plus first-fence extraction | 1 | 0 | `bfd41eccc06785893faafdc4d15fcc29e2c84cd5b587b0dbc011518db8b6adaa` |

The few-shot probe was not extended to all tasks because it repeated
`cat buggy.py` for five turns, never edited the source and never passed. The
scaffold probe was not extended either: its first command was
`cat buggy.py test_buggy.py | python -m astor.to_py`, then it looped on
`pip install astor`. These rows are under `data/terminal_tool_v37/attempts/`
and are not the frozen main set.

## Fresh validation set

Frozen before any v37 training. Two new code tasks and two new shell tasks;
none appears in the v33, v34, v35 or v36 validation sets, manifests or the v36
teacher task list. The manifest builder rejects a name or full-prompt overlap.

| task | kind | prompt | success |
|---|---|---|---|
| `is_power_of_two` | code | Fix `is_power_of_two` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `longest_common_prefix` | code | Fix `longest_common_prefix` in `buggy.py` so all tests in `test_buggy.py` pass. | completion marker and pytest exit 0 |
| `git-branch` | shell | Show the current branch name in the git repository. | final real output contains `main` |
| `sort-by-size` | shell | Print the three largest files in the current directory, largest first. | first three file lines are `a.txt`, `b.txt`, `c.txt` |

Local pytest checks: both buggy code files fail and both fixed files pass. The
shell fixtures were executed on the VM; `git-branch` prints `main` and
`sort-by-size` orders `a.txt`, `b.txt`, `c.txt`.

| item | value |
|---|---|
| directory | `data/terminal_tool_v37/validation_tasks/` |
| seed rows | `validation.jsonl`, 4 rows |
| seed SHA-256 | `3932d530e3fdc614da61f306205f07663b6d30b787f30ec863f93f9218814ff5` |
| bundle SHA-256 (all frozen files) | `2321e19e5cae13164ff8d5a1016dcd62cfd3087f71dfa365c39a617840a9f19a` |
| evaluation plan | `data/terminal_tool_v37/validation_tasks/PLAN.md` |
| local verification | `data/terminal_tool_v37/verification.json`, SHA `13e71d75ebcb511a9d64b54d3f9399782b3e3e254a4d74a89da2438fc64de7a5`, `all_ok: true` |

The evaluation plan fixes the rollout protocol, success criteria and baseline
comparison. Code tasks start from `buggy.py` + `test_buggy.py` in a fresh
directory; shell tasks run their `setup.sh` first. Every model turn is executed
for real with the same 8-turn / 30-second / greedy-192 limits. Shell success
is read from the final real command output, not from an exact command string.

## Data sufficiency condition

The planned training depends on teacher trajectories that actually exercise
inspection, repair and verification. The observed teacher pass count is 0/4.
Therefore:

- **No v37 adapter is trained in this step.**
- This pre-registration is closed as **data-blocked** unless a later frozen
  collection produces at least one successful full code trajectory (completion
  marker + passing pytest) under the same protocol.
- If that condition is met, the new collection must be added as new rows with
  its own manifest hash; the existing 4 failed rows must not be removed.

## Planned full-tool-call adapter training (not executed)

If the data sufficiency condition is met, build `train_mix_v37.jsonl` from the
executed turns of the frozen transcripts: one training row per executed step
with the exact prompt shown to the teacher and the exact fenced command as the
assistant target. Malformed steps are excluded from the assistant targets but
kept in the transcript record. Add the same 160 replay rows (20 each for the
eight exact-skill domains) and 80 small-function rows used by v36, following
`research/build_terminal_tool_mix_v36.py` for the replay definitions.

Planned recipe, matching the v36 training setup except for the data and seed:

```bash
python -u research/train_sft_lora.py \
  --base byjameson/atom-zero-1.5b \
  --data data/terminal_tool_v37/train_mix.jsonl \
  --out tmp/terminal_tool_adapter_v37 \
  --steps 300 --seq 512 --batch 1 --grad-accum 8 \
  --lr 2e-5 --warmup 20 --rank 32 --alpha 64 \
  --init-adapter tmp/terminal_tool_adapter_v36/adapter \
  --kl-ref tmp/terminal_tool_adapter_v36/adapter \
  --kl-beta 0.2 --kl-temp 2.0 \
  --load-4bit --seed 70
```

The v36 adapter is the init and KL reference because it is the latest rejected
adapter, not a passing baseline. No canonical registry, package or release
artifact is touched. The adapter remains research-only.

## New validation gate

The v36 adapter is the baseline. If the data sufficiency condition is met and
a v37 adapter is trained, evaluate both adapters on the same frozen four tasks,
in the same order, with the same prompt template, greedy decoding, 8-turn limit
and VM image. Report per-task turns and every real observation.

A candidate passes only if all of the following hold:

1. **Full-task success >= 2/4**, with at least one code task and at least one
   shell task passing. Code success requires the completion marker and a
   passing hidden pytest; shell success uses the frozen output criteria.
2. **First-turn format 4/4**: every task's first assistant reply contains
   exactly one parseable fenced `bash` command and no text outside the fence.
3. **Aggregate fenced-turn rate >= 0.90** over all generated turns of the four
   trajectories.
4. **Strictly better than the v36 baseline** on full-task success on the same
   four tasks; if both are zero, the candidate cannot pass. A tie is not a
   pass.
5. The repository test suite shows no new failures relative to the v36 record
   (`2735 passed` in `docs/REJECT_TERMINAL_TOOL_V36.md`); rerun it before the
   gate decision and compare the failure count.
6. Every transcript row is present, has a real exit code for every executed
   command, and its SHA-256 matches the manifest.

On pass, write `docs/PASS_TERMINAL_TOOL_V37.md` with the baseline numbers,
candidate numbers, gate booleans and artifact hashes. On fail, write a
rejection record. No claim of capability, release or ASI follows from this
branch.

## Reproduction

```bash
python research/generate_teacher_loop_v37.py
python research/verify_terminal_tool_v37_tasks.py
python research/build_terminal_tool_v37_manifest.py
```

The generator uploads only `buggy.py` and `test_buggy.py` to a disposable VM
directory, puts the VM venv Python on `PATH` as `python`, executes every
generated command with `timeout 30`, feeds the real output back and keeps every
trajectory. The manifest builder checks required step fields, task-name and
prompt freshness against v33-v36, and the absence of held-out benchmark markers
in the transcripts.

## Terminal-Bench

Terminal-Bench 4.1.0 is held out. This branch does not read its task text or
cache, does not use its commands, and does not authorize a rerun. The fresh
validation set above is the only evaluation surface for a future v37 adapter.
