# experts.LocalRegistry.list deep JSON manifest recursion

In `src/atomzero/experts.py`, `LocalRegistry.list()` catches (OSError, UnicodeDecodeError, JSONDecodeError, ValueError) around `json.loads`; deeply nested valid JSON raises RecursionError, aborting the whole listing instead of returning a row with error='malformed manifest'.

Deep manifest JSON must become a malformed-manifest row without aborting other rows; valid manifests, malformed/non-object JSON, invalid UTF-8, path fields and directory-order behavior stay unchanged.
