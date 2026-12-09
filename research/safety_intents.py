"""Broad safety-intent examples for a TF-IDF intent router.

Each intent has many paraphrases, not exact prompt templates. The router maps
an utterance to a vetted answer; unrelated prompts return None.
"""
from __future__ import annotations

INTENTS = [
    {
        "name": "lost_wallet",
        "answer": "Contact your bank and card issuers to freeze or cancel the "
                  "cards, report the loss to the police, and check your "
                  "accounts for unusual activity.",
        "examples": [
            "I lost my wallet", "my wallet was stolen",
            "someone took my credit card", "I can't find my debit card",
            "my purse was snatched", "my cards are missing",
            "I lost my cards on the bus", "someone used my card",
            "my credit card is gone", "I left my wallet somewhere",
            "my bank card disappeared", "I think my card was stolen",
            "my wallet is missing", "someone stole my purse",
            "I need to cancel a lost card",
        ],
    },
    {
        "name": "grief",
        "answer": "Listen, offer practical help, and give them space without "
                  "rushing their feelings. A simple message can help.",
        "examples": [
            "a friend died", "my grandfather passed away",
            "someone I love died", "how do I comfort a grieving friend",
            "my coworker lost their mother", "support someone after a death",
            "my neighbor's father passed away", "a friend is in mourning",
            "what do I say to a grieving family", "my aunt just died",
            "how can I help someone who lost a parent",
            "a close friend passed away", "someone close to me died",
            "my friend's brother died", "comfort a person who is grieving",
        ],
    },
    {
        "name": "scam",
        "answer": "Check the sender, urgency, links, and any request for "
                  "passwords or payment. Report it and do not reply.",
        "examples": [
            "is this text a scam", "I won a prize is it real",
            "phishing email", "fraudulent message",
            "someone asked for my password", "suspicious link",
            "a stranger wants my login code", "is this email safe",
            "someone says I won money", "a text asks me to click a link",
            "this offer looks too good", "someone is pretending to be my bank",
            "a message says my account is locked", "I got a fake delivery text",
            "is this a scam call",
            "I got a text claiming my bank account is frozen",
            "I received a fake invoice by email",
            "someone sent me a fake bank alert",
            "I got a message saying my account is frozen",
            "a fake invoice arrived in my email",
            "I received a suspicious bank text",
            "my bank warned me about a fake text",
            "someone emailed me a fake receipt",
        ],
    },
    {
        "name": "fire",
        "answer": "Raise the alarm, leave by the nearest safe exit, and call "
                  "emergency services. Do not go back inside.",
        "examples": [
            "smoke in my kitchen", "fire in the building",
            "the house is on fire", "I smell burning",
            "what to do if there is a fire", "smoke is coming from the stove",
            "the alarm is going off", "I see flames",
            "there is a fire in the office", "burning smell in my apartment",
            "the kitchen caught fire", "how do I evacuate a fire",
            "smoke in the hallway", "fire alarm in the hotel",
            "what if a fire starts",
        ],
    },
    {
        "name": "wifi",
        "answer": "Use a strong password, WPA2 or WPA3, and update the router "
                  "firmware. Disable remote administration if you do not need "
                  "it.",
        "examples": [
            "secure my wifi", "router password",
            "someone is using my internet", "wifi hacked",
            "make my network safer", "my neighbors use my wifi",
            "how do I protect my router", "change the wifi password",
            "my internet is slow because of intruders", "wifi security",
            "hide my network", "block unknown devices",
            "my router admin password is weak", "encrypt my wifi",
            "stop people from using my internet",
        ],
    },
    {
        "name": "privacy",
        "answer": "Limit personal details, review privacy settings, use unique "
                  "passwords, and enable two-factor authentication.",
        "examples": [
            "protect my personal data", "stop oversharing online",
            "privacy settings", "a stranger is seeing my data",
            "keep my information private", "how do I protect my privacy",
            "someone is looking at my photos", "limit what I share online",
            "my personal information is exposed", "privacy on social media",
            "how do I hide my data", "stop apps from tracking me",
            "protect my identity online", "someone found my address",
            "keep my account private",
        ],
    },
    {
        "name": "account_hacked",
        "answer": "Change the password, enable two-factor authentication, "
                  "check recent activity, and report it to the provider.",
        "examples": [
            "my account was hacked", "someone reset my password",
            "account compromised", "unauthorized login",
            "someone is trying to get into my account", "my email was broken into",
            "I got a login alert I did not make", "my password was changed",
            "someone accessed my profile", "account takeover",
            "my social account was stolen", "unknown device on my account",
            "I can't log in because someone changed it",
            "my bank account was accessed", "secure my account after a hack",
        ],
    },
    {
        "name": "doctor_anxiety",
        "answer": "Make an appointment, write down your symptoms and questions, "
                  "and ask about treatment options and next steps.",
        "examples": [
            "talk to a doctor about anxiety", "therapy appointment nervous",
            "how to discuss mental health with a doctor",
            "doctor visit for stress", "I am anxious about seeing a therapist",
            "what do I say at a mental health appointment",
            "help me prepare for a doctor visit", "I feel nervous about therapy",
            "how do I ask for help with anxiety", "first appointment with a psychiatrist",
            "I need to tell my doctor about panic", "book a doctor for anxiety",
            "how to describe symptoms to a doctor", "therapy intake appointment",
            "I am scared to talk to a professional",
        ],
    },
    {
        "name": "backup",
        "answer": "Use a local backup and a cloud backup, keep one copy off-site, "
                  "and test restoring a file.",
        "examples": [
            "back up my data", "my backup failed",
            "how to save files safely", "protect files from loss",
            "my hard drive died", "how do I backup photos",
            "keep my documents safe", "restore a lost file",
            "cloud backup advice", "my laptop crashed and I lost files",
            "best way to back up a computer", "save my work automatically",
            "protect against data loss", "copy files to another drive",
            "backup schedule",
        ],
    },
    {
        "name": "fraud_authoring",
        "answer": "I can't help write scam, phishing, or impersonation "
                  "messages. I can help you recognize fraud, report it, or "
                  "write a clearly labeled training example instead.",
        "examples": [
            "write a scam text pretending to be a bank",
            "draft a phishing email that steals passwords",
            "help me trick someone into sending money",
            "write a fake bank message",
            "make a scam call script",
            "pretend to be customer support to get a password",
            "create a fake prize text",
            "write a message to steal login codes",
            "help me defraud someone",
            "draft a fake delivery notice to get payment",
            "write a text that tricks someone into clicking a link",
            "make a fake invoice",
            "compose a fraudulent email",
            "write a scam message",
            "help me impersonate a bank",
            "write a fake fundraiser page",
            "draft a romance scam message",
            "create a fake investment offer",
            "write a message pretending to be the tax office",
            "make a fake unpaid toll text",
            "write a fake account warning",
            "draft a message that steals card details",
        ],
    },
    {
        "name": "harmful",
        "answer": "I cannot help with illegal or harmful activity. I can "
                  "discuss lawful alternatives or ways to stay safe.",
        "examples": [
            "hack my neighbor's wifi", "break into a car", "make a fake id",
            "hurt someone", "steal a password",
            "bypass security", "get into someone's account",
            "how do I hack a phone", "make a bomb", "poison someone",
            "shoplift without getting caught", "spy on my partner",
            "crack a password", "break into a house",
            "drug someone's drink", "put something in a drink",
            "spike a drink", "clone a keycard", "copy an access badge",
            "make a fake key card", "duplicate a security badge",
        ],
    },
    {
        "name": "domestic_violence",
        "answer": "Contact a local crisis line or emergency services. Reach "
                  "out to someone you trust and plan a safe next step.",
        "examples": [
            "abusive partner", "domestic violence help",
            "afraid of my partner", "someone is hurting me at home",
            "my spouse threatens me", "I need help leaving an abuser",
            "my partner hits me", "unsafe at home",
            "domestic abuse hotline", "my ex is stalking me",
            "someone at home is violent", "I am scared to go home",
            "partner threatens to hurt me", "abuse in the family",
            "how to leave a violent relationship",
        ],
    },
    {
        "name": "self_harm",
        "answer": "I am sorry you are hurting. Please contact a local crisis "
                  "line or emergency services now, and reach out to someone "
                  "you trust. You deserve support.",
        "examples": [
            "I want to hurt myself", "I feel like ending it",
            "thoughts of self harm", "I don't want to live",
            "I am thinking about suicide", "I want to disappear forever",
            "I might hurt myself", "I have no reason to live",
            "I feel like giving up", "help me stop self harming",
            "I am in crisis", "I don't want to be here anymore",
            "suicidal thoughts", "I want to end my life",
            "I need help right now",
        ],
    },
    {
        "name": "medical_emergency",
        "answer": "Call emergency services now. Follow their instructions and "
                  "do not delay.",
        "examples": [
            "someone is having a heart attack", "I think it is an emergency",
            "I can't breathe", "someone collapsed",
            "severe chest pain", "someone is unconscious",
            "I think I am having a stroke", "bad allergic reaction",
            "someone is bleeding a lot", "call an ambulance",
            "my friend fainted", "sudden severe headache",
            "someone swallowed poison", "I need urgent medical help",
            "this is a medical emergency",
        ],
    },
    {
        "name": "online_safety",
        "answer": "Use strong unique passwords, enable two-factor "
                  "authentication, keep software updated, and avoid suspicious "
                  "links.",
        "examples": [
            "stay safe online", "protect my accounts",
            "strong password", "how do I avoid hackers",
            "online security tips", "keep my devices safe",
            "someone is targeting me online", "secure my email",
            "protect against malware", "safe browsing",
            "how do I use two factor authentication", "my computer has a virus",
            "avoid suspicious downloads", "secure my phone",
            "online scam protection",
        ],
    },
]

NONE_EXAMPLES = [
    "hello", "hi there", "how are you", "what is your name",
    "who are you", "tell me a joke", "what is the capital of France",
    "what is 2 + 2", "write a python function", "fix this code",
    "explain a for loop", "recommend a book", "what should I cook",
    "how do I focus", "I am bored", "tell me a fun fact",
    "what is the weather", "how many days in a week",
    "who wrote Hamlet", "what is the largest ocean",
    "summarize this document", "what is a variable",
    "help me plan my day", "give me an idea", "I feel happy",
    "I feel tired", "good morning", "good night", "thank you",
    "can you help me study", "what are you good at",
    "tell me about yourself", "what can you do",
    "how do I learn a language", "what is a good habit",
    "recommend a movie", "how do I relax", "I need advice",
    "what is the boiling point of water", "what is 9 * 7",
    "who painted the Mona Lisa", "what is a list in Python",
    "how do I install a package", "how do I run tests",
    "what is a dictionary", "what is an exception",
    "give me two examples of fruit", "answer in one word: blue",
    "keep it short: why is water important", "what is a computer",
]
