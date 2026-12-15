# V32-T1 ExpertManifest.from_dict aliases caller payload collections

Repair the nested `values = {key: value ...}` assignment inside
`ExpertManifest.from_dict(...)` in `src/atomzero/experts.py` with a single
region edit.

## Current defect

The dict comprehension copies values by reference. A caller who mutates
`payload["evals"]` or `payload["hardware"]` after `from_dict` changes the
constructed `ExpertManifest`.

## Required behavior

- `ExpertManifest` fields are independent snapshots of the payload's nested
  mutable values (`evals`, `hardware`); later caller mutation must not change
  the manifest.
- **Every allowed field** is preserved, including `name`, `version`, `base`,
  `base_sha256`, `adapter_sha256`, `license`, `data_statement`, `author`,
  `signature` and `created_at`. Do not replace `key in allowed` with a narrow
  subset.
- Scalar values and existing required-field validation stay unchanged.
- Non-mapping/JSON-compatible values keep their current behavior; a malformed
  non-JSON payload may still raise the same construction/validation error.
- Do not mutate the input payload.
- Replace only the `values = ...` assignment; keep the classmethod signature
  and return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v32_t1.py -q`.
