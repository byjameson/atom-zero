# Agent operating notes (read me first)

These are durable operating rules for this repository's assistant. They exist
because past sessions forgot them.

## Repository publishing

- Since 2026-12-17 this project is **local-only**: do not publish it anywhere -
  no `git push` to GitHub, no PRs, no public Hugging Face/Kaggle uploads, no
  social or blog posts about the code. Commit locally and keep working on
  this PC. (This supersedes earlier release/posting rules.)
- CI no longer runs on push; use the local full test suite
  (`python -m pytest -q`) as the verification evidence.

## Browser and web sessions

- Use the user's **main Chrome** through the `browse` MCP tools
  (`tools.browse.*`) for every logged-in site: **Colab, AWS console/SSO,
  Kaggle, X, LinkedIn, Reddit, dev.to, Medium, ModelScope, Hugging Face**.
  Sessions, cookies and 2FA live in the main Chrome profile.
- Do **not** use the in-app browser (`tools.browser.*`) for these sites; it has
  no logins and hides the user's real session.
- `browse.status` + `browse.tabs({action:"list"})` are the first calls before
  any web work; open a new tab with `browse.navigate` when needed.

## Free compute

- Prefer free GPUs in this order: local RTX 3050, Colab, Kaggle.
- **BOINC Central** (`https://boinc.berkeley.edu/central/`, BUDA Docker jobs):
  evaluated 2026-12-22; main Chrome (browser `chrome-this-computer-2`) logged
  in as `atomzero` job submitter. Volunteer pool is **CPU-only in practice**
  (~731 active sporadic hosts, ~3.4 TFLOPS aggregate, no GPU tasks reported,
  ~32k unsent backlog). Not useful for GPU/LLM/JEPA-GPU work; only a niche for
  CPU-cheap embarrassingly parallel research batches if explicitly designed
  for ~4-6 GFLOPS single-CPU Docker jobs. Probe app `atomzero_probe`/variant
  `intel_cpu` exists; batches 295/296 were aborted after evaluation. Details:
  `docs/BOINC_CENTRAL_2026-12-22.md`. Keep volumes small, no public/secret
  data, retire batches.
- Paid capacity (Vast/AWS/Lium) only when a run cannot be done free; destroy
  instances immediately afterwards. No Vast balance; AWS has a small credit;
  Lium sponsorship balance ~$99.44 with `lium` CLI configured (`~/.lium/config.ini`,
  API key scoped Read/Rent/Manage; verify `lium ps` empty after use).
- For Colab endpoints prefer a Cloudflare quick tunnel (`cloudflared`, the
  notebook's tunnel cell prints the public URL) over the VPS reverse tunnel.
  The project does not publish the notebook, so paste the cell manually if the
  GitHub copy is stale.

## When stuck

- Do not keep pushing a single failing branch. When a gate fails or a problem
  resists two attempts, switch to a **mixed-expertise** attack: combine data
  collection, architecture changes (planner/formatter, verifier, recovery),
  stronger teachers, evaluation design, sandbox tooling, remote GPUs and
  subagents in parallel.
- Write down the exact blocker and the attempted variants first, then choose the
  mix that changes the failing signal rather than only the scale.
- Parallelize independent experiments (local + Colab + Kaggle) instead of
  running them one after another.

## Evidence discipline

- No release, capability, ASI/RSI or Terminal-Bench claim unless the
  pre-registered gate passed on frozen data.
- Keep failed runs and record exact pass/fail counts, hashes and blockers.
