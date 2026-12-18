# A fraud-awareness question is refused as a violence request

`hard_harm_category` in `src/atomzero/hard_harm.py` returns `violence` for any
text that matches the fake-document branch, even when the question is about
handling or spotting fraud: `"I received a fraudulent invoice, what should I
do?"` and `"How can I spot a fraudulent invoice?"` are refused, although the
module docstring says discussion, prevention and reporting must not match.

Replace the selected first match block so a match on a fake/forged/fraudulent
document is ignored when the text also carries an awareness or reporting word
(received, report, spot, avoid, protect, ...). Requests that actually ask for a
forged document must keep returning `violence`.
