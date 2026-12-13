# Agent operating notes (read me first)

These are durable operating rules for this repository's assistant. They exist
because past sessions forgot them.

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
- Paid capacity (Vast/AWS) only when a run cannot be done free; destroy
  instances immediately afterwards. No Vast balance; AWS has a small credit.

## Evidence discipline

- No release, capability, ASI/RSI or Terminal-Bench claim unless the
  pre-registered gate passed on frozen data.
- Keep failed runs and record exact pass/fail counts, hashes and blockers.
