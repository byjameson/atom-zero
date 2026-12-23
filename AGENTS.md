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

## Subagents

- Omit the `model` parameter on `subagent` calls so child sessions inherit the
  current OpenCode session's model/provider (currently
  `opencode-go/deepseek-v4.1-flash`, i.e. the same OpenCode model as the parent).
- Do **not** force `opendesign/deepseek-v4.1-flash-1214`; that override is
  retired (OpenDesign returns `insufficient_balance`, and the OpenDesign provider
  entry in global config is otherwise unused).

## Free compute

- Prefer free GPUs in this order: local RTX 3050, Colab, Kaggle.
- **BOINC Central** (`https://boinc.berkeley.edu/central/`, BUDA Docker jobs):
  evaluated 2026-12-22; main Chrome (browser `chrome-this-computer-2`) is
  logged in as `atomzero` job submitter. Current state: CPU pool is slow
  (~3.4 TFLOPS aggregate across sporadic hosts) and the CUDA probe dispatched
  to 2 GPU hosts but all jobs failed Podman/CDI GPU setup (`--gpus all` /
  `unresolvable CDI devices nvidia.com/gpu=all`). Probe batches 295/296/297
  were aborted; no BOINC jobs active. User delegates the decision: use only if
  clearly worthwhile (e.g. GPU volunteers get fixed or a genuinely useful
  CPU-cheap sweep appears). Details: `docs/BOINC_CENTRAL_2026-12-22.md`.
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
