# Coding portfolio quickstart (release candidate)

Private release candidate; the adapters are not public. You need access to
`byjameson/atom-zero-coding-portfolio` on Hugging Face.

## 1. Download the adapters

```bash
huggingface-cli login
huggingface-cli download byjameson/atom-zero-coding-portfolio \
  --repo-type model --local-dir dist/portfolio/hf
```

The base is public: `byjameson/atom-zero-1.5b`.

## 2. Run one fresh task

```bash
python research/portfolio_runner.py \
  --source-dir examples/agent_loop_fresh/run_length_encode \
  --target-file buggy.py \
  --test-command "python -m pytest test_buggy.py -q" \
  --adapter base= \
  --adapter lora_v1=dist/portfolio/hf/adapters/v1
```

Expected:

```text
candidate base False False
candidate lora_v1 True True
{
  "winner": "lora_v1",
  "report": "portfolio_run.json",
  "out": "portfolio_fix.py"
}
```

The runner copies the task to a temp directory, writes each proposal, runs the
tests, and returns the first passing patch.

## 3. Full six-model portfolio

Add every adapter from `dist/portfolio/hf/adapters/`:

```bash
--adapter lora_v1=.../v1 \
--adapter lora_v2=.../v2 \
--adapter distill_v3=.../v3 \
--adapter v4-pilot=.../v4-pilot \
--adapter v4-full=.../v4-full
```

Order matters only for which passing patch is returned; the verifier is the
test command.

## 4. Config and results

- `configs/coding_portfolio.json` — candidates, selection policy, measured
  results.
- `docs/MODEL_CARD_CODING_PORTFOLIO.md` — model card.
- `research/results/portfolio_agent_gate.json` — train 3/3, holdout 3/3,
  fresh 6/6.
- `research/results/portfolio_runner_smoke.json` — end-to-end smoke.

## Requirements and limits

- GPU strongly recommended; the 1.5B base on CPU is slow.
- `pytest` must be available in the runner environment.
- ~6× inference compute for the full portfolio; not a single model.
- MBPP-trained specialists; not a general coding model.
- Private research candidate; no public release, no AGI claim.
