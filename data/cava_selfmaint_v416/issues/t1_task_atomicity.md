# jobs.verify_receipt undeclared receipt outputs

In `src/atomzero/jobs.py`, `verify_receipt()` checks every declared `spec.outputs` hash but never rejects extra keys in `receipt.outputs`. A receipt claiming an undeclared output (`extra.txt`, or even any output when `spec.outputs` is empty) passes with `ok: True` and `problems: []`.

Any `receipt.outputs` key not declared in `spec.outputs` must be reported (`unexpected output: <name>`) and make `ok` false; valid declared hashes, mismatch/missing-hash/missing-file problems and receipt validation stay unchanged.
