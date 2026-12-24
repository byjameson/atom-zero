# RESULT: Cava Agent self-maintenance gate v499 - 0/1 FAIL

Status 2026-12-24: v499 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates50`, Qwen2.5-Coder-14B-Instruct 4-bit nf4 server via SSH forward 18001; session summary `tmp/unattended_v496_499.json`, overall wall 891.3s, pass_rate 0.75 across v496-v499).

- Package: `data/cava_selfmaint_v499/`; prereg: `docs/PREREG_CAVA_AGENT_SELFMAINT_V499.md`.
- Base commit: `eeda0ca6` (base hidden run: 4 failed, 7 passed).
- Selector (body-only): `src/atomzero/chat_human.py:_normalize_tags:lines:96:100`.
- Defect: `_normalize_tags` treated dict keys as tags, bytes/bytearray byte codes as tags, and leaked `TypeError` for non-iterable values.
- Model run (honest failure): exit 1, 250.5s task elapsed, 3 model calls, 2 edit steps; both edit attempts raised `ValueError: empty region block`, so no valid patch was produced (diff empty). This is a bounded model-output failure, not a test-flake or harness bug.
- Reference fix (applied to product despite model FAIL, per gate policy): reject `dict`, `bytes`, `bytearray` with `ValueError`, convert non-iterables via `list(values)` inside a `TypeError` guard that also raises `ValueError`; preserve `None`/str/list/tuple/set/generator behavior. Reference patch: `patched chat_human.py` (`PATCH_OK_499`).
- Closure: hidden tests copied to `tests/test_chat_human_normalize_tags_malformed_container.py` (11 tests); targeted `test_chat_human*.py`: **129 passed in 25.85s**; all 47 hidden tests across v496-v499: **passed in 13.20s**. Ledger: **230/474**. No PASS claim is made for the model run; fix evidence is reference-patch closure only.
- Scope: frozen narrow synthetic gate evidence only; no product or ASI claim.
