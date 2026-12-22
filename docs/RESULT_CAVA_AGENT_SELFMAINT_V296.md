# RESULT: Cava Agent self-maintenance gate v296 - 1/1 PASS

Status 2026-12-22: v296 **passed 1/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single model
edit widened the input-read handler to catch `UnicodeDecodeError`, and all 6
hidden tests passed on the first attempt with no repair round. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `16691f8b` (package commit `2cd5bc79`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 3 passed,
  reference hidden 6 passed, selector resolved `(141, 146)` 6 lines, targeted
  version_diff tests 26 passed).
- Selector: `--replace-region src/atomzero/version_diff.py:main:lines:141:146`.
  Contract: `main` must catch `UnicodeDecodeError` while reading non-UTF-8
  old/new input files, print `input error` to stderr and return 2 instead of
  leaking a traceback; missing files and valid UTF-8/BOM text/JSON output stay
  unchanged.
- Hidden tests: 6 collected tests in
  `data/cava_selfmaint_v296/hidden/test_t1.py` (3 defect tests + 3 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://libs-buyers-bizrate-neural.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 114.9 s; wall 137.4 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: baseline `3 failed, 3 passed`; plan; model edit changed
  `except OSError as exc:` to
  `except (OSError, UnicodeDecodeError) as exc:`; edit passed and hidden was
  `6 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/version_diff.py`; hidden
  tests placed in NEW separate file `tests/test_version_diff_non_utf8.py`;
  targeted `tests/test_version_diff.py
  tests/test_version_diff_split_blocks.py
  tests/test_real_issue_regressions.py::test_version_diff_render_reports_changed_block_count
  tests/test_real_issue_regressions.py::test_version_diff_summary_reports_changed_blocks_count
  tests/test_version_diff_non_utf8.py` **32 passed** (26 prior + 6 hidden).
- Real-issue tally after v296: **132/274** (v295 131/273, v296 1/1 pass).

Artifacts: `data/cava_selfmaint_v296/results/`.
