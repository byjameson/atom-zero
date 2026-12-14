# Dev diagnostic: required-helper source in the prompt

Status 2026-12-14. This is **not** a gate result and does not change the v6
score of 5/6. It isolates one v6 failure and tests one harness change.

## Question

v6 T3 failed because the model wrote `errors = _validate(runs)`; `_validate`
returns `(errors, valid)`, so joining the tuple raised `TypeError`. Can adding
the required helper's source (including its `return` statement) to the prompt
fix this class of error?

## Change

`research/cava_function_agent.py`:
- `helper_context(file_text, requires)` extracts the source of required helpers
  defined in the target file.
- The prompt now includes a `Required helper (match its return shape)` block.
- Commit `30dde8b4`.

## Run

- Base: detached worktree of `13184507`; task V6-T3 reused only as a dev
  diagnostic, never as a new gate claim.
- Agent: current `research/cava_function_agent.py` with
  `--require "_validate("` and the helper block.
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, fresh pinggy tunnel,
  temperature 0.
- Command:

```
python research/cava_function_agent.py \
  --workspace tmp/cava_dev_v7_t3 \
  --issue tmp/cava_dev_v7_t3/ISSUE.md \
  --test-cmd "python -m pytest tests/test_cava_v6_t3.py -q" \
  --url https://<fresh-tunnel>/generate \
  --add src/atomzero/scoreboard.py:green_commits \
  --require "_validate("
```

## Result

- **3 passed** on the first edit; 2 model calls (plan + edit); exit 0.
- Model body:

```python
def green_commits(runs):
    errors, validated_runs = _validate(runs)
    if errors:
        raise ValueError("\n".join(errors))
    filtered_runs = [run for run in validated_runs if run['tests_failed'] == 0]
    sorted_runs = sorted(filtered_runs, key=lambda x: (x['at'], x['commit']))
    return [run['commit'] for run in sorted_runs]
```

- Trace: `data/cava_selfmaint_v6/dev/v7_helper_context_t3.json`.

## Interpretation

The helper source made the return shape visible and the tuple was unpacked
correctly on the first try. This is a single dev diagnostic on a consumed task;
it is not a v7 gate and no capability claim follows. The next formal step is a
fresh v7 pre-registration with new tasks and the helper block enabled.
