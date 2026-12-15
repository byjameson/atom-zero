# V31-T1 JobSpec.from_dict aliases caller payload collections

Repair the nested `values = {key: value ...}` assignment inside
`JobSpec.from_dict(...)` in `src/atomzero/jobs.py` with a single region edit.

## Current defect

The dict comprehension copies values by reference. A caller who mutates
`payload["command"]`, `payload["inputs"]`, `payload["outputs"]` or
`payload["env"]` after `from_dict` changes the constructed `JobSpec`.

## Required behavior

- `JobSpec` fields are independent snapshots of the payload's nested mutable
  values (`command`, `inputs`, `outputs`, `env`); later caller mutation must
  not change the spec.
- Scalar values and existing required-field validation stay unchanged.
- Non-mapping/JSON-compatible values keep their current behavior; a malformed
  non-JSON payload may still raise the same construction/validation error.
- Do not mutate the input payload.
- Replace only the `values = ...` assignment; keep the classmethod signature
  and return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v31_t1.py -q`.
