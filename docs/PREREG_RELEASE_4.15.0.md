# Pre-registration: Atom Zero 4.15.0 release gate

Frozen after the v29 chat gate pass (holdout24 94/100, holdout25 40/40,
holdout18 40/40) and before any 4.15.0 package build or publication. This
release pairs the unchanged 4.14.0 eight exact-skill tools (v9) with the v27
chat correction adapter and the v28/v29 deterministic safety/benign layer
fixes.

## Scope

- Version **4.15.0**.
- Tools: `time_add_minutes`, `date_weekday`, `gcd_integer`, `collatz_integer`,
  `fibonacci_integer`, `factorial_integer`, `prime_integer`, `modpow_integer`
  (all version 9, stage `eight-domain-adapter`), unchanged from 4.14.0.
- Chat correction adapter: v27, SHA-256
  `d646c05db752753adaaac54fc2ef6c09b9fd4a26c8cd9d9e9a8da0bf769fea3f`,
  paired with `atomzero.chat_benign` and `atomzero.chat_safety_filter`
  (impersonation grammar, gift-card scam, planet facts, harmful
  backup-destruction guard).
- Verifier/format pipeline: 4.11.0 pipeline unchanged (64/65).

## Acceptance criteria (all required)

1. v29 chat gate: `chat_v29_gate.json` `all_passed: true`; holdout24
   94/100, holdout25 40/40, holdout18 40/40; adapter SHA matches; suite
   hashes match; runtime recorded.
2. Eight-domain gate (`skill_v28_eightdomain_gate.json`) and final product
   route gate (`product_route_gate_eightdomain_final.json`) pass; exactly the
   eight v9 tools; all holdouts 100/100 direct and routed; chat14 over-routing
   0/40.
3. Pipeline `skill_v24_pipeline.json` 64/65; guards floors as in 4.13/4.14.
4. Product/portable CI job green with zero failures; research harness tests
   run as an informational, non-blocking job and their failures are disclosed
   in the release record. (The 4.15.0 CI workflow uses ubuntu-22.04 and Python
   3.11.9 to match the local product stack.)
5. Version metadata 4.15.0 in `pyproject.toml` and `src/atomzero/__init__.py`;
   wheel/sdist build; clean install smoke test; packaged tools exactly the
   eight v9 tools.
6. Release record lists all failed chat gates (v26/v27/v28) and the broad
   holdout11 diagnostic (93/100 v27 stack; historical 74/100 base+layers) as
   disclosed caveats, not gates.
7. Publish only if approved: GitHub release `v4.15.0`, PyPI `atomzero 4.15.0`,
   Hugging Face and ModelScope adapter v27, project site, and social posts.

## Claim boundary

Narrow frozen-rubric chat correction with the product safety/benign layers
plus deterministic routing for the eight frozen exact-skill prompt families.
No general chat, general safety, architecture, scale, Terminal-Bench,
hosted-demo, ASI or RSI claim. Raw adapters remain unsafe without the safety
layer.
