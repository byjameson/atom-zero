# RESULT: Cava Agent self-maintenance gate v344 - 1/1 PASS

Status 2026-12-23: v344 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 15 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `1ee2e576` (package commit `7fb6781d`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed, 10 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/web_research.py:html_to_text:lines:52:55`.
  Contract: task `web_research_html_to_text_eof_flush`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v344/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates12` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 52.6 s; wall 78.7 s; model calls 2, edit steps 1,
  `diff_lines: 12`, errors `[]`.
- Trace: model edit added `parser.close()` after `parser.feed(html)` in
  `html_to_text` (diff_lines 12); all 15 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/web_research.py`; hidden
  tests placed in NEW separate file
  `tests/test_web_research_html_to_text_eof_flush.py`.
- Targeted tests: `tests/test_web_research.py
  tests/test_web_research_content_type_case.py
  tests/test_web_research_html_to_text_svg_title_leak.py
  tests/test_web_research_non_public_ip_blocking.py
  tests/test_web_research_html_to_text_eof_flush.py` **66 passed**
  (51 prior + 15 hidden).
- Real-issue tally after v344: **157/322** (v343 156/321, v344 1/1 pass).

Artifacts: `data/cava_selfmaint_v344/results/`.
