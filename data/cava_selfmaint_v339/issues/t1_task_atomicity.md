# expert_router._score matches markers inside longer words

In `src/atomzero/expert_router.py`, route_text routes 'I manually washed the car.' and 'The policyholder called yesterday.' to document instead of abstain; 'My profile is ready.' and 'I debugged the issue.' receive false code scores.

expert_router._score must enforce word boundaries on alphanumeric ends for marker matching, preserving valid routes and standalone markers.
