# temporal.assess_validity inverted validity window

In `src/atomzero/temporal.py`, `assess_validity()` never checks that `valid_until >= valid_from`; an inverted window yields contradictory `not_yet`/`expired` statuses with nonsensical day counts instead of raising ValueError.

An inverted window (`valid_until < valid_from`) must raise ValueError identifying the window ordering for any `as_of`; equal bounds remain valid on that day; normal valid/not_yet/expired/single-bound/undated windows, day counts and `filter_as_of` control behavior stay unchanged.
