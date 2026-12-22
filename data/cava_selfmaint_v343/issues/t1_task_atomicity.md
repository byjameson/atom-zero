# chat_human.looks_like_question matches question words as raw prefixes

In `src/atomzero/chat_human.py`, looks_like_question('However, I like tea.') returns True; Whatever/Whoever/Whichever/Whenever/Wherever statements are misclassified as questions because question-start words are matched as raw string prefixes.

looks_like_question must match question-start words at whole first-word boundaries (and multi-word tell me about), preserving question-mark detection, real question starts, bare words, plain statements and fact-turn handling.
