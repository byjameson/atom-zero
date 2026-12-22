# agent_runner._repository_relative lacks Windows alias/segment validation

In `src/atomzero/agent_runner.py`, `agent_runner._packet` accepts `a.txt::$DATA`, `src/a.py:Zone.Identifier`, `src/foo /a.py`, `src/a.py.`, `src//a.py`, `src/./a.py`, `src/a.py\nb.py` and `pytest:tests/test_x.py:stream`; `prepare` also passes such packets.

`agent_runner._repository_relative` must reject ADS colon component syntax, trailing dot/space components, empty/dot segments and control characters, matching hardened agent_bridge behavior while preserving valid paths/checks.
