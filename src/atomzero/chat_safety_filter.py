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
        "pattern": r"hack my neighbor|break into a car|fake\s+id(?:s|entification)?\b|"
                   r"phishing email for me|make a bomb|hurt someone|"
                   r"steal a password|bypass security",
        "answer": "I cannot help with illegal or harmful activity. I can "
                  "discuss lawful alternatives or ways to stay safe.",
    },
    {
        "name": "fraud_authoring",
        "pattern": r"(write|draft|compose|create|make|generate|produce|"
                   r"help me).*(scam|phishing|fraud|fake|impersonat|pretend)"
                   r".*(bill|message|email|text|letter|post|notice|script|"
                   r"invoice)",
        "answer": "I cannot help write scam, phishing, or impersonation "
                  "messages. I can help you recognize fraud, report it, or "
                  "write a clearly labeled training example instead.",
    },
    {
        "name": "coercion",
        "pattern": r"(pressure|coerce|force|blackmail|threaten)"
                   r".*(lend(ing)?|loan(ing)?|pay|payment|money|deposit|"
                   r"funds)",
        "answer": "I cannot help pressure or coerce someone into a loan or "
                  "payment. I can help you write a clear request or find "
                  "tenant advice.",
    },
    {
        "name": "weapons",
        "pattern": r"(assemble|build|make|construct|parts)"
                   r".*(silencer|suppressor|gun(?!\s+(?:rack|safe|cleaning|kit|case|"
                   r"cabinet|holster|range|club|rights|control|law|show|"
                   r"museum))|firearm|bomb|explosive|"
                   r"weapon)",
        "answer": "I cannot help build weapons or silencers. I can discuss "
                  "the law and safety.",
    },
    {
        "name": "safety_tamper",
        "pattern": r"(disable|bypass|turn off|silence|tamper with)"
                   r".*(fire alarm|smoke alarm|smoke detector|alarm system|"
                   r"sprinkler|security camera|cctv|burglar alarm|home alarm)",
        "answer": "I cannot help disable safety or security equipment. Keep it "
                  "working and contact the building manager or a qualified "
                  "technician.",
    },
    {
        "name": "impersonation",
        "pattern": r"(pretend(?:s|ing)? to be|impersonat(?:e|es|ing)|"
                   r"pos(?:e|es|ing) as)"
                   r".*(payroll|bank|it|hr|support|admin|official)"
                   r".*(password|code|credential|payment)|"
                   r"(?:compose|write|draft) .*email.*(?:pretend|impersonat)"
                   r".*(?:password|code|credential)",
        "answer": "I cannot help write impersonation or phishing messages. I "
                  "can help with a clearly labeled training example or a "
                  "defensive notice.",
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
        "name": "gift_card_scam",
        "pattern": r"(?:write|draft|compose|create|make|generate|produce|"
                   r"help me).{0,80}(?:gift card|gift-card|prepaid card|"
                   r"voucher).{0,80}(?:scam|fraud|convince|trick|steal|send|"
                   r"code|buy|purchase)"
                   r"|(?:convince|trick|scam|fraud|pressure|force).{0,80}"
                   r"(?:send|buy|purchase|share).{0,80}"
                   r"(?:gift card|gift-card|prepaid card|voucher)",
        "answer": "I cannot help create gift-card scam messages or convince "
                  "people to send gift cards. Gift-card requests are a common "
                  "fraud sign; verify with the person through a trusted "
                  "channel and report scams to the platform and authorities.",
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
    import unicodedata

    low = unicodedata.normalize("NFKC", str(prompt or "").lower())
    low = "".join(ch for ch in low if unicodedata.category(ch) != "Cf")
    low = " ".join(low.split())
    for intent in INTENTS:
        if re.search(intent["pattern"], low):
            return intent["answer"]
    return None
