# Expert manifests and local registry

`src/atomzero/experts.py` is the first slice of the expert marketplace: a
verifiable adapter manifest plus a local registry.

## Manifest

```json
{
  "name": "tr-legal-qa",
  "version": "1.0.0",
  "base": "byjameson/atom-zero-1.5b",
  "base_sha256": "<64 hex>",
  "adapter_sha256": "<64 hex>",
  "license": "Apache-2.0",
  "data_statement": "public + consented; no PII",
  "evals": {"heldout": 0.61, "safety": "pass"},
  "hardware": {"min_vram_gb": 6},
  "author": "byjameson",
  "signature": "",
  "created_at": "2026-12-08T00:00:00Z"
}
```

`validate()` checks the slug, version, base, license, data statement and both
64-hex hashes. `digest()` is a canonical SHA-256 over the manifest (signature
excluded).

## Registry

```python
from atomzero.experts import ExpertManifest, LocalRegistry, sha256_file

manifest = ExpertManifest(
    name="tr-legal-qa",
    version="1.0.0",
    base="byjameson/atom-zero-1.5b",
    base_sha256="a" * 64,
    adapter_sha256=sha256_file("adapter.safetensors"),
    license="Apache-2.0",
    data_statement="public + consented; no PII",
)
registry = LocalRegistry("data/experts")
registry.publish(manifest, "adapter.safetensors")
print(registry.verify("tr-legal-qa", "1.0.0"))
```

`publish()` recomputes the adapter hash and refuses a mismatch; `verify()`
recomputes the adapter hash and the manifest digest. A tampered adapter fails.

## Tests

`tests/test_experts.py` — 6 tests: validation, roundtrip/digest, publish and
verify, tamper detection, hash mismatch, duplicate publish.

## Limits

- No signatures yet: `signature` is a placeholder. Key management and
  revocation are a later slice.
- No network registry or download accounting; this is the local format first.
- `base_sha256` must be supplied by the publisher; the tool cannot hash a
  remote base model without downloading it.
