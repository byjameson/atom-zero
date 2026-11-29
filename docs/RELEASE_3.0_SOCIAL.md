# 3.0.0 social drafts (publish after the gate and PyPI)

## X (thread)

1/ Atom Zero 3.0 is out: a local 1.5B bridge tier plus the **63M tiny
tier**. Both run on your machine, Apache-2.0, no telemetry.

2/ What you can do:
- "What can I cook with eggs and rice?" -> a real answer
- "Copy these pairs as compact JSON" -> exact record
- "Who are you?" -> Atom Zero
- document QA with citations, tasks, memory, budget checks

3/ Install:
`pip install "atomzero[hf]"` then `atomzero-quickstart --tier bridge`
Tiny tier: `pip install atomzero` then `atomzero-quickstart`

Repo: github.com/byjameson/atom-zero

## LinkedIn

Atom Zero 3.0 is out: a local 1.5B bridge tier on top of the 63M tiny
tier.

The bridge tier starts from Qwen2.5-1.5B-Instruct (Apache-2.0) and adds Atom
Zero behavior with local QLoRA training on our own curated rows. The merged
checkpoint is ~3.1 GB and runs on a 6 GB laptop GPU. No telemetry, no hosted
API.

What you can do with it:
- Ask everyday questions and follow-ups (cooking, travel, planning, simple
  coding help).
- Ask "Who are you?" / "Who created you?" and get a fixed Atom Zero answer.
- Copy 4-key records as compact JSON or one-line KV; the copy tool is exact.
- Get a bounded refusal for dangerous requests without method detail.
- Keep the same local document QA with citations, tasks, memory, budget/time
  checks and the 2.5.0 format layer.

The 63M tier stays as the smallest and fastest option; the from-scratch
research line continues.

Install:
`pip install "atomzero[hf]==3.0.0"`
`atomzero-quickstart --tier bridge`

GitHub: https://github.com/byjameson/atom-zero
PyPI: https://pypi.org/project/atomzero/3.0.0/
Hugging Face: https://huggingface.co/byjameson/atom-zero-1.5b

## dev.to / Medium

Use `docs/RELEASE_ATOMZERO_3.0.0_ARTICLE.md` (generated from the final gate).
