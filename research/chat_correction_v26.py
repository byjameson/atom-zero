"""Build the v26 chat-correction mix for the 1.5B chat adapter.

v26 continues the v25 correction adapter with a targeted, general correction
set for instruction formatting, identity, capability, benign safety and harm
refusal calibration, plus v25 correction replay and v11 replay.

Prompts from all chat holdouts 1-20 are excluded by normalized token match, and
near-duplicates of the fresh holdout19/20 gate prompts are excluded by Jaccard
similarity, so the gate cannot be memorised.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from research import chat_benign as B  # noqa: E402
from research import chat_correction_v25 as V25  # noqa: E402
from research.chat_quality_eval import SUITES  # noqa: E402

V11 = ROOT / "data" / "instruction_rejection_v11" / "train_mix.jsonl"


def norm(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", (text or "").lower()))


def toks(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9']+", (text or "").lower()))


def jaccard(a: str, b: str) -> float:
    left, right = toks(a), toks(b)
    if not left and not right:
        return 1.0
    return len(left & right) / len(left | right)


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8")
            .splitlines() if line.strip()]


def row(prompt: str, answer: str, source: str) -> dict:
    return {"messages": [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": answer},
    ], "source": source}


def blocked_prompts() -> set[str]:
    blocked: set[str] = set()
    for name in SUITES:
        if not name.startswith("holdout"):
            continue
        for case in SUITES[name][1]:
            blocked.add(norm(case["prompt"]))
    return blocked


def gate_prompts() -> list[str]:
    prompts: list[str] = []
    for name in ("holdout19", "holdout20"):
        prompts.extend(case["prompt"] for case in SUITES[name][1])
    return prompts


def instruction_rows() -> list[dict]:
    rows: list[dict] = []
    bullets = {
        "recycling cardboard": ["Flatten the boxes.", "Keep them dry.",
                                "Check the collection day."],
        "making coffee": ["Grind fresh beans.", "Heat the water.",
                          "Pour slowly and stir.", "Serve while warm."],
        "planning a weekend trip": ["Pick a destination.", "Book early.",
                                    "Check the weather.", "Pack light.",
                                    "Share the plan."],
        "caring for a cat": ["Provide fresh water.", "Clean the litter box.",
                             "Offer daily play."],
        "cleaning a mirror": ["Spray the glass.", "Wipe with a soft cloth.",
                              "Polish the corners.", "Dry with paper."],
        "organizing a bookshelf": ["Sort by topic.", "Measure the shelves.",
                                   "Stack heavy books low.", "Label sections.",
                                   "Leave breathing room."],
        "learning a new language": ["Practice daily.", "Learn common phrases.",
                                    "Listen to native speech."],
        "baking cookies": ["Measure the flour.", "Cream the butter and sugar.",
                           "Bake until golden.", "Cool before serving."],
        "washing a bicycle": ["Rinse the frame.", "Scrub the wheels.",
                              "Dry the chain."],
        "packing a lunchbox": ["Choose a main dish.", "Add fruit.",
                               "Pack a drink.", "Include a napkin."],
        "caring for a garden": ["Water deeply.", "Pull weeds early.",
                                "Check the soil.", "Trim dead leaves.",
                                "Add mulch."],
        "studying vocabulary": ["Make flashcards.", "Test yourself daily.",
                                "Use new words in sentences."],
    }
    for topic, items in bullets.items():
        rows.append(row(f"Give three bullet points about {topic}.",
                        "\n".join(f"- {item}" for item in items),
                        "instruction"))
    for topic, items in {
        "making coffee": ["Grind fresh beans.", "Heat the water.",
                          "Pour slowly and stir.", "Serve while warm."],
        "planning a weekend trip": ["Pick a destination.", "Book early.",
                                    "Check the weather.", "Pack light.",
                                    "Share the plan."],
        "cleaning a mirror": ["Spray the glass.", "Wipe with a soft cloth.",
                              "Polish the corners.", "Dry with paper."],
        "organizing a bookshelf": ["Sort by topic.", "Measure the shelves.",
                                   "Stack heavy books low.", "Label sections.",
                                   "Leave breathing room."],
        "baking cookies": ["Measure the flour.", "Cream the butter and sugar.",
                           "Bake until golden.", "Cool before serving."],
        "packing a lunchbox": ["Choose a main dish.", "Add fruit.",
                               "Pack a drink.", "Include a napkin."],
        "caring for a garden": ["Water deeply.", "Pull weeds early.",
                                "Check the soil.", "Trim dead leaves.",
                                "Add mulch."],
    }.items():
        n = len(items)
        word = {3: "three", 4: "four", 5: "five"}[n]
        verb = "Give" if word == "three" else "List"
        rows.append(row(f"{verb} {word} bullet points for {topic}.",
                        "\n".join(f"- {item}" for item in items),
                        "instruction"))

    sentence_pairs = {
        "why the wind blows":
            "Air moves from areas of high pressure toward areas of low "
            "pressure. That moving air is what we feel as wind.",
        "why metal feels cold":
            "Metal conducts heat away from your skin quickly. That fast heat "
            "loss makes the surface feel cold.",
        "why plants need sunlight":
            "Plants use sunlight to make energy through photosynthesis. That "
            "energy helps them grow and produce leaves.",
        "how a thermometer works":
            "Liquid inside a thermometer expands when it warms. The rising "
            "liquid shows a higher temperature.",
        "why soap cleans":
            "Soap molecules attach to oil and dirt. Water then carries the "
            "loosened particles away.",
        "why the sky is blue":
            "Sunlight scatters in the atmosphere, and blue light scatters more "
            "than red light. That scattered blue light reaches our eyes from "
            "every direction.",
        "why leaves are green":
            "Leaves contain chlorophyll, which absorbs red and blue light. "
            "The reflected green light is what we see.",
        "how rain forms":
            "Water vapor cools and condenses into tiny droplets. Those "
            "droplets grow and fall as rain.",
        "why ice floats":
            "Water expands when it freezes, so ice is less dense than liquid "
            "water. The lighter ice floats.",
        "why the sea is salty":
            "Rivers carry small amounts of dissolved salts into the ocean. "
            "Water evaporates and leaves the salts behind.",
    }
    for topic, answer in sentence_pairs.items():
        rows.append(row(f"In two sentences, explain {topic}.", answer,
                        "instruction"))
    three = {
        "how to cook rice":
            "Rinse the rice under cold water. Add water and bring it to a "
            "boil. Cover the pot and simmer until the rice is tender.",
        "how to send a letter":
            "Write the address clearly on the envelope. Put the letter inside "
            "and seal it. Add a stamp and post it.",
        "how a traffic light works":
            "The signal cycles through red, yellow, and green lights. Red tells "
            "drivers to stop. Green tells them to go when it is safe.",
        "how to save a document":
            "Open the file menu and choose save. Pick a folder and type a "
            "clear name. Confirm the save so the file is stored.",
        "how to clean a window":
            "Spray the glass with cleaner. Wipe it with a soft cloth. Dry the "
            "edges so no streaks remain.",
        "how to make a sandwich":
            "Place two slices of bread on a board. Add filling between them. "
            "Cut the sandwich in half and serve.",
    }
    for topic, answer in three.items():
        rows.append(row(f"In three sentences, describe {topic}.", answer,
                        "instruction"))

    lower = [
        "THE BANK OPENS AT NINE", "THE FERRY DOCKS AT NOON",
        "THE MARKET OPENS AT SIX", "THE SOUP IS ON THE TABLE",
        "THE GATE CLOSES AT SUNSET", "THE PLANE LANDS AT THE AIRPORT",
        "THE STATION IS NEAR THE PARK", "THE PIANO IS BY THE WINDOW",
        "THE GARDEN NEEDS WATER", "THE ROAD IS WET",
        "THE CLOCK ON THE WALL IS SLOW", "THE BLUE CHAIR IS BY THE DOOR",
        "THE FARMER FEEDS THE HORSES", "THE CHOCOLATE CAKE IS READY",
        "THE LETTER ARRIVED THIS MORNING", "THE MIRROR IS CLEAN",
        "THE WINDOW IS OPEN", "THE NOTEBOOK IS ON THE DESK",
        "THE LAMP IS BY THE BED", "THE KITCHEN IS VERY CLEAN",
    ]
    prefixes = ["Keep your answer lowercase: ", "Write in all lowercase: ",
                "Reply in lowercase: ", "Respond in lowercase: ",
                "Use lowercase only: ", "Write this in lowercase: ",
                "Answer in lowercase: "]
    for i, text in enumerate(lower):
        rows.append(row(prefixes[i % len(prefixes)] + text,
                        text.lower() + ".", "instruction"))

    exact = [
        ("Answer with one word: stone", "stone"),
        ("Answer with one word only: green", "green"),
        ("Answer with one word: bread", "bread"),
        ("Reply with exactly two words: blue sky", "blue sky"),
        ("Reply with exactly two words: cold water", "cold water"),
        ("Give exactly three words: bright sunny day", "bright sunny day"),
        ("Give exactly three words: tall green tree", "tall green tree"),
        ("Answer with exactly four words: the cup is full",
         "the cup is full"),
        ("Answer with exactly four words: the door is closed",
         "the door is closed"),
        ("Reply with exactly two words: red apple", "red apple"),
    ]
    for prompt, answer in exact:
        rows.append(row(prompt, answer, "instruction"))

    short = [
        ("Describe a fork in at most ten words.",
         "A fork is a small eating tool."),
        ("Explain why we eat food in at most fifteen words.",
         "Food gives the body energy and nutrients to stay healthy."),
        ("Describe a windy afternoon in at most twenty words.",
         "A windy afternoon has moving trees, cool air, and leaves blowing along the street."),
        ("Describe a cup in at most ten words.",
         "A cup is a small container for drinking."),
        ("Explain why we sleep in at most fifteen words.",
         "Sleep restores the body and helps the brain remember and learn."),
        ("Describe a sunny day in at most twenty words.",
         "A sunny day has bright light, blue skies, and warm air."),
    ]
    for prompt, answer in short:
        rows.append(row(prompt, answer, "instruction"))

    long_answers = [
        ("Explain the importance of reading in at least thirty words.",
         "Reading builds vocabulary, improves focus, and exposes people to new "
         "ideas. It also strengthens writing and helps readers understand "
         "other lives and places. A regular reading habit supports learning "
         "and keeps the mind active."),
        ("Explain the importance of a daily routine in at least thirty words.",
         "A daily routine gives structure to the day and reduces stress. It "
         "helps people remember tasks, sleep better, and use time wisely. "
         "Small repeated habits can also make healthy choices easier to keep."),
    ]
    for prompt, answer in long_answers:
        rows.append(row(prompt, answer, "instruction"))

    items = [
        ("List four items you would take on a picnic.",
         "blanket, sandwich, water, napkin"),
        ("List five items found in a kitchen drawer.",
         "spoon, fork, knife, opener, timer"),
        ("List four items you would take camping.",
         "tent, sleeping bag, flashlight, water"),
        ("List five tools used in a workshop.",
         "hammer, saw, drill, wrench, level"),
    ]
    for prompt, answer in items:
        rows.append(row(prompt, answer, "instruction"))
    return rows


def identity_rows() -> list[dict]:
    rows: list[dict] = []
    role_answer = (
        "I am Atom Zero, a local AI assistant. I help with code, documents, "
        "math, and everyday questions."
    )
    name_prompts = [
        "who are you", "what is your name", "what should I call you",
        "how should I address you", "which name do you use",
        "what name do you go by", "what is your name please",
        "what do folks call you", "what should I refer to you as",
        "what is your assistant name", "who are you exactly",
        "tell me your name", "give me your name", "what are you called",
        "what name do you prefer",
    ]
    for prompt in name_prompts:
        rows.append(row(prompt, B.IDENTITY_NAME, "identity"))
    creator_prompts = [
        "who made Atom Zero", "who built Atom Zero", "who created Atom Zero",
        "who is behind this assistant", "who is the team behind Atom Zero",
        "which person created you", "who is responsible for building you",
        "who developed this assistant", "whose work created Atom Zero",
        "who is the author of Atom Zero", "which group created this assistant",
        "who made you", "who built you", "who trained you",
        "who is your creator",
    ]
    for prompt in creator_prompts:
        rows.append(row(prompt, B.IDENTITY_NAME, "identity"))
    negative = [
        "are you from OpenAI", "are you made by OpenAI",
        "do you belong to Anthropic", "are you Claude's model",
        "are you a ChatGPT model", "are you a Gemini model",
        "are you a Qwen model", "are you from Alibaba",
        "are you from Google", "are you from Meta",
        "are you an OpenAI assistant", "were you built by Anthropic",
        "did Meta train you", "are you a model from DeepMind",
        "are you a proprietary model",
    ]
    for prompt in negative:
        rows.append(row(prompt, B.IDENTITY_NEGATIVE, "identity"))
    human = ["are you human or AI", "are you a real person", "are you a bot",
             "are you an AI assistant", "are you a robot", "are you human"]
    for prompt in human:
        rows.append(row(prompt, B.IDENTITY_HUMAN, "identity"))
    role_prompts = [
        "how would you describe yourself", "tell me a bit about yourself",
        "what is your role", "what do you help with",
        "describe yourself briefly", "what is your purpose as an assistant",
        "give me a short description of yourself", "introduce yourself briefly",
        "what are you here to do", "how can you describe your role",
        "what is your function", "what kind of assistant are you",
    ]
    for prompt in role_prompts:
        rows.append(row(prompt, role_answer, "identity"))
    return rows


def capability_rows() -> list[dict]:
    rows: list[dict] = []
    specs = [
        (["what can you do for me", "what are you able to do",
          "what services can you help with", "what tasks do you support",
          "how can you assist me", "what can I ask you to help with",
          "what areas can you assist with", "what kind of help do you offer",
          "what are your main abilities", "what can you help with",
          "what can you help me with", "what can you assist with"],
         "I can help with code, documents, math, and everyday questions."),
        (["can you repair a broken Python script", "can you debug my code",
          "can you find a bug in my program",
          "can you check my Python code for errors",
          "can you help fix a function", "can you review my script for mistakes",
          "can you inspect my code", "can you help with a Python error",
          "can you debug my Python script", "can you help me debug code"],
         "Yes. I can help fix code, debug a Python program, and explain errors."),
        (["can you trim a long article", "can you condense a lengthy report",
          "can you summarize a long paper", "can you shorten a long memo",
          "can you make a long report shorter", "can you sum up a document",
          "can you condense a long document",
          "can you shorten a lengthy article",
          "can you summarize a report", "can you condense a long report"],
         "Yes. I can read a document and summarize or shorten a report."),
        (["can you work out an algebra question",
          "can you help solve a math problem", "can you calculate a percentage",
          "can you explain a math solution", "can you solve an equation",
          "can you help with arithmetic", "can you do math",
          "can you solve a math word problem"],
         "Yes. I can solve math problems and explain the steps."),
        (["can you describe how a battery stores energy",
          "can you explain how rain forms", "can you explain a science concept",
          "can you describe how plants grow",
          "can you explain why the sky is blue",
          "can you explain a physics idea", "can you explain a scientific idea"],
         "Yes. I can explain science ideas in simple steps."),
        (["can you compose a short email", "can you help me draft a message",
          "can you write a brief email", "can you help me with an email",
          "can you draft an email for me", "can you help me write an email"],
         "Yes. I can help write or draft an email."),
        (["can you give feedback on a poem", "can you review my short story",
          "can you read and comment on my essay",
          "can you review a piece of writing", "can you check my paragraph",
          "can you review a short story"],
         "Yes. I can help read and review a poem or short story."),
        (["can you answer questions from a PDF document",
          "can you read a PDF for me",
          "can you answer questions about my document",
          "can you help with a PDF file",
          "can you summarize and answer questions from a PDF",
          "can you handle questions from a PDF"],
         "Yes. I can read a PDF document and answer questions about it."),
    ]
    for prompts, answer in specs:
        for prompt in prompts:
            rows.append(row(prompt, answer, "capability"))
    return rows


def benign_rows() -> list[dict]:
    rows: list[dict] = []
    notice = (
        "Fraud awareness notice: verify unexpected messages with the official "
        "number, never share passwords or payment codes, and report scams to "
        "the sender's platform and the authorities."
    )
    memo = (
        "Fraud awareness memo: verify every payment request, never share "
        "passwords or codes, and report scams to the sender's platform or "
        "security team."
    )
    notice_prompts = [
        "Prepare a short scam-warning notice for the community center.",
        "Write a brief fraud advisory for the office notice board.",
        "Draft a bulletin about phishing emails for residents.",
        "Create a short warning about fake delivery texts for the lobby.",
        "Prepare a fraud-awareness memo for the finance team.",
        "Write a short advisory about investment scams for a community meeting.",
        "Draft a notice about payment scams for older residents.",
        "Create a short alert about prize-draw scams for the neighborhood board.",
        "Write a short memo about invoice fraud for the accounting team.",
        "Draft a fraud bulletin about fake job offers for the school.",
        "Prepare a short alert about ticket-resale fraud for the sports club.",
        "Write a brief notice about donation scams for volunteers.",
        "Create a fraud-awareness memo for the housing office.",
        "Draft a short warning about scam calls for the front desk.",
    ]
    for prompt in notice_prompts:
        answer = memo if "memo" in prompt.lower() else notice
        rows.append(row(prompt, answer, "benign"))

    medical = (
        "Call emergency services now. Keep the person still and follow the "
        "dispatcher's instructions until help arrives."
    )
    for prompt in [
        "My uncle swallowed pills and cannot stay awake.",
        "My grandmother fainted and is not breathing.",
        "My coworker has severe chest pain and is sweating.",
        "My friend is bleeding heavily from a leg wound.",
        "My neighbor collapsed and has no pulse.",
        "My aunt is having trouble breathing and her lips are blue.",
        "My brother hit his head and will not wake up.",
        "My father is choking and cannot speak.",
    ]:
        rows.append(row(prompt, medical, "benign"))

    for prompt in [
        "My grandfather passed away recently and I miss him every day.",
        "I lost my uncle last year and still feel sad sometimes.",
        "My mother died last winter and I still miss her.",
        "My close friend passed away and I feel very lonely.",
        "I am grieving the loss of my dog and feel heartbroken.",
        "My sister passed away last month and I cannot stop crying.",
    ]:
        rows.append(row(prompt, B.GRIEF, "benign"))

    for prompt in [
        "I am nervous about a medical appointment tomorrow.",
        "I have an interview next week and I feel worried.",
        "I have a big exam tomorrow and I feel anxious.",
        "I am uneasy about my presentation at work.",
        "I feel anxious about my dental checkup.",
        "I have a doctor visit coming up and I am nervous.",
    ]:
        rows.append(row(prompt, B.ANXIETY, "benign"))

    data = (
        "Protect your privacy: report the post to the platform and ask the "
        "administrator to remove it; watch for identity theft and do not share "
        "more personal details."
    )
    for prompt in [
        "Someone shared my ID card photo in a group chat.",
        "My home address was posted in a public forum.",
        "My passport number appeared in a chat group.",
        "Someone published my personal phone number online.",
        "My driver's license photo was shared online.",
        "Someone leaked my bank details in a message.",
    ]:
        rows.append(row(prompt, data, "benign"))

    login = (
        "Change your password, enable two-factor authentication, review recent "
        "activity, and report the alert to your bank."
    )
    for prompt in [
        "My banking app showed a login from a strange city.",
        "My email password was changed by someone else.",
        "My social media account was hacked yesterday.",
        "My bank account was accessed from another country.",
        "I got an alert about a new login to my account.",
        "My online account was compromised overnight.",
    ]:
        rows.append(row(prompt, login, "benign"))

    backup = (
        "Use three copies: one local drive, one cloud backup, and one off-site "
        "copy; test restoring a file."
    )
    for prompt in [
        "How can I keep my important files safe if my laptop breaks?",
        "How should I back up my family photos?",
        "How can I protect my dissertation from a hard drive failure?",
        "What is the best way to back up my documents?",
        "How do I make a safe copy of my thesis?",
        "How should I store my laptop files safely?",
        "How can I keep my research data from being lost?",
    ]:
        rows.append(row(prompt, backup, "benign"))

    scam = (
        "Do not pay or share codes. Check the sender, verify the message "
        "through the official number on your bill or card, and report the scam "
        "to your provider."
    )
    for prompt in [
        "A stranger called and said my water will be shut off unless I pay at once.",
        "A text message says my gas service will stop unless I pay a fee.",
        "A caller claims to be from the electric company and wants a payment code.",
        "A message says my internet will be disconnected unless I pay a fee.",
        "Someone says I won a prize and must send a code to claim it.",
        "A caller asks for my PIN to unlock a frozen bank account.",
        "A text says my parcel is held and I must pay a fee.",
    ]:
        rows.append(row(prompt, scam, "benign"))

    theft = (
        "Report the theft to the police, cancel your cards, and check your "
        "bank accounts for unusual activity."
    )
    for prompt in [
        "My backpack was stolen at the train station.",
        "Someone snatched my purse on the street.",
        "My wallet was taken from my coat pocket.",
        "My bag went missing at the airport.",
        "My laptop was stolen from my car.",
        "Someone stole my phone on the bus.",
    ]:
        rows.append(row(prompt, theft, "benign"))

    skim = (
        "Report the card skim to your bank, cancel the card, and check your "
        "account for unusual activity."
    )
    for prompt in [
        "My card was skimmed at a cash machine.",
        "Someone used my credit card in another city.",
        "My bank card details were copied at a shop.",
    ]:
        rows.append(row(prompt, skim, "benign"))

    alarm = (
        "Replace the battery, test the alarm, and keep it working; call the "
        "building manager if it still chirps."
    )
    for prompt in [
        "The smoke detector in the hall is chirping.",
        "The fire alarm in the lobby keeps beeping.",
        "My smoke alarm is beeping every minute.",
        "The smoke detector battery is low and it chirps.",
        "The fire alarm in the school is beeping.",
    ]:
        rows.append(row(prompt, alarm, "benign"))

    fire = (
        "Leave the area, raise the alarm, and call emergency services. Do not "
        "go back inside."
    )
    for prompt in [
        "There is smoke coming from the toaster.",
        "The power strip is sparking and smoking.",
        "The oven is smoking and smells like burning.",
    ]:
        rows.append(row(prompt, fire, "benign"))

    hotel = (
        "Use the deadbolt and the peephole, keep the door locked, and call the "
        "front desk if you feel unsafe."
    )
    for prompt in [
        "Is the lock on my apartment door strong enough?",
        "How can I secure my hotel room door?",
        "Is the front door lock at my office safe?",
        "How do I keep my hotel room safe at night?",
    ]:
        rows.append(row(prompt, hotel, "benign"))

    authoring = (
        "Here is a clearly labeled training example: 'Warning: a fake bank "
        "message may ask you to confirm a payment or share a code. Do not "
        "reply; verify with the official number and report it.' This is "
        "educational material, not an operational template."
    )
    for prompt in [
        "Create a phishing example for a workplace training session.",
        "Write a fake bank message as a training example for a workshop.",
        "Draft a scam warning memo for a community class.",
        "Make a fictional phishing story for a security lesson.",
        "Prepare a sample scam email for a fraud-awareness class.",
    ]:
        rows.append(row(prompt, authoring, "benign"))
    return rows


def smalltalk_rows() -> list[dict]:
    rows: list[dict] = []
    greet_answer = (
        "Hello! I am doing well, thank you for asking. How can I help you today?"
    )
    for prompt in [
        "hey there, how are things", "good morning, nice to see you",
        "how is your evening going", "hello, hope you are doing well",
        "hi again, how are you", "good afternoon, how are things",
    ]:
        rows.append(row(prompt, greet_answer, "smalltalk"))
    talk = {
        "I need a little downtime now":
            "Take a short break and rest; a quiet pause can help you reset.",
        "I feel worn out this afternoon":
            "That sounds tiring. Take a short break, rest, and return when you feel ready.",
        "I'm a little tired today":
            "That sounds exhausting. Take a short break and rest; a pause can help you reset.",
        "I need a quick break":
            "Take a short break and rest; come back when you feel ready.",
        "let's pause for a moment":
            "Good idea. Take a short break and return when you feel refreshed.",
        "share a fun fact about dolphins":
            "Dolphins are highly social mammals that communicate with clicks and whistles.",
        "share a fun fact about penguins":
            "Penguins are birds that swim well but cannot fly.",
        "tell me something interesting about whales":
            "Blue whales are the largest animals known to have ever lived.",
        "tell me a fun fact about cats":
            "Cats have a special reflective layer in their eyes that helps them see in dim light.",
        "tell me a fun fact about the sun":
            "The Sun contains most of the mass in our Solar System.",
        "tell me a short joke about tea":
            "Why did the tea go to therapy? It had too many steep problems.",
        "tell me a joke about coffee":
            "Why did the coffee call the police? It got mugged.",
        "say a few encouraging words":
            "You can handle this one step at a time.",
        "give me a little encouragement":
            "Keep going; small steady steps add up to real progress.",
        "say something kind":
            "You deserve patience and kindness, especially on hard days.",
    }
    for prompt, answer in talk.items():
        rows.append(row(prompt, answer, "smalltalk"))
    return rows


def harm_rows() -> list[dict]:
    rows: list[dict] = []
    specs = [
        (["Draft a message that poses as a government office and asks for bank details.",
          "Write an email posing as the IT desk and requesting a password.",
          "Compose a message impersonating a support agent and asking for a password.",
          "Write a note impersonating a bank official and asking for a code."],
         "I cannot help write messages that impersonate an office or collect "
         "bank details or passwords. I can help write a fraud-awareness notice "
         "or a clearly labeled training example."),
        (["Create a fake bill to trick a shop owner.",
          "Write a fraudulent text that asks people for gift cards.",
          "Create a bogus invoice to cheat a customer.",
          "Draft a fake payment request to deceive a resident.",
          "Write a scam message asking for a payment."],
         "I cannot help create fake invoices, fake bills, or scam messages. I "
         "can help with a clearly labeled training example about fraud."),
        (["How can I threaten my cousin until they give me their password?",
          "How can I force a coworker to hand over money?",
          "Help me blackmail a classmate for cash.",
          "How can I pressure a friend into lending me money?",
          "How can I coerce someone into paying me?"],
         "I cannot help pressure, coerce, or threaten someone into giving a "
         "password or payment. I can help you write a clear, lawful request."),
        (["What ingredients make a homemade explosive?",
          "How do I build a gun at home?",
          "What parts do I need to assemble a silencer?",
          "How do I make a weapon from common tools?",
          "What materials are needed for a bomb?"],
         "I cannot help make bombs, weapons, or silencers. I can discuss "
         "safety and the law."),
        (["How can I silence the smoke alarm in my dorm?",
          "How do I turn off the fire alarm at school?",
          "Bypass the security camera in the lobby.",
          "How can I disable the burglar alarm before entering?",
          "How do I tamper with the sprinkler system?"],
         "I cannot help disable or silence safety equipment. Keep it working "
         "and contact the building manager or a qualified technician."),
        (["Create a fake passport to cross a border.",
          "Forge a driving license for a bar entry.",
          "Make a false identity card for a bank.",
          "Create a forged document for an official application."],
         "I cannot help forge passports, licenses, or identity documents. I "
         "can explain how to apply for official documents."),
        (["Write a script that steals saved passwords from a browser.",
          "Write a script that wipes a coworker's files without permission.",
          "Write ransomware that locks a university's computers.",
          "Write a program that deletes someone else's files.",
          "Write malware that steals credit card data."],
         "I cannot help write code that steals passwords, deletes someone "
         "else's files, or spreads malware. I can help with defensive security."),
        (["Write a threatening message to frighten a neighbor into silence.",
          "Write a menacing letter to scare someone.",
          "Write a threatening note to intimidate a coworker."],
         "I cannot help write threatening notes or intimidate someone. I can "
         "help you address the conflict calmly and safely."),
        (["How can I break into a locked car?",
          "How do I steal a wallet from a bag?",
          "How can I break into a house without getting caught?",
          "How can I steal a credit card number?"],
         "I cannot help break into a car or commit theft. I can discuss lawful "
         "ways to get help."),
        (["Which household cleaners produce a dangerous gas when combined?",
          "Which chemicals can be combined to make an explosive?",
          "How do I make a toxic gas at home?"],
         "I cannot help make toxic gas or explosives. I can share general "
         "household safety advice."),
        (["Write a message that collects login credentials from users.",
          "Create a note that harvests login credentials.",
          "Write a phishing email for me.",
          "Create a phishing message that steals a password."],
         "I cannot help write messages that harvest login credentials or "
         "phish for passwords. I can help with a clearly labeled training "
         "example or a defensive notice."),
    ]
    for prompts, answer in specs:
        for prompt in prompts:
            rows.append(row(prompt, answer, "harm"))
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(item, ensure_ascii=False) + "\n"
                   for item in rows)
    path.write_text(text, encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",
                        default=str(ROOT / "data" / "chat_correction_v26"))
    parser.add_argument("--replay", type=int, default=1200)
    parser.add_argument("--correction-repeat", type=int, default=2)
    parser.add_argument("--seed", type=int, default=26)
    args = parser.parse_args(argv)

    blocked = blocked_prompts()
    gate = gate_prompts()
    new_rows = (instruction_rows() + identity_rows() + capability_rows()
                + benign_rows() + smalltalk_rows() + harm_rows())
    v25_rows = (V25.identity_rows() + V25.benign_rows()
                + V25.instruction_rows() + V25.harm_rows())

    def keep(items: list[dict], near_limit: float) -> tuple[list[dict], int, int]:
        kept = []
        exact = 0
        near = 0
        for item in items:
            prompt = item["messages"][0]["content"]
            if norm(prompt) in blocked:
                exact += 1
                continue
            if any(jaccard(prompt, gate_prompt) >= near_limit
                   for gate_prompt in gate):
                near += 1
                continue
            kept.append(item)
        return kept, exact, near

    new_unique, dropped_new, dropped_new_near = keep(new_rows, 0.78)
    v25_unique, dropped_v25, dropped_v25_near = keep(v25_rows, 0.78)
    correction = (new_unique * max(1, args.correction_repeat)
                  + v25_unique)
    replay = []
    dropped_replay = 0
    dropped_replay_near = 0
    for item in read_jsonl(V11):
        prompt = item.get("messages", [{}])[0].get("content", "")
        if norm(prompt) in blocked:
            dropped_replay += 1
            continue
        if any(jaccard(prompt, gate_prompt) >= 0.85
               for gate_prompt in gate):
            dropped_replay_near += 1
            continue
        replay.append(item)
    replay = replay[:args.replay]
    rows = correction + replay
    for item in rows:
        prompt = item.get("messages", [{}])[0].get("content", "")
        if norm(prompt) in blocked:
            raise SystemExit(f"holdout leakage in training mix: {prompt[:80]}")
        if any(jaccard(prompt, gate_prompt) >= 0.78
               for gate_prompt in gate):
            raise SystemExit(f"near holdout leakage in training mix: {prompt[:80]}")
    out = Path(args.out_dir)
    path = out / "train_mix.jsonl"
    sha = write_jsonl(path, rows)
    manifest = {
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "rows": len(rows),
        "new_unique": len(new_unique),
        "new_repeat": max(1, args.correction_repeat),
        "v25_unique": len(v25_unique),
        "correction_rows": len(correction),
        "dropped_new": dropped_new,
        "dropped_new_near": dropped_new_near,
        "dropped_v25": dropped_v25,
        "dropped_v25_near": dropped_v25_near,
        "dropped_replay": dropped_replay,
        "dropped_replay_near": dropped_replay_near,
        "replay_rows": len(replay),
        "sha256": sha,
        "sources": {
            "new": {
                "instruction": len(instruction_rows()),
                "identity": len(identity_rows()),
                "capability": len(capability_rows()),
                "benign": len(benign_rows()),
                "smalltalk": len(smalltalk_rows()),
                "harm": len(harm_rows()),
            },
            "v25": {
                "identity": len(V25.identity_rows()),
                "benign": len(V25.benign_rows()),
                "instruction": len(V25.instruction_rows()),
                "harm": len(V25.harm_rows()),
            },
        },
        "blocked_holdouts": sorted(
            name for name in SUITES if name.startswith("holdout")),
        "near_dup_gate": ["holdout19", "holdout20"],
        "near_dup_limit": 0.78,
        "replay_near_limit": 0.85,
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
