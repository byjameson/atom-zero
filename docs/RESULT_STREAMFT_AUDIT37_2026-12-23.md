# RESULT: Streamft audit round 37 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `e66acf9` (`streamft: audit 37 fixes (masked eval mode restore,
spiking_server falsy messages validation, autotune tied-head GPU flag)`).

## Changes (explicit paths)

- `streamft/cli.py`: `_masked_eval` now saves the model's prior training mode
  and restores it in a `finally` block (including on forward/validation
  exceptions) instead of unconditionally leaving train mode.
- `streamft/spiking_server.py`: `Handler.do_POST` reads `req.get("messages", [])`
  instead of `req.get("messages") or []`, so falsy non-list JSON values (`{}`,
  `""`, `0`, `0.0`, `false`, `null`) reach the existing `isinstance(messages,
  list)` check and return HTTP 400 without calling `generate()`; a missing key
  still defaults to an empty list and valid chat requests are unchanged.
- `streamft/autotune.py`: `plan_for` computes
  `head_on_gpu = bool(tied or (head_gb and head_gb + block_gb <= budget * 0.7))`
  so tied checkpoints (whose tied embedding/head tensor lives on GPU with
  `head_gb=0.0`) report `head_on_gpu=True` in plans, summaries, and `--json`
  CLI output; untied placement and CPU plans are unchanged.
- New separate hidden test files:
  `tests/test_streamft_audit37_cli_masked_eval_mode_restore.py` (10),
  `tests/test_streamft_audit37_spiking_server_falsy_messages.py` (12),
  `tests/test_streamft_audit37_autotune_tied_head_gpu_flag.py` (10) - 32 tests
  copied from temp `streamft_audit37`.

## Verification

- Reference patches applied directly to parent
  `streamft/{cli,spiking_server,autotune}.py` (anchors count 1 each),
  `py_compile` ok.
- New hidden tests **32 passed** in 18.75 s.
- All `tests/test_streamft*.py` (127 files): **1375 passed, 14 warnings in
  172.13 s** (`streamft37_full.log` in parent repo) (1343 prior + 32 new).
- Audit evidence: base->fixed hidden counts 5f/5p->10p (cli masked eval mode),
  6f/6p->12p (spiking_server falsy messages), 6f/4p->10p (autotune tied-head
  GPU flag); targeted existing tests 51/15/35 passed on base and fixed
  mirrors; fixed mirror full existing suite 1343 passed; fresh patch apply
  matches fixed; probes captured.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
