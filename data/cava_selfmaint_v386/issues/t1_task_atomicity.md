# evaluation.verify_archive gate_id non-hex

In `src/atomzero/evaluation.py`, verify_archive checks only string type and length 16, accepting non-hex/uppercase gate IDs that archive_report never produces.

Validate that `gate_id` is a 16-character string containing only `0123456789abcdef`.
