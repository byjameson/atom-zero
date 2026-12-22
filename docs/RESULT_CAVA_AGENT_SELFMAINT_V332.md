# RESULT: Cava Agent self-maintenance gate v332 - 1/1 PASS

Status 2026-12-22: v332 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 15 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `8aec2d5c` (package commit `50150dfa`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed, 8 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/web_research.py:_Text.handle_starttag:lines:29:33`.
  Contract: task `web_research_html_to_text_svg_title_leak`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v332/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates8` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 67.0 s; wall 91.1 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: model edit ignored `<title>` while inside skipped elements (diff_lines
  13); all 15 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/web_research.py`; hidden
  tests placed in NEW separate file
  `tests/test_web_research_html_to_text_svg_title_leak.py`.
- Targeted tests: `tests/test_web_research.py
  tests/test_web_research_content_type_case.py
  tests/test_web_research_non_public_ip_blocking.py
  tests/test_web_research_html_to_text_svg_title_leak.py` **51 passed** (36
  prior + 15 hidden).
- Real-issue tally after v332: **153/310** (v331 152/309, v332 1/1 pass).

Artifacts: `data/cava_selfmaint_v332/results/`.
