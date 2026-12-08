# Atom Zero 4.3.0 - 1.5B Code LoRA

Date: 2026-12-08
Status: released 2026-12-08.

## Summary

4.3.0 is the first Atom Zero release with a **replicated OOD coding gain**.
The release is a code LoRA on the 1.5B bridge model, evaluated with a
deterministic file-fix pipeline and real pytest execution:

| Seed | MBPP 11-40 OOD | Fresh | Tool gate |
|---|---|---|---|
| 13 | **9/30** | 4/6 | pass |
| 17 | **11/30** | 4/6 | pass |
| 23 | **5/30** | 5/6 | pass |

The 287M 6B-pretrain SFT line scores 0-1/30 on the same split; the
code-specialized Qwen2.5-Coder-1.5B control scores 8/30. All three seeds exceed
the 287M baseline and pass the tool gate, satisfying the 2-of-3 seed rule
(3/3).

## What changed

- Code LoRA (rank 16, 600 steps) on the 1.5B bridge model, trained on 9,949
  code+repair rows in the file-fix format.
- Deterministic `--policy pipeline` evaluation with pytest; the earlier
  two-model controller could finish without invoking the code model.
- Prompt format is now single-sourced in `research/code_prompts.py`
  (file-fix for the trained models, generate for chat controls).
- Harness contract tests (`tests/test_harness_contracts.py`, 11 tests) and a
  green full VM suite (2042 passed, 4 skipped).

## Artifacts

- Base: `byjameson/atom-zero-1.5b`
- Adapter: `byjameson/atom-zero-1.5b-code-lora`
- Final 6B checkpoint (unchanged): `byjameson/atom-zero-6b-v6-ms-vast-190600`
- Evidence: `docs/GATE2_EVIDENCE.md`, `research/results/`

## Install and use

The library release is `atom-zero==4.3.0`. The model is used through
transformers + PEFT; see `docs/MODEL_CARD_4.3.0.md` for the adapter snippet.
Feed the file-fix prompt and run the generated file's tests before trusting
it.

## Limitations

- 5-11/30 OOD MBPP across three seeds; benchmark-specific and small.
- The 287M line remains 0-1/30; 4.3.0 is the 1.5B code adapter, not a 6B
  coding claim.
- No ASI/RSI claim; no recursive self-improvement evidence.
- Public base/data licenses and provenance apply.
