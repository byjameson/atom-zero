# RESULT: Cava Agent self-maintenance gate v197 - 1/1

Status 2026-12-20: v197 **passed 1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
returned a valid region replacement for `find_by_content_sha` hex validation
on its first edit and all hidden tests passed. Per consumed-gate protocol the
reference fix and hidden tests are applied to the product; no broader
capability claim follows.

- Base commit: `d021c4ce` (package commit `62a21792`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 2 failed / 2 passed,
  reference hidden 4 passed, selector span `(1240,1242)`, targeted
  doc_memory + jepa_doc_memory 56 passed).
- Selector: `--replace-region
  src/atomzero/doc_memory.py:DocMemory.find_by_content_sha:lines:1240:1242`
  (complete statements; contract: reject any 64-character non-hex string with
  `ValueError('sha must be a 64-character hex digest')` and match valid hex
  digests case-insensitively, preserving valid/unknown/exclusion behavior).
- Hidden tests: 4 tests in `data/cava_selfmaint_v197/hidden/test_t1.py`
  (non-hex 64-char digests rejected; uppercase hex matches stored lowercase;
  valid lowercase/whitespace/exclusion/unknown control; short/long digests
  still raise).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://receptors-forum-forest-modifications.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 81.8 s; model calls 2, edit steps 1, `diff_lines: 15`,
  errors `[]`.
- Trace: baseline `2 passed, 2 failed`; plan; model returned `sha =
  str(sha or "").strip().lower()`, `if len(sha) != 64 or not all(c in
  "0123456789abcdef" for c in sha): raise ValueError(...)`; edit passed
  (`passed: True`) and hidden tests 4/4 passed on the first attempt.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (strip/lower + reject 64-char non-hex with
  the hex digest ValueError) is applied to `src/atomzero/doc_memory.py`; the
  hidden tests are added to `tests/test_doc_memory.py` (60 passed across
  test_doc_memory.py + test_jepa_doc_memory.py).
- Real-issue tally after v197: **95/175** (v196 94/174, v197 1/1).

Artifacts: `data/cava_selfmaint_v197/results/`.
