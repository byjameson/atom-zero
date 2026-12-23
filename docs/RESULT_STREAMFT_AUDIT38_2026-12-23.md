# RESULT: Streamft audit round 38 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `a29b033` (`streamft: audit 38 fixes (nf4 head materialization,
samples_from_tokens seed, contraction normalization)`).

## Changes (explicit paths)

- `streamft/disk_quant_store.py`: `materialize_shared` preserves the
  bitsandbytes `Linear4bit` nf4 LM head by reconstructing
  `bnn.nn.Params4bit.from_prequantized(...)` with all `lm_head.*` quant-state
  tensors in the untied branch, instead of replacing it with a plain uint8
  `Parameter` (which broke `lm_head(x)` with `quant_state is required`).
  Tied-head sharing, plain heads, embeddings and norms are unchanged.
- `streamft/data.py`: `samples_from_tokens` now actually uses `seed` to sample
  windows from all non-overlapping chunks (`torch.randperm` with a local
  generator so global RNG is untouched); `max_samples=None` returns a seeded
  permutation of all chunks, zero-sample edge returns an empty
  `(0, seq_len)` tensor, and bounds validation is unchanged.
- `streamft/spiking_knowledge.py`: `_norm_token` returns `"not"` when the
  lowercase/apostrophe-normalized token contains `"n't"`, before the
  non-alphanumeric strip fuses `don't` into `donot`; uppercase/mixed-case
  contractions now normalize and `claims()` / `claim_conflict()` detect their
  negation. Existing regex, negators, `cannot`, and Turkish suffix logic
  unchanged.
- New separate hidden test files:
  `tests/test_streamft_audit38_disk_quant_nf4_head.py` (7),
  `tests/test_streamft_audit38_data_samples_seed.py` (9),
  `tests/test_streamft_audit38_knowledge_token_contractions.py` (39) - 55 tests
  copied from temp `streamft_audit38`.

## Verification

- Reference patches applied directly to parent
  `streamft/{disk_quant_store,data,spiking_knowledge}.py` (anchors count 1
  each), `py_compile` ok.
- New hidden tests **55 passed, 14 warnings** in 53.77 s.
- Full existing streamft suite on the audit fixed mirror: **1375 passed**
  in 137.02 s (`full_suite_fixed.txt`). Parent full streamft suite after
  integration: **1430 passed, 14 warnings in 192.85 s** (`streamft38_full.log`
  in parent repo) (1375 prior + 55 new).
- Audit evidence: base->fixed hidden counts 4f/3p->7p (nf4 head
  materialization), 5f/4p->9p (samples_from_tokens seed), 25f/14p->39p
  (contractions); targeted existing tests 41/43/146 passed on base and fixed
  mirrors; fresh patch apply matches fixed; probes DEFECT_PRESENT -> FIXED.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
