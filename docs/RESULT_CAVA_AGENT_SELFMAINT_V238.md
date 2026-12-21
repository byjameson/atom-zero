# RESULT: Cava Agent self-maintenance gate v238 - 0/1

Status 2026-12-21: v238 failed **0/1** in the bounded unattended session on
the fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The
first model edit (482-char raw) added a partial `if args.reset_demo: try:
ensure_assets(args.cache, ...) ...` guard inside the selected region, but
broke the surrounding control flow (double reset/asset logic) and hidden
regressed from baseline 4 passed / 4 failed to 1 passed / 7 failed
(`diff_lines: 53`). The repair round returned 1,200 chars of prompt echo/fence
noise with no replacement statements, rejected with `ValueError: edit
produced no change`; final hidden stayed 1 passed / 7 failed. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `b5acd6f7` (package commit `296520e2`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 4 passed,
  reference hidden 8 passed, selector resolved `(164, 195)` 32 lines, targeted
  `tests/test_quickstart.py` 12 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/quickstart.py:main:lines:164:195` (reset_demo call through
  seed_demo call). Contract: `quickstart.main` must validate CLI model options
  and required assets before executing destructive `--reset-demo`, so a failed
  startup leaves any existing demo database intact, while a successful
  `--reset-demo` still deletes it before seeding.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v238/hidden/test_t1.py` (invalid repo/missing assets/
  bad HF local keep existing DB; valid reset still deletes DB before seeding;
  controls preserving no-reset DB, remote-bridge reset behavior, valid reset
  ordering).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://pet-chairman-adipex-vcr.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (fresh endpoint warm).
- Wall time: task 524.6 s; wall 549.5 s; model calls 3, edit steps 2,
  `diff_lines: 53`; errors `["ValueError: edit produced no change"]`.
- Trace: baseline `4 passed, 4 failed`; plan; first raw 482 chars partial
  reset-demo guard -> edit applied but hidden `1 passed, 7 failed`; repair raw
  1,200 chars prompt-echo fences rejected no-change; final hidden `1 passed,
  7 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (move `if args.reset_demo: reset_demo(
  args.docs)` after repo/HF model/assets resolution and immediately before
  `chunks = seed_demo(args.docs)`) is applied to `src/atomzero/quickstart.py`;
  the 8 hidden tests are appended to `tests/test_quickstart.py` (**20
  passed**).
- Real-issue tally after v238: **110/216** (v237 110/215, v238 0/1).

Artifacts: `data/cava_selfmaint_v238/results/`.
