# aisc_spec._default_generated_on resolves offset/Z created timestamps to the local calendar date

`_default_generated_on` in `src/atomzero/aisc_spec.py` slices `created[:10]`
from the evidence profile, so offset, trailing-Z and fractional timestamps are
interpreted in their written offset instead of the host-local calendar date.

In `_default_generated_on`, parse the profile `created` string as a full ISO
datetime after normalizing trailing Z/z to `+00:00`, accept offsets and
fractional seconds, convert aware values with `astimezone()`, and return the
host-local calendar date as `YYYY-MM-DD`. Keep date-only strings, naive
datetime strings, and invalid/missing `created` fallback to `calibration_date`
unchanged. Replace only the
`return date.fromisoformat(candidate).isoformat()` statement.
