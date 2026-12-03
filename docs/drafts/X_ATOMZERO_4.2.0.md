# X thread

1/4
Atom Zero 4.2.0 is out: a 300M local model with a new 1.5B-token base.
Held-out bits-per-byte: 1.4738 → 1.1717 (-20.5%).

2/4
The point is what did not move: safety 40/40, self-harm 16/16, exact copy
81.0%, and 1,000-row multi-turn 100% final / 91.4% both / 20.15% drift. The
new base handles support turns; identity and safety stay on the 4.1.0 paths.

3/4
Try it: `pip install atomzero==4.2.0`. The 63M tier runs on CPU; the 300M
tier needs a small GPU.

Examples: exact JSON copy, cited document answers, on-topic follow-ups, and a
kind crisis response.

4/4
Release notes and honest limits:
https://github.com/byjameson/atom-zero/releases/tag/v4.2.0
