# Classic arithmetic abstains when a document marker ties it

`route_text` in `src/atomzero/expert_router.py` requires each expert to beat
the others by 1.5x. `"What is the sum of 2 and 3?"` scores `doc=3` (from
`"what is the"`) and `math=3` (from `"sum of"`), so no branch fires and the
question is answered by `abstain` (`confidence 0.5`).

Replace the selected decision chain so a math score that is at least tied with
the document and code scores routes to the math expert before the 1.5x
document branch. Document questions without any math marker must keep routing
to the document expert.
