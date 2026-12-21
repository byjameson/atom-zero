# ExpertManifest.validate accepts hash with trailing newline

In `src/atomzero/experts.py`, `ExpertManifest.validate` checks hashes with
`HEX64_RE.match(value.lower())` where `HEX64_RE = re.compile(r"^[0-9a-f]{64}$")`.
`$` matches before a trailing newline, so a 64-hex hash plus `"\n"` passes
validation and `LocalRegistry.verify()` can return `ok=True` for a tampered
manifest.

`ExpertManifest.validate` must reject `base_sha256`/`adapter_sha256` values
with a trailing newline as not exactly 64 lowercase hex characters, while
preserving valid 64-hex acceptance (including safe lowercasing of uppercase
input), short/non-hex rejection, slug checks, digest and publish/verify
behavior.
