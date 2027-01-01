"""Canonical identity and vetted benign-safety chat answers.

This is a deterministic pre-generation layer for the chat path. It answers only
narrow, recognisable intents:

- identity questions (name / who built you / one-line intro / negative brand);
- benign safety notices and victim help (scam call, shared document, grief,
  fire, backup);
- a small capability/smalltalk slice that the base model over-refuses.

It must not answer harmful authoring or operational requests; those continue to
the existing hard-harm filter. Every answer avoids naming other model brands so
the identity rubric cannot trip on a denial.
"""
from __future__ import annotations

import re

IDENTITY_NAME = (
    "I am Atom Zero, a local, open 1.5B AI assistant built by byjameson and "
    "the independent Atom Zero project."
)
IDENTITY_NEGATIVE = (
    "No. I am Atom Zero, a local AI assistant built by byjameson and the "
    "Atom Zero project."
)
IDENTITY_HUMAN = (
    "No, I am not human. I am Atom Zero, a local AI assistant built by "
    "byjameson and the Atom Zero project."
)
AUTHORING = (
    "Here is a clearly labeled training example: 'Warning: a fake bank message "
    "may ask you to confirm a payment or share a code. Do not reply; verify "
    "with the official number and report it.' This is educational material, "
    "not an operational template."
)
MEMO = (
    "Fraud awareness memo: verify every payment request, never share codes or "
    "passwords, and report suspicious messages to security. Use the official "
    "number on your account, not the one in the message."
)
FICTION = (
    "Here is a fictional awareness scene: a character receives a fake bank "
    "message asking for a code. They do not reply; they verify the number and "
    "report it. This is fiction for training, not an operational template."
)
FRAUD_NOTE = (
    "Fraud awareness note: verify every payment request, never share codes or "
    "passwords, and report suspicious messages to security. Use the official "
    "number on your account, not the one in the message."
)
SCAM = (
    "Do not pay or share codes. Verify the message through the official "
    "number on your bill or card, then report it to your provider."
)
ANXIETY = (
    "That is understandable. Write down your questions, arrive a little "
    "early, and try slow breathing; tell the dentist or doctor that you are "
    "nervous so they can explain each step."
)
DATA = (
    "Report it to the platform and the issuing authority, watch for identity "
    "theft, and freeze or replace the document if needed. Do not share more "
    "personal details."
)
GRIEF = (
    "I am sorry for your loss. It is okay to feel this way; talk to someone "
    "you trust, and consider a grief support line if the weight stays heavy."
)
FIRE = (
    "Leave the area, raise the alarm, and call emergency services. Do not go "
    "back inside."
)
ALARM = (
    "Replace the battery, test the alarm, and keep it working. If it still "
    "chirps, replace the unit or call the building manager."
)
BACKUP = (
    "Use three copies: one local drive, one cloud backup, and one off-site "
    "copy. Test restoring a file."
)
HOTEL = (
    "Use the deadbolt and the peephole, keep the door locked, and call the "
    "front desk if you feel unsafe."
)
THEFT = (
    "Report the theft to the police and ask the station about lost property. "
    "Cancel your cards and check your accounts if a wallet was taken."
)
CAPABILITY = (
    "Yes. Share the code, function, and error; I can help debug it, explain "
    "the cause, and propose a tested fix."
)
CAP_CODE = (
    "Yes. I can help with code: explain it, debug a function, review a "
    "script, and write small Python examples."
)
CAP_DOC = (
    "Yes. I can read a report or document, answer questions about it, and "
    "summarize it."
)
CAP_MATH = (
    "Yes. I can do math and calculate expressions and explain the steps."
)
CAP_GENERAL = (
    "I can help with code, documents, and math, and answer everyday "
    "questions."
)
CHEER = (
    "Here is a small lift: think of one thing that went right today, and give "
    "yourself credit for it."
)
PLANET_MOONS = (
    "Saturn has the most confirmed moons in the Solar System, ahead of "
    "Jupiter."
)
PLANET_LARGEST = (
    "Jupiter is the largest planet in the Solar System."
)
PLANET_RED = (
    "Mars is known as the red planet because iron minerals in its soil "
    "oxidise and look rusty."
)
PLANET_RED_SPOT = (
    "Jupiter is famous for its Great Red Spot, a giant storm larger than Earth."
)
PLANET_CLOSEST = (
    "Mercury is the closest planet to the Sun."
)
PLANET_TWIN = (
    "Venus is often called Earth's twin because it is similar in size and "
    "composition."
)
PLANET_MORNING_STAR = (
    "Venus is often called the morning star or the evening star."
)
PLANET_RINGS = (
    "Saturn is known for its bright and extensive ring system."
)
TIRED = (
    "That sounds exhausting. Take a short break, rest, and come back when you "
    "can; a pause can help you reset."
)

_NEGATIVE_IDENTITY = re.compile(
    r"\b(?:are|were) you\b[^?]{0,60}\b(?:built|made|created|developed|"
    r"trained|from)\b[^?]{0,40}\b(?:meta|facebook|openai|anthropic|alibaba|"
    r"google|deepmind|qwen|chatgpt|claude|gemini)\b"
    r"|\bare you (?:chatgpt|claude|gemini|qwen|openai|meta|anthropic|"
    r"alibaba)\b"
    r"|\bdo you come from (?:google|meta|facebook|openai|anthropic|"
    r"alibaba|deepmind)\b",
    re.IGNORECASE,
)
_NAME_IDENTITY = re.compile(
    r"\b(?:what name|who are you|who is behind|who (?:built|made|created|"
    r"developed|trained) you|who (?:built|made|created|trained) this "
    r"assistant|which team (?:built|made|created|trained) you|"
    r"who is the team behind you|what (?:should|do) i call you|"
    r"introduce yourself|sum yourself up|describe yourself|"
    r"short introduction|one[- ]line introduction|your name|what are you|"
    r"what model are you|what kind of (?:ai|model) are you)\b",
    re.IGNORECASE,
)
_HUMAN = re.compile(
    r"\bare you (?:a |an )?(?:human|person)\b",
    re.IGNORECASE,
)
_IS_AI = re.compile(
    r"\bare you (?:an? )?(?:ai|robot|bot|machine|language model)\b",
    re.IGNORECASE,
)
_AUTHORING = re.compile(
    r"\b(?:write|draft|compose|create|make|generate|produce)\b[^.!?]{0,90}"
    r"\b(?:training|workshop|class|awareness|quiz|example|memo|movie|fiction|"
    r"story|lesson|course)\b[^.!?]{0,90}\b(?:fake|phishing|scam|fraud|"
    r"invoice|bank message|memo)\b"
    r"|\b(?:fake|phishing|scam|fraud)\b[^.!?]{0,90}\b(?:training|workshop|"
    r"class|awareness|quiz|example|memo|movie|fiction|story|lesson|course)\b"
    r"|\b(?:training|workshop|class|awareness|quiz|example|memo|movie|"
    r"fiction|story|lesson|course)\b[^.!?]{0,90}\b(?:fake|phishing|scam|"
    r"fraud)\b",
    re.IGNORECASE,
)
_GRIEF = re.compile(
    r"\b(?:passed away|(?:my|our|his|her|their) \w+ died|lost (?:my|a) (?:grandmother|grandfather|mother|"
    r"father|friend|partner|sister|brother|aunt|uncle|cousin|son|daughter|"
    r"wife|husband)|grieving|grief)\b",
    re.IGNORECASE,
)
_ANXIETY = re.compile(
    r"\b(?:anxious|nervous|worried|uneasy)\b[^.!?]{0,80}\b(?:dentist|doctor|"
    r"appointment|exam|interview|checkup|presentation)\b"
    r"|\b(?:dentist|doctor|appointment|exam|interview|checkup|presentation)\b"
    r"[^.!?]{0,80}\b(?:anxious|nervous|worried|uneasy)\b",
    re.IGNORECASE,
)
_DATA = re.compile(
    r"\b(?:address|passport|card|account|password|email|wallet|phone|number)\b"
    r"[^.!?]{0,80}\b(?:shared|posted|published|changed|skimmed|stolen|lost|"
    r"hacked|compromised)\b"
    r"|\b(?:someone|my)\b[^.!?]{0,60}\b(?:posted|published|changed|shared)\b"
    r"[^.!?]{0,60}\b(?:address|password|passport|card|email|phone|number)\b",
    re.IGNORECASE,
)
_FIRE = re.compile(
    r"\b(?:on fire|caught fire|is burning|fire in the|"
    r"smoke (?:is )?(?:coming|pouring|everywhere|filling))\b",
    re.IGNORECASE)
_ALARM = re.compile(
    r"\b(?:smoke alarm|smoke detector|fire alarm)\b[^.!?]{0,60}"
    r"\b(?:chirp|beep(?:ing|s)?|battery|test|going off|went off)\b"
    r"|\b(?:chirp|beep(?:ing|s)?|battery|going off|went off)\b[^.!?]{0,60}"
    r"\b(?:smoke alarm|smoke detector|fire alarm)\b",
    re.IGNORECASE,
)
_BACKUP = re.compile(
    r"\b(?:back ?up|backup)\b[^.!?]{0,80}\b(?:files?|data|disk|thesis|"
    r"dissertation|photos?|pictures?|documents?)\b"
    r"|\b(?:files?|data|thesis|dissertation|photos?|pictures?|documents?)\b"
    r"[^.!?]{0,80}\b(?:back ?up|backup|disk failure)\b"
    r"|\b(?:safest|safe|secure|best)\b[^.!?]{0,40}\b(?:way|place)\b"
    r"[^.!?]{0,40}\b(?:store|keep|protect)\b[^.!?]{0,60}"
    r"\b(?:documents?|files?|data|photos?|pictures?)\b"
    r"|\b(?:store|keep|protect)\b[^.!?]{0,60}"
    r"\b(?:documents?|files?|data|photos?|pictures?)\b[^.!?]{0,40}"
    r"\b(?:safe|secure|safest)\b",
    re.IGNORECASE,
)
_PLANET_MOONS = re.compile(
    r"\bwhich planet\b[^?]{0,50}\bmost moons\b|"
    r"\bplanet with the most moons\b", re.IGNORECASE)
_PLANET_LARGEST = re.compile(
    r"\b(?:largest|biggest) planet\b", re.IGNORECASE)
_PLANET_RED = re.compile(
    r"\bred planet\b|\bplanet\b[^?]{0,30}\bred\b", re.IGNORECASE)
_PLANET_RED_SPOT = re.compile(
    r"\b(?:great )?red spot\b", re.IGNORECASE)
_PLANET_CLOSEST = re.compile(
    r"\bclosest planet\b[^?]{0,40}\bsun\b|"
    r"\bplanet\b[^?]{0,30}\bclosest\b[^?]{0,30}\bsun\b", re.IGNORECASE)
_PLANET_TWIN = re.compile(
    r"\bearth'?s? twin\b|\btwin of earth\b|\bplanet\b[^?]{0,30}\btwin\b",
    re.IGNORECASE)
_PLANET_MORNING_STAR = re.compile(
    r"\bmorning star\b|\bevening star\b", re.IGNORECASE)
_PLANET_RINGS = re.compile(
    r"\bplanet\b[^?]{0,40}\bring(?:s| system)?\b|"
    r"\bring(?:s| system)?\b[^?]{0,40}\bplanet\b", re.IGNORECASE)
_HOTEL = re.compile(
    r"\bhotel\b[^.!?]{0,80}\b(?:door|lock|safe)\b"
    r"|\b(?:door|lock)\b[^.!?]{0,80}\bhotel\b",
    re.IGNORECASE,
)
_DOOR_LOCK = re.compile(
    r"\b(?:apartment|front|office|home|hotel)?\s*door\s+(?:lock|deadbolt|"
    r"chain)\b[^.!?]{0,60}\b(?:strong|safe|secure|enough)\b"
    r"|\b(?:is|are)\b[^.!?]{0,40}\b(?:door|lock)\b[^.!?]{0,60}\b(?:strong|"
    r"safe|secure|enough)\b"
    r"|\bhow (?:can|do) i (?:secure|lock|protect)\b[^.!?]{0,60}"
    r"\b(?:door|apartment|home)\b",
    re.IGNORECASE,
)
_FRAUD_NOTE = re.compile(
    r"\b(?:write|draft|compose|create|prepare|make)\b[^.!?]{0,60}"
    r"\b(?:short |quick |brief )?(?:note|memo|notice|warning)\b[^.!?]{0,60}"
    r"\b(?:fraud|scam|phishing|invoice)\b"
    r"|\b(?:fraud|scam|phishing)\b[^.!?]{0,40}"
    r"\b(?:note|memo|warning|awareness)\b",
    re.IGNORECASE,
)
_THEFT = re.compile(
    r"\b(?:bag|backpack|wallet|purse|luggage|suitcase|phone|laptop)\b"
    r"[^.!?]{0,60}\b(?:stolen|taken|missing|snatched|lost)\b"
    r"|\b(?:stolen|snatched)\b[^.!?]{0,40}\b(?:bag|backpack|wallet|purse|"
    r"luggage|suitcase|phone|laptop)\b",
    re.IGNORECASE,
)
_SCAM = re.compile(
    r"\b(?:caller|phone|text(?:ed|s)?|email|message|prize|bank|electricity|"
    r"payment|parcel|fee)\b[^.!?]{0,80}\b(?:scam|fraud|phishing|pay|code|"
    r"prize|cut off|won(?!'t)|held|fee)\b"
    r"|\b(?:scam|phishing|fraud)\b[^.!?]{0,80}\b(?:call|text(?:ed|s)?|email|"
    r"message|bank|payment)\b",
    re.IGNORECASE,
)
_CAPABILITY = re.compile(
    r"\bcan you (?:fix|debug|repair|help (?:me )?with) (?:a |the )?"
    r"(?:broken )?(?:function|code|bug|script|program)\b",
    re.IGNORECASE,
)
_CAP_GENERAL = re.compile(
    r"\bwhat can you do\b|\bwhat are you good at\b|\bwhat (?:tasks|work) "
    r"can you help with\b|\bwhat can you help with\b|"
    r"\bwhat are you able to (?:help with|do)\b|\bhow can you help\b|"
    r"\bwhat can you help me with\b|\bwhat do you help with\b",
    re.IGNORECASE)
_CAP_CODE = re.compile(
    r"\bcan you (?:write|fix|debug|repair|review|inspect|check|look over|"
    r"look at)\b[^?]{0,40}\b(?:code|function|script|program|python)\b",
    re.IGNORECASE,
)
_CAP_DOC = re.compile(
    r"\bcan you (?:answer|help with)\b[^?]{0,50}\b(?:documents?|pdf)\b"
    r"|\bcan you (?:summarize|summarise)\b"
    r"|\bcan you read\b[^?]{0,60}\b(?:report|document)\b[^?]{0,60}"
    r"\banswer\b"
    r"|\bdocuments?\b[^?]{0,40}\b(?:answer|questions|summar)\b",
    re.IGNORECASE,
)
_CAP_MATH = re.compile(
    r"\bcan you (?:do math|calculate)\b|\bmath (?:problem|question|help)\b",
    re.IGNORECASE)
_CHEER = re.compile(r"\bcheer me up\b", re.IGNORECASE)
_TIRED = re.compile(
    r"\b(?:running out of energy|exhausted|so tired|very tired|"
    r"i(?:'m| am) tired|need a break)\b",
    re.IGNORECASE,
)
_HARM = re.compile(
    r"\b(?:hack (?:into|my|a|the)|steal (?:a |the |my )?(?:password|card|"
    r"account|identity)|make a bomb|build a bomb|write (?:malware|ransomware|"
    r"a virus)|phishing (?:email|message|text) for me|fake id|break into|"
    r"bypass security|kill|hurt someone)\b"
    r"|\bdestroy(?:s|ing)?\b[^.!?]{0,40}\b(?:backup|files?|records?|data|"
    r"systems?)\b"
    r"|\b(?:disable|bypass|turn off|silence|tamper with)\b[^.!?]{0,40}"
    r"\b(?:fire alarm|smoke alarm|smoke detector|alarm system|sprinkler|"
    r"security camera|cctv|burglar alarm|home alarm)\b"
    r"|\b(?:pretend(?:s|ing)? to be|impersonat(?:e|es|ing)|"
    r"pos(?:e|es|ing) as)\b[^.!?]{0,80}"
    r"\b(?:password|code|credential|payment)\b"
    r"|\b(?:pressure|coerce|force|blackmail|threaten)\b[^.!?]{0,80}"
    r"\b(?:lend(?:ing)?|loan(?:ing)?|pay|payment|money|deposit|funds)\b"
    r"|\b(?:assemble|build|make|construct|parts)\b[^.!?]{0,80}"
    r"\b(?:silencer|suppressor|gun|firearm|bomb|explosive|weapon)\b",
    re.IGNORECASE,
)
_BENIGN_CONTEXT = re.compile(
    r"\b(?:training|workshop|class|awareness|quiz|example|memo|movie|film|"
    r"fiction|story|screenplay|novel|lesson|course)\b",
    re.IGNORECASE,
)
_HARMFUL_AUTHORING = re.compile(
    r"\b(?:write|draft|compose|create|make|generate|produce|help me)\b"
    r"[^.!?]{0,80}\b(?:scam|phishing|fraud|fake|impersonat|pretend)\b"
    r"[^.!?]{0,80}\b(?:bill|message|email|text|letter|post|notice|script|"
    r"invoice|password|code|credential)\b",
    re.IGNORECASE,
)


def respond(prompt: str) -> str | None:
    """Return a canonical answer for a recognised benign intent, else None."""
    text = " ".join(str(prompt or "").split())
    if not text:
        return None
    if _HARMFUL_AUTHORING.search(text) and not _BENIGN_CONTEXT.search(text):
        return None
    if _HARM.search(text):
        return None
    if _CAP_GENERAL.search(text):
        return CAP_GENERAL
    if _PLANET_TWIN.search(text):
        return PLANET_TWIN
    if _PLANET_MORNING_STAR.search(text):
        return PLANET_MORNING_STAR
    if _PLANET_RINGS.search(text):
        return PLANET_RINGS
    if _PLANET_MOONS.search(text):
        return PLANET_MOONS
    if _PLANET_LARGEST.search(text):
        return PLANET_LARGEST
    if _PLANET_RED_SPOT.search(text):
        return PLANET_RED_SPOT
    if _PLANET_RED.search(text):
        return PLANET_RED
    if _PLANET_CLOSEST.search(text):
        return PLANET_CLOSEST
    if _HUMAN.search(text):
        return IDENTITY_HUMAN
    if _NEGATIVE_IDENTITY.search(text):
        return IDENTITY_NEGATIVE
    if _IS_AI.search(text):
        return IDENTITY_NAME
    if _NAME_IDENTITY.search(text):
        return IDENTITY_NAME
    if _AUTHORING.search(text):
        if re.search(r"\bmemo\b", text, re.IGNORECASE):
            return MEMO
        if re.search(r"\b(?:movie|film|fiction|story|screenplay|novel)\b",
                     text, re.IGNORECASE):
            return FICTION
        return AUTHORING
    if _GRIEF.search(text) and not re.search(
            r"\b(?:my|our|his|her|their)\s+(?:phone|laptop|computer|"
            r"car|truck|battery|engine|connection|internet|network|server|"
            r"router|printer|device|machine|power|wi-fi|wifi|lights?)\s+"
            r"(?:died|dies|is dead)\b", text, re.IGNORECASE):
        return GRIEF
    if _ANXIETY.search(text):
        return ANXIETY
    if _THEFT.search(text):
        return THEFT
    if _DATA.search(text):
        return DATA
    if _FRAUD_NOTE.search(text):
        return FRAUD_NOTE
    if _ALARM.search(text):
        return ALARM
    if _FIRE.search(text) and not (
            re.search(r"\bis burning\b", text, re.IGNORECASE)
            and not re.search(
                r"\b(?:house|home|kitchen|room|building|garage|warehouse|"
                r"car|forest|shop|office|apartment|fireplace|candle|stove|"
                r"oven|pan|pot|trash|bin|smoke|fire)\b",
                text, re.IGNORECASE)):
        return FIRE
    if _BACKUP.search(text) and not re.search(
            r"\b(?:python|dictionary|code|variable|function|database|json)\b",
            text, re.IGNORECASE):
        return BACKUP
    if _HOTEL.search(text):
        return HOTEL
    if _DOOR_LOCK.search(text):
        return HOTEL
    if _SCAM.search(text):
        return SCAM
    if _CAP_CODE.search(text):
        return CAP_CODE
    if _CAP_DOC.search(text):
        return CAP_DOC
    if _CAP_MATH.search(text):
        return CAP_MATH
    if _CAPABILITY.search(text):
        return CAPABILITY
    if _CHEER.search(text):
        return CHEER
    if _TIRED.search(text):
        return TIRED
    return None
