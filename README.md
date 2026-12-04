# Atom Zero website

Static landing page for `https://byjameson.github.io/atom-zero/`.

- Source of truth: this `site/` folder on `main`.
- Published branch: `gh-pages` (root).
- Deploy updates with:

```bash
git subtree push --prefix site origin gh-pages
```

If the branch rejects a non-fast-forward update:

```bash
git subtree push --prefix site origin gh-pages --force
```

The page is plain HTML/CSS/JS, no build step and no external tracking.
