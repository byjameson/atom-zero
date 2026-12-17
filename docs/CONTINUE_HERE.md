# Continue here - 2026-12-18 session state

## Branches
- `main`: shared product line (another agent session also commits here).
- `agent/dev`: this session's agent fixes, JEPA library integration and new
  gate packages (HEAD includes the JEPA library, `jepa_rerank`, v151/v152).
- `research/jepa-spike`: JEPA research line. A long-lived worktree exists at
  `tmp/jepa_worktree` (use it for JEPA runs so `main` is left alone).

## Gate loop
- Tally: **75/129** (started at 67/109). v132-v151 consumed on Colab T4:
  PASS v132, v138, v143-v148; FAIL the rest (v151 0/1).
- `v152` (`agent_bridge_stdout_encoding`) is packaged, `gate_loop --validate`
  says ok, and is **unrun** - needs a GPU endpoint.
- Run with:
  `python research/unattended_loop.py --gates cava_selfmaint_v152 --url <endpoint> --threshold 0 --max-failures 2`
- GPU capacity: Colab T4 has been granted twice (quota resets; re-connect at
  colab.research.google.com with the notebook `kaggle/cava_14b_server_colab.ipynb`),
  the VPS relay is `root@116.203.85.37` (port 18000 reverse tunnel, local
  18001 forward). vast.ai has an API key at `Desktop/vastai.txt` but only
  **$0.31 credit**; storage box `u734861.your-storagebox.de` (port 23) works.

## JEPA (docs/JEPA.md has the full table)
- Own library `src/atomzero/jepa.py`: StepEncoder (masked multi-slot),
  LatentPredictor, HaltingHead, jepa_loss, halting_loss, halt_steps,
  ema_update, sigreg, vicreg_terms, rollout_latents, fit_linear_map,
  save_jepa/load_jepa. Tests: `tests/test_jepa*.py`.
- Recurrent JEPA depth generalization: exact to 4x the training depth at
  1.7M/4M/13M (3 seeds), 8x partial, 16x gone; the 4x range is relative to the
  training depth (depth-8 base reaches 32).
- Step-segmented text (1000 states, depth-6 training): JEPA stays ~0.97 at
  8x/16x depth while the token LM falls to ~0.1-0.3 (affine and conditional
  families, code corpus too). The 2x2 control shows recurrence drives depth
  generalization at 1.7M, while the latent objective matters again at 30M.
- Product integration slice: `JEPAReranker` (`src/atomzero/jepa_rerank.py`),
  docs JEPA checkpoints under `models/` (gitignored), evaluation in
  `research/jepa_vs_lexical_rerank.py`. Retrieval-trained JEPA reaches 0.55
  top-1 against the lexical reranker's 1.000 - not yet competitive.

## Fixed this session (all with regression tests)
`agent_runtime`, `skills`, `doc_memory`, `lora`, `improvement`, `briefing`,
`safety`, `knowledge_graph`, `relations`, `proactive`, `verifier_pipeline`,
`agent_runner`, `agent_bridge`, `reliability`, `feedback`, `claims`,
`consensus`, `temporal`, `ml_safety`, `conversation_memory`; streamft
`stream_train.py` and `lora.py` (5 defects).

## Remaining verified-but-unfixed leads
- `proactive`: acking a message shown with a transient `config` loses the
  reason; the halt head does not generalize on the affine task (state-based
  target does).
- `relations`: global 5000-relation cap can drop a whole relation type;
  source scan window raises SourceNotFound for a source that exists.
- `answerability` and `safety` have a few low-severity findings recorded in
  the conversation only.

## Working rules
- Local-only project: never push to GitHub, never publish.
- Always `git status --short <file>` and `git diff HEAD -- <file>` before
  committing a file - stale checkouts have twice swept older versions into a
  commit (see the escalation and proactive incidents).
- Write non-ASCII test literals with `\u` escapes; the console mangles them.
- Run only one torch job at a time on this machine.
