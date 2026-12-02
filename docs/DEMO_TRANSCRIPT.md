# Coding-loop demo transcript

This is the deterministic harness demo. It proves the loop and the test gate,
not model intelligence: the proposer is scripted, and the model proposer is a
separate research path.

## Command

```bash
PYTHONPATH=src python research/agent_coding_loop.py \
  --proposer scripted \
  --out tmp/agent_demo.json \
  --skills-dir tmp/agent_skills
```

## What happens

The loop copies `examples/agent_loop_demo` into a disposable directory and asks
for a complete `buggy.py`.

**Attempt 1 — partial fix, rejected by the tests:**

```text
FAILED test_buggy.py::test_hours_and_minutes - ValueError: invalid literal
for int() with base 10: '1h 30'
1 failed, 1 passed in 0.06s
```

**Attempt 2 — complete fix, accepted:**

```text
..                                                                       [100%]
2 passed in 0.03s
```

The verified code, test and provenance are written to
`tmp/agent_skills/parse_duration`. The loop never merges, pushes or publishes.

## What this demonstrates

- A real failing test, a real patch, and a real test run in a disposable
  sandbox.
- A failed attempt is recorded; only a passing attempt is kept.
- A skill directory with the verified code, test and metadata.

## What this does not demonstrate

- Autonomous self-improvement.
- A model that wrote the patch without a scripted proposer.
- Any merge, push or publish action.

The model-backed controller is the research path (`hf_proposer` and the
portfolio experiments); its results are reported separately.
