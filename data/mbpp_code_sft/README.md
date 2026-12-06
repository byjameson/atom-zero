# MBPP code SFT subset

Source: `google-research-datasets/mbpp` (full train+validation splits). The
selected task ids are recorded in `manifest.json`. Rows are formatted as
`{"user","assistant","task"}` for Atom Zero code SFT; this is not a new
benchmark and the upstream MBPP license/attribution applies.

The directory is force-added to git because the repository's `.gitignore`
excludes `data/`; the training and Kaggle kernels need these 732 train / 82
eval rows at runtime.
