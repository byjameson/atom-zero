# RESULT: Cava Agent self-maintenance gate v278 - 1/1 PASS

Status 2026-12-22: v278 **passed 1/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first edit
called `int(value)` inside the try/except (TypeError, ValueError) then checked
`math.isfinite(number)` after conversion, so `int(inf)` still leaked
OverflowError (hidden stayed 9 passed / 5 failed); the repair added
`OverflowError` to the catch tuple and all 14 hidden tests passed
(`model_calls: 3`). The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `4c6ab6ac` (package commit `8432081b`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 9 passed,
  reference hidden 14 passed, selector resolved `(590, 594)` 5 lines, targeted
  lora files 53 passed).
- Selector: `--replace-region src/atomzero/lora.py:_adapter_int:lines:590:594`
  (int conversion try/except). Contract: `_adapter_int` must reject non-finite
  numeric values such as `float('inf')`/`float('-inf')` with `AdapterMergeError`
  instead of leaking `OverflowError`, while preserving acceptance of integral
  ints/floats and rejection of booleans, fractions, NaN and strings.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v278/hidden/test_t1.py` (positive/negative infinity,
  infinite rank/alpha geometry, load_adapter infinite config JSON; integral/
  geometry/bool/fraction/NaN/string/none/negative controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://joins-pickup-jane-logs.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 147.8 s; wall 167.2 s (run summary 169.1 s); model calls 3,
  edit steps 1, `diff_lines: 15`, errors `[]`.
- Trace: baseline `9 passed, 5 failed`; plan; first edit used int(value) then
  math.isfinite(number) (inf still raises) -> `9 passed / 5 failed`; repair
  added OverflowError to except -> `14 passed`; final pass.
- Decision: record **1/1 PASS**; task consumed.
- Product fix: the reference fix (`except (TypeError, ValueError,
  OverflowError)`) applied to `src/atomzero/lora.py`; hidden tests placed in
  NEW separate file `tests/test_lora_adapter_int_overflow.py`; targeted
  `tests/test_adapter_soup.py tests/test_lora_attn.py
  tests/test_lora_merge_rank_validation.py
  tests/test_lora_normalize_count_validation.py tests/test_qkv_lora.py
  tests/test_lora_adapter_int_overflow.py` **67 passed** (14 hidden).
- Real-issue tally after v278: **122/256** (v277 121/255, v278 1/1 pass).

Artifacts: `data/cava_selfmaint_v278/results/`.
