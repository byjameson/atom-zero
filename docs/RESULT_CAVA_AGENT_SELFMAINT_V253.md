# RESULT: Cava Agent self-maintenance gate v253 - 0/1

Status 2026-12-21: v253 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
model edit stripped trailing newlines (`value.rstrip("\n")`) before the regex
check, which accepted newline-suffixed hashes instead of rejecting them; hidden
stayed at 4 passed / 6 failed. The repair round resubmitted the same approach
and was rejected (`ValueError: edit produced no change`). The real reference
fix is applied to the product. No capability claim follows.

- Base commit: `cd4bdc8e` (package commit `2404d861`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 4 passed,
  reference hidden 10 passed, selector resolved `(82, 85)` 4 lines, targeted
  `tests/test_experts.py` 18 passed).
- Selector: `--replace-region
  src/atomzero/experts.py:ExpertManifest.validate:lines:82:85` (hash loop).
  Contract: `ExpertManifest.validate` must reject `base_sha256`/`adapter_sha256`
  values with a trailing newline as not exactly 64 lowercase hex characters,
  while preserving valid 64-hex acceptance (including safe lowercasing of
  uppercase input), short/non-hex rejection, slug checks, digest and
  publish/verify behavior.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v253/hidden/test_t1.py` (newline hash rejection for
  both fields, publish/verify tamper reports, valid/short/slug/digest
  controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://swing-question-mass-joke.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 157.0 s; wall 172.0 s (run summary 179.9 s); model calls 3,
  edit steps 2, `diff_lines: 14`, errors `["ValueError: edit produced no
  change"]`.
- Trace: baseline `4 passed, 6 failed`; plan; first raw (prompt-echo prefix)
  applied `stripped_value = value.rstrip("\n")` and kept `HEX64_RE.match` ->
  hidden stayed `4 passed, 6 failed`; repair same body rejected no change;
  final `4 passed, 6 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`HEX64_RE.fullmatch(value.lower())`) is
  applied to `src/atomzero/experts.py`; hidden tests placed in NEW separate
  file `tests/test_experts_hash_newline.py`; targeted
  `tests/test_experts.py tests/test_experts_hash_newline.py` **28 passed**
  (10 hidden).
- Real-issue tally after v253: **113/231** (v252 113/230, v253 0/1).

Artifacts: `data/cava_selfmaint_v253/results/`.
