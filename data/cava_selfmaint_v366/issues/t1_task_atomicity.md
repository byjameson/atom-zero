# teacher_verification._validated_result unhashable reason_code crashes

In `src/atomzero/teacher_verification.py`, Malformed reason_code values that are unhashable JSON shapes (list/dict/tuple) leak TypeError from 'reason not in allowed' instead of the documented ValueError.

Check isinstance(reason, str) before membership test so unhashable reason codes raise the documented ValueError('result.reason_code is not valid for status') from verification_event, preserving valid reason codes.
