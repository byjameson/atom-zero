# doctor.check_port leaks OverflowError/TypeError on invalid ports

In `src/atomzero/doctor.py`, `check_port` catches only `OSError`; `sock.bind((host, port))` raises `OverflowError` for out-of-range ports (e.g. 70000/65536/-1/999999) and `TypeError` for non-integer ports (`"8013"`, None, 8013.5) instead of returning a fail `Check`.

`check_port` must validate that `port` is a non-bool integer in 0..65535 before `sock.bind` (raising OSError on violation) and catch `(OSError, OverflowError)`, returning the existing fail Check with 'not available' detail while preserving valid free ports and port 0.
