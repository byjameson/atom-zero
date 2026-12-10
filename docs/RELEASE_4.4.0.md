# Atom Zero 4.4.0 - 1.5B Code LoRA v2

Status: **released and published across PyPI, GitHub, HF, ModelScope, dev.to,
X, LinkedIn and Reddit; Medium skipped after a save error.**

## Summary

4.4.0 is the second code-LoRA iteration on the 1.5B bridge model. It uses a
larger corpus (21,849 rows), rank 32 and 1,200 steps. On the clean OOD-B
split (MBPP 41-70 minus the audited leaked tasks 49/67):

| seed | OOD-A 11-40 | OOD-B raw | OOD-B clean | fresh 6 | tool gate |
|---|---:|---:|---:|---:|---|
| 13 | 11/30 | 14/30 | **13/28** | 5/6 | pass |
| 17 | 6/30 | 19/30 | **18/28** | 4/6 | pass |
| 23 | **12/30** | 15/30 | **13/28** | 5/6 | pass |

4.3.0 baseline on the same splits: OOD-A 9/30, OOD-B clean 10/28, fresh 4/6.
All three seeds pass the frozen 10/28 clean bar. **Seed 23 is the published
adapter** because it has the best OOD-A (12/30) and matches seed 13 on clean
OOD-B and fresh; seed 17 has the strongest OOD-B but regresses OOD-A to 6/30.

**Reporting note (2026-12-10):** raw OOD-A is 11/30, 6/30, 12/30; excluding
the audited MBPP 30 CodeFeedback leak, the clean OOD-A scores are 11/29,
6/29, 12/29. The 4.4 release gate was clean OOD-B 3/3; seed 17's 6/30 is a
disclosed OOD-A regression, not a release criterion. The README summary was
corrected to show all three seeds.

## What changed

- Code SFT corpus: 20k CodeFeedback + MBPP + repair (21,849 rows).
- LoRA rank 32 (up from 16), 1,200 steps (up from 600).
- OOD contamination audit; exact leaked MBPP solutions 30 / 49 / 67 found in
  CodeFeedback. The gate excludes OOD-B tasks 49/67 and reports clean 28-task
  scores.
- Release policy: all three seeds must pass; no 2/2 or 2/3 release.
- Seed 23 trained locally on an RTX 3050; the merge step crashed on Windows
  after saving the adapter, so the release evaluates and ships the adapter
  directly (base + PEFT), which is the supported artifact.

## Artifacts

- Base: `byjameson/atom-zero-1.5b`
- Adapter: `byjameson/atom-zero-1.5b-code-lora-v2`
- Evidence: `docs/OOD_B.md`, `docs/OOD_CONTAMINATION.md`,
  `research/results/pipeline_15b_lora_v2_s{13,17,23}_*`
- Previous release: 4.3.0 on PyPI/GitHub/HF/ModelScope

## Install and use

The library release is `atomzero==4.4.0`. The model is used through
transformers + PEFT; see `docs/MODEL_CARD_4.4.0.md`.

## Limitations

- 13-18/28 clean OOD-B; small, benchmark-specific.
- OOD-A regression on seed 17; seed 23 is published because it improves both.
- 1.5B capacity, 512-token generation.
- No ASI/RSI claim.

## Verification

```text
python scripts/release_440_gate.py --results-dir research/results --bar 10 --min-seeds 3
seed  OOD-B raw  OOD-B clean   OOD-A
  13  14/30      13/28         11/30
  17  19/30      18/28          6/30
  23  15/30      13/28         12/30
GATE PASS: all 3 seeds met the frozen bar
```

## Surfaces

- PyPI: <https://pypi.org/project/atomzero/4.4.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v4.4.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-1.5b-code-lora-v2>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-1.5b-code-lora-v2>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-440-a-33-seed-code-lora-and-the-bugs-that-made-the-numbers-real-4cdo>
- X: <https://x.com/aigokhan/status/2130419338439954438>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7536185214797189120/>
- Reddit r/LocalLLM: <https://www.reddit.com/r/LocalLLM/comments/1yg9dq7/atom_zero_440_rank32_15b_code_lora_33_seed_clean/>
- Reddit r/Qwen_AI: <https://www.reddit.com/r/Qwen_AI/comments/1yg9e89/atom_zero_440_rank32_code_lora_on_a_qwen2family/>
- Reddit r/LLMDevs: <https://www.reddit.com/r/LLMDevs/comments/1yg9eoz/atom_zero_440_33_seed_clean_gate_for_a_15b_code/>
- Medium: skipped; the editor returned "cannot save your story" and per policy a restricted release is not forced.

## Release checklist

- [x] seed 13 clean gate pass
- [x] seed 17 clean gate pass
- [x] seed 23 clean gate pass
- [x] final `release_440_gate.py` 3/3
- [x] HF adapter `atom-zero-1.5b-code-lora-v2` upload
- [x] version bump and model cards
- [x] PyPI, GitHub release, ModelScope
- [x] dev.to, X, LinkedIn, Reddit
- [ ] Medium (blocked by save error; skipped per policy)
