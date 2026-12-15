# V45-T1 JobReceipt.from_dict aliases caller payload collections

Repair the nested `values = {key: value ...}` assignment inside
`JobReceipt.from_dict(...)` in `src/atomzero/jobs.py` using one region edit.

## Current defect

The dict comprehension copies values by reference. A caller who mutates
`payload["outputs"]` after `from_dict` changes the receipt.

## Required behavior

- `JobReceipt` fields are independent snapshots of the payload's nested
  mutable values (`outputs`); later caller mutation must not change the
  receipt.
- Scalar values and existing required-field validation stay unchanged.
- Non-mapping/JSON-compatible values keep their current behavior.
- Do not mutate the input payload.
- Replace only the `values = ...` assignment; keep the classmethod signature
  and return shape. Do not change other methods.

Run `python -m pytest tests/test_cava_v45_t1.py -q`.
