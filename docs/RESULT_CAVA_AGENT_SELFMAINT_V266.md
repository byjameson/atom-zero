# RESULT: Cava Agent self-maintenance gate v266 - 0/1

Status 2026-12-22: v266 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first edit
did not parse (`ValueError: region block does not parse: invalid syntax`); the
first repair applied a block that still used `int(rank)` coercion (accepting
fractional floats and numeric strings), so hidden stayed at 9 passed / 5 failed;
the next repair emitted empty fence noise rejected with `empty region block`;
final hidden stayed 9 passed / 5 failed. The real reference fix is applied to
the product. No capability claim follows.

- Base commit: `9b66358d` (package commit `f3660b64`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 9 passed,
  reference hidden 14 passed, selector resolved `(940, 949)` 10 lines, targeted
  `tests/test_adapter_soup.py` 10 passed).
- Selector: `--replace-region
  src/atomzero/lora.py:merge_adapter_state_dicts:lines:940:949` (rank
  validation block). Contract: `lora.merge_adapter_state_dicts` must validate
  `rank` as an integer (rejecting booleans, numeric strings, non-integral
  floats, and non-finite floats with `AdapterMergeError("rank must be an
  integer...")`) before loading adapters, while preserving integral
  integer/float ranks, `None`, the `>= 1` bound, mode validation, and
  empty-adapter validation.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v266/hidden/test_t1.py` (fractional/non-integral/
  numeric-string/inf/-inf/nan/bool rank rejections and valid integral/float/
  None/bounds/mode/empty controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://unlock-cage-ste-reduces.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 294.8 s; wall 311.8 s (run summary 315.0 s); model calls 4,
  edit steps 2, `diff_lines: 24`, errors `["ValueError: region block does not
  parse: invalid syntax (<unknown>, line 1)", "ValueError: empty region block"]`.
- Trace: baseline `9 passed, 5 failed`; plan; edit invalid syntax; repair
  applied `if not isinstance(rank, int): rank = int(rank)` + finite check
  (still accepts fractional floats/strings) -> `9 passed / 5 failed`; next
  repair empty fences rejected; final `9 passed / 5 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (explicit `isinstance(rank, float)` finite/
  integral check and non-int rejection, no `int()` coercion) applied to
  `src/atomzero/lora.py`; hidden tests placed in NEW separate file
  `tests/test_lora_merge_rank_validation.py`; targeted
  `tests/test_adapter_soup.py tests/test_lora_merge_rank_validation.py`
  **24 passed** (14 hidden).
- Real-issue tally after v266: **117/244** (v265 117/243, v266 0/1).

Artifacts: `data/cava_selfmaint_v266/results/`.
