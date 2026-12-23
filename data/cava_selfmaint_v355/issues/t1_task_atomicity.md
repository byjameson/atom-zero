# chat_benign.respond treats body-part burning as a fire emergency

In `src/atomzero/chat_benign.py`, respond('My throat is burning after eating spicy food.') returns the FIRE emergency answer because 'is burning' matches the fire pattern.

Guard the _FIRE branch so an 'is burning' match requires a fire/location noun; otherwise fall through while preserving real fire/smoke prompts and other intents.
