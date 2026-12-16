# A message that states a fact and asks a question only gets an acknowledgement

In `ChatHuman.respond` (`src/atomzero/chat_human.py`) the `elif extracted:`
branch runs before the document/generation fallback. Any message that contains
a fact pattern ("my name is ...", "I like ...", "remember that ...") is stored
and answered with "I will remember that.", even when the same message also asks
a question. For example "My name is Ali, what is the capital of France?"
stores the name but never answers the question.

Replace the selected `reply = "I will remember that."` statement so a plain
fact statement keeps the acknowledgement, while a message that also looks like
a question is answered through the available generator after the fact is
stored.
