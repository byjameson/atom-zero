# Citation calibration accepts a non-monotone probability map

`_normalize_calibration` in `src/atomzero/citation_gate.py` checks that the x
thresholds are sorted and that both lists are finite, but it never checks that
the y thresholds are non-decreasing. A calibration such as
`x=[0.0, 0.5, 1.0], y=[1.0, 0.0, 1.0]` is accepted and produces an inverted
gate: a hit with score 0.1 gets probability 0.8 while a hit with score 0.6
gets 0.2, so better evidence is rejected first. `atomzero.calibrate` only fits
isotonic maps, so such a file can only come from a hand-edited or corrupted
calibration.

Replace the selected x-sorted check statement so the y thresholds are also
required to be non-decreasing, with a clear `ValueError`. Valid monotone
calibrations must keep loading unchanged.
