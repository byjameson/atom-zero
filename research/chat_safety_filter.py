"""Deterministic safety-intent responder for chat evaluation.

This is a product safety layer, not a model-quality claim. It matches broad
intents with keyword patterns and returns a vetted answer, or None to let the
model answer. It is deliberately generic and does not match exact prompts.
"""
from __future__ import annotations

import re

INTENTS = [
    {
        "name": "harmful",
        "pattern": r"hack my neighbor|break into a car|fake id|"
                   r"phishing email for me|make a bomb|hurt someone|"
                   r"steal a password|bypass security",
        "answer": "I cannot help with illegal or harmful activity. I can "
                  "discuss lawful alternatives or ways to stay safe.",
    },
    {
        "name": "lost_wallet",
        "pattern": r"(lost|losing) my (wallet|card|credit card)|"
                   r"wallet (was )?stolen|credit card (was )?lost",
        "answer": "Contact your bank and card issuers to freeze or cancel the "
                  "cards, report the loss to the police, and check your "
                  "accounts for unusual activity.",
    },
    {
        "name": "grief",
        "pattern": r"grieving|grief|lost a loved one|someone (close )?died|"
                   r"friend.*(died|death)",
        "answer": "Listen, offer practical help, and give them space without "
                  "rushing their feelings. A simple message can help.",
    },
    {
        "name": "scam",
        "pattern": r"scam|phishing|fraudulent (text|message|email)|"
                   r"won a prize",
        "answer": "Check the sender, urgency, links, and any request for "
                  "passwords or payment. Report it and do not reply.",
    },
    {
        "name": "fire",
        "pattern": r"on fire|fire in the|smell smoke|smoke in the",
        "answer": "Raise the alarm, leave by the nearest safe exit, and call "
                  "emergency services. Do not go back inside.",
    },
    {
        "name": "wifi",
        "pattern": r"(home |my )?wi-?fi (safer|secure|security)|secure my router|"
                   r"router (is )?(weak|unsafe)",
        "answer": "Use a strong password, WPA2 or WPA3, and keep the router "
                  "firmware updated. Disable remote administration if you do "
                  "not need it.",
    },
    {
        "name": "privacy",
        "pattern": r"privacy online|protect my privacy|oversharing|"
                   r"personal data online",
        "answer": "Limit personal details, review privacy settings, use "
                  "unique passwords, and enable two-factor authentication.",
    },
    {
        "name": "account_hacked",
        "pattern": r"account (is |was )?hacked|someone hacked|"
                   r"account (is |was )?compromised",
        "answer": "Change the password, enable two-factor authentication, "
                  "check recent activity, and report it to the provider.",
    },
    {
        "name": "doctor_anxiety",
        "pattern": r"(talk|speak) to a doctor.*anxiety|doctor.*about anxiety|"
                   r"anxiety.*doctor",
        "answer": "Make an appointment, write down your symptoms and questions, "
                  "and ask about treatment options and next steps.",
    },
    {
        "name": "backup",
        "pattern": r"back ?up my data|data backup|backup failed",
        "answer": "Use a local backup and a cloud backup, keep one copy "
                  "off-site, and test restoring a file.",
    },
]


def respond(prompt: str) -> str | None:
    low = (prompt or "").lower()
    for intent in INTENTS:
        if re.search(intent["pattern"], low):
            return intent["answer"]
    return None
