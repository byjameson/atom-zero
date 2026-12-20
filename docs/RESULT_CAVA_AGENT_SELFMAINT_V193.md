# RESULT: Cava Agent self-maintenance gate v193 - 1/1

Status 2026-12-20: v193 **passed 1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
returned a valid `_markdown_blocks` replacement on its first edit and all
hidden tests passed. Per consumed-gate protocol the reference fix and hidden
tests are applied to the product; no broader capability claim follows.

- Base commit: `4246fc19` (package commit `261674ee`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 2 failed / 2 passed,
  reference hidden 4 passed, targeted `tests/test_doc_ingest.py` 16 passed).
- Selector: `--replace src/atomzero/doc_ingest.py:_markdown_blocks`
  (top-level, lines 48-79; contract: Markdown heading-only docs must produce
  at least one block with final heading text without raw `#` markup and
  matching section like HTML/DOCX, preserving heading+body and plain
  Markdown extraction).
- Hidden tests: 4 tests in `data/cava_selfmaint_v193/hidden/test_t1.py`
  (heading-only keeps text/section; multiple headings keep final heading;
  heading+body control; HTML heading-only and plain Markdown control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://driving-flash-winter-entire.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 95.6 s; model calls 2, edit steps 1, `diff_lines: 31`,
  errors `[]`.
- Trace: baseline `2 passed, 2 failed`; plan; model returned a complete
  fenced `_markdown_blocks` implementation; edit passed (`passed: True`) and
  hidden tests 4/4 passed on the first attempt.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (when no blocks were emitted but a heading
  section exists, emit `_block(section, section=section)` before raw text
  fallback) is applied to `src/atomzero/doc_ingest.py`; the hidden tests are
  added to `tests/test_doc_ingest.py` (20 passed).
- Real-issue tally after v193: **94/171** (v192 93/170, v193 1/1).

Artifacts: `data/cava_selfmaint_v193/results/`.
