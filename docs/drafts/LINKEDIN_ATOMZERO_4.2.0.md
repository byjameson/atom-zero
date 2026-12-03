Small-model releases often improve one number and quietly break another. Atom
Zero 4.2.0 is our attempt to avoid that trade.

The new 300M base was trained on 1.5 billion tokens. Held-out bits-per-byte
falls from 1.4738 to 1.1717 (-20.5%). But identity, safety, factual, copy and
benign turns stay on the proven 4.1.0 paths; the new base only takes the
support/general turns. The router picks one of four 286.6M paths per turn, so
inference cost stays near a 286.6M model.

On a pre-specified 1,000-row held-out multi-turn set, 4.2.0 ties 4.1.0 on
final-turn usefulness (100%), both-turn usefulness (91.4%) and per-turn
usefulness (95.7%), and improves topic drift to 20.15%. Safety is 40/40,
self-harm 16/16, exact structured copy is 81.0%.

What can you do with it?
- Copy JSON or key/value records byte-exactly.
- Ask a local document a question and get the source names.
- Ask a follow-up that stays on topic.
- Handle a crisis disclosure with a boundary and a referral.
- Run the 63M tier on CPU or the 300M tier on a small GPU.

Install: pip install atomzero==4.2.0
Release: https://github.com/byjameson/atom-zero/releases/tag/v4.2.0

Honest limits: 1.5B tokens, not the full 6B budget; 512-token context;
English-only; no AGI or ASI claim. Negative results stay in the public record.
