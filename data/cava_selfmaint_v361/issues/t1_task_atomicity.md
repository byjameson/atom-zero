# quickstart.ensure_hf_model malformed HF spec

In `src/atomzero/quickstart.py`, ensure_hf_model raises FileNotFoundError or odd errors for malformed remote HF repo specs instead of ValueError.

Accept a local HF directory or strict owner/name Hub repo id; raise ValueError for malformed remote specs such as bad, a/b/c, empty pieces, while a valid remote id with download=False still raises FileNotFoundError; preserve local dir behavior.
