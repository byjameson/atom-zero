# Atom Zero 4.3.0 evidence

Status: **released and verified 2026-12-08.**
Claim: a 1.5B code LoRA with a replicated OOD coding gain. Not an ASI/RSI
claim.

## Headline

Held-out MBPP task IDs 11-40 (excluded from training), deterministic
`--policy pipeline` file-fix prompt, real `pytest` execution:

| seed | MBPP 11-40 | fresh 6 | valid/clean/patch | tool gate |
|---|---:|---:|---|---|
| 13 | **9/30** | 4/6 | 30/30, 30/30, 30/30 | pass |
| 17 | **11/30** | 4/6 | 30/30, 30/30, 30/30 | pass |
| 23 | **5/30** | 5/6 | 30/30, 30/30, 30/30 | pass |

- 2-of-3 seed rule: **satisfied 3/3**.
- The 287M best on the same split is **1/30** (mix); base/old/8k/repair/soup
  are 0/30.
- The code-specialized Qwen2.5-Coder-1.5B control is **8/30**; seeds 13 and
  17 exceed it, seed 23 does not.
- The released adapter is seed 13; seeds 17/23 are merge replications.

Post-release generalization check on **MBPP 41-70**, a split never used for
training or recipe selection: seed 13 scores **10/30**
(`mbpp_43,44,51,52,53,58,62,64,65,66`), mbpp clean/patch **30/30**. This is
reported separately because it was run after 4.3.0 shipped; it is not part of
the pre-specified gate.

`scripts/release_6b_gate.py` on Gate 1 + seed 17:
`task_pass base 0 sft 15 delta 15`, `tool_gate_pass True True`.

## Harness fixes behind the evidence

1. GPU eval scripts install `pytest`.
2. Single prompt source: `research/code_prompts.py` (file-fix for trained
   models, generate for chat controls).
3. Task-preserving JSONL reader in `research/eval_code_sft_fixed.py`.
4. Platform-aware `shlex.split` in `research/structured_controller.py`.
5. Deterministic `--policy pipeline` / `--policy dense-pipeline`; the
   two-model tool policy is not used for capability claims.

`tests/test_harness_contracts.py`: 11 contract tests. Full VM suite:
**2042 passed, 4 skipped, 0 failed** (benchmark 20/20).

## Artifacts

- PyPI: <https://pypi.org/project/atomzero/4.3.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v4.3.0>
- HF adapter: <https://huggingface.co/byjameson/atom-zero-1.5b-code-lora>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-1.5b-code-lora>
  (README, tokenizer/config and the 73,911,112-byte seed-13 adapter weight;
  `verify_release.py` reports 0 failures across all surfaces).
- Base: <https://huggingface.co/byjameson/atom-zero-1.5b>
- Evidence JSONs: `research/results/two_model_eval_15b_lora_s13.json`,
  `s17`, `s23`; corrected 287M rows in
  `research/results/dense_pipeline_*_fixed_30.json`.
- Article:
  <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-430-the-first-coding-gain-that-survived-three-seeds-2n1m>
- X: <https://x.com/aigokhan/status/2130271066282971547>
- LinkedIn:
  <https://www.linkedin.com/feed/update/urn:li:share:7534166135324413954/>
- Reddit r/LocalLLM:
  <https://www.reddit.com/r/LocalLLM/comments/1yg7ot6/atom_zero_430_a_15b_code_lora_passes_91130/>
- Reddit r/Qwen_AI:
  <https://www.reddit.com/r/Qwen_AI/comments/1yg7ucd/atom_zero_430_code_lora_on_a_qwen2family_15b_base/>
- Reddit r/LLMDevs:
  <https://www.reddit.com/r/LLMDevs/comments/1yg7w48/atom_zero_430_15b_code_lora_the_five_harness_bugs/>

## Verification

```text
python scripts/report_6b_eval.py research/results/two_model_eval_15b_lora_s17.json --require-tool-gate
  fresh pass 4/6, MBPP pass 11/30, valid 30, clean 30, patch 30, tool_gate pass
python scripts/verify_release.py --version 4.3.0 \
  --hf-repo byjameson/atom-zero-1.5b-code-lora \
  --modelscope-repo byjameson/atom-zero-1.5b-code-lora
  PyPI 4.3.0, HF card 4.3.0, ModelScope card 4.3.0, GitHub v4.3.0 with
  wheel/sdist, README 4.3.0, summary: 0 failure(s)
```

## Limits

- 5-11 of 30 MBPP tasks; small, benchmark-specific.
- 1.5B, 512-token generation; long or multi-file programs are out of scope.
- The 6B checkpoint is unchanged; this is not a 6B coding claim.
- No ASI/RSI claim and no recursive self-improvement evidence.
- Kaggle `gkhanava/atom-zero-code-lora-15b` is still **QUEUED** (free T4);
  it is a replication attempt, not part of the released evidence.
