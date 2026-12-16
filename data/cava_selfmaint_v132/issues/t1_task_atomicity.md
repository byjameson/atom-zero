# "Thank you" plus a question only gets the polite reply

In `ChatHuman.respond` (`src/atomzero/chat_human.py`) the
`elif "thank you" in low:` branch matches any message containing the phrase,
including one that also asks a question. "Thank you! What is the capital of
France?" is answered with "You are welcome." and the question is never sent to
the document search or the generator.

Replace the selected `reply = "You are welcome."` statement so a plain
thank-you keeps the polite reply, while a message that also looks like a
question is answered through the available generator.
