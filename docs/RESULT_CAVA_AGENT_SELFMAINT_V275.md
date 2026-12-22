# RESULT: Cava Agent self-maintenance gate v275 - 1/1 PASS

Status 2026-12-22: v275 **passed 1/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
edit validated `isinstance(count, int)`/`> 0`/`math.isfinite` but forgot bool,
leaving 10 passed / 1 failed (`test_bool_true_count_is_rejected`); the repair
added `isinstance(count, bool)` rejection and all 11 hidden tests passed
(`model_calls: 3`). The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `52a245a6` (package commit `63986b02`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 6 passed,
  reference hidden 11 passed, selector resolved `(775, 776)` 2 lines, targeted
  `tests/test_adapter_soup.py tests/test_lora_attn.py
  tests/test_lora_merge_rank_validation.py tests/test_qkv_lora.py` 42 passed).
- Selector: `--replace-region
  src/atomzero/lora.py:normalize_adapter_weights:lines:775:776` (`count <= 0`
  guard). Contract: `normalize_adapter_weights(weights, count)` must reject
  boolean, non-integer, non-finite and non-positive `count` values with
  `AdapterMergeError` before using `count` as a list multiplier or expected
  weight length, while preserving equal/explicit/zero-weight normalization and
  existing weight validation errors.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v275/hidden/test_t1.py` (bool/fractional/string/None/
  nan rejection; equal/explicit/zero-weight/zero+negative count/length
  mismatch/bad weight controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://farmers-chemistry-forget-elsewhere.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 118.4 s; wall 136.4 s (run summary 139.0 s); model calls 3,
  edit steps 1, `diff_lines: 15`, errors `[]`.
- Trace: baseline `6 passed, 5 failed`; plan; first edit rejected bool only
  missing -> `10 passed / 1 failed`; repair added `isinstance(count, bool)` ->
  `11 passed`; final pass.
- Decision: record **1/1 PASS**; task consumed.
- Product fix: the reference fix (`isinstance(count, bool) or not
  isinstance(count, int) or count < 1` raising AdapterMergeError) applied to
  `src/atomzero/lora.py`; hidden tests placed in NEW separate file
  `tests/test_lora_normalize_count_validation.py`; targeted
  `tests/test_adapter_soup.py tests/test_lora_attn.py
  tests/test_lora_merge_rank_validation.py tests/test_qkv_lora.py
  tests/test_lora_normalize_count_validation.py` **53 passed** (11 hidden).
- Real-issue tally after v275: **121/253** (v274 120/252, v275 1/1 pass).

Artifacts: `data/cava_selfmaint_v275/results/`.
