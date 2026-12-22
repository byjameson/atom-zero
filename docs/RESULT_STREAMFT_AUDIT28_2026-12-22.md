# RESULT: Streamft audit round 28 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: ignore discredited knowledge docs, shared alpha
attention fallback, doctor model requires checkpoint`.

## Changes (explicit paths)

- `streamft/spiking_knowledge.py`: `verify()` treats `contradicted` documents as
  discredited evidence (skip unless completing an existing mutual conflict with
  the current pending doc), so they no longer create conflict rows against
  unrelated pending docs or contribute confidence support; mutual conflict
  control preserved.
- `streamft/lora.py`: `apply_adapter()` applies shared `config["alpha"]` as
  fallback for attention layers (`alpha_attn`), matching MLP behavior instead
  of silently loading scale 1.0; valid explicit `alpha_attn`/meta preserved.
- `streamft/doctor.py`: `main()` rejects `--model` without `--checkpoint` via
  argparse error exit 2 instead of silently ignoring the option and exiting 0.
- New separate hidden test files:
  `tests/test_streamft_audit28_knowledge_discredited_conflict.py` (11),
  `tests/test_streamft_audit28_lora_shared_alpha_attention.py` (13),
  `tests/test_streamft_audit28_doctor_model_requires_checkpoint.py` (14) - 38
  tests copied from temp `streamft_audit28`.

## Verification

- Temp mirror (`integrate_streamft28`, copies of parent `streamft/*.py` +
  `pyproject.toml`, all 3 reference patches applied via `--repo`, anchors 1):
  applied cleanly, `py_compile` ok.
- Parent repo new hidden files **38 passed**; all `tests/test_streamft*.py`
  **1075 passed, 14 warnings** (1037 prior + 38 new) in 101.3 s.
- Audit evidence: base->fixed hidden counts 6f/5p->11p (discredited conflict),
  7f/6p->13p (LoRA shared alpha attention), 6f/8p->14p (doctor model requires
  checkpoint); targeted 95/108/114 passed on base and fixed mirrors; probes
  captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
