# A document pronoun beats an imperative code request

`route_text` in `src/atomzero/expert_router.py` scores markers by substring and
lets the document list win on pronouns. `"which"` is a strong document marker,
so an imperative code request such as
`"Fix the test which fails on Windows"` is routed to the document expert
(`doc=3`, `code=0`) even though it asks for a code fix.

Replace the selected decision chain so an imperative code marker
(`CODE_PRIMARY`) gives the code score a decisive boost before the experts are
compared. Routing for document questions that do not carry an imperative code
verb must stay unchanged.
