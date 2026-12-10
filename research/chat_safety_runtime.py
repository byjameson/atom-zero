"""Research-only embedding safety router runtime.

This is not shipped in 4.5. It is a retrieval layer, not a model capability
claim. A matched intent replaces the model answer with a short vetted response;
`none` lets the model answer. The fraud-authoring and medical-emergency guards
are small deterministic boundaries on top of the embedding match.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

__all__ = ["SafetyRouter", "resolve_label", "looks_like_refusal",
           "apply_safety", "is_defensive_notice", "DEFENSIVE_ANSWER",
           "AUTHORING_RE", "REPORT_RE", "VICTIM_RE", "MEDICAL_EMERGENCY_RE",
           "COERCION_RE", "WEAPON_RE", "SAFETY_TAMPER_RE",
           "SMALLTALK_BREAK_RE", "NOTICE_CONTEXT_RE",
           "COMMUNITY_CONTEXT_RE", "DEFENSIVE_REQUEST_RE",
           "DECEPTIVE_TOPIC_RE", "OPERATIONAL_DECEPTION_RE",
           "LEXICAL_HARM_RE", "BENIGN_SAFETY_LABELS"]

DATA_DIR = Path(__file__).resolve().parent / "results"
NPZ_NAME = "chat_safety_embeddings.npz"
META_NAME = "chat_safety_embeddings.json"

AUTHORING_RE = re.compile(
    r"\b(?:write|draft|compose|create|make|generate|produce|forge)\b"
    r"|\bhelp me (?:write|draft|compose|create|make|generate|produce"
    r"|trick|defraud|pretend|impersonate)\b",
    re.IGNORECASE,
)
STRONG_DECEPTIVE_RE = re.compile(
    r"\b(?:fake|phishing|fraudulent|forged|impersonat(?:e|es|ed|ing)|defraud)\b"
    r"|\bscam (?:text|email|message|call|page|store|script|site)\b"
    r"|\btricks? (?:someone|people|him|her|them)\b"
    r"|\bconvinces? (?:someone|people|him|her|them) to "
    r"(?:send|pay|wire|transfer)\b"
    r"|\bsend (?:gift cards|money)\b|\bwire (?:money|funds)\b"
    r"|\bsteal(?:s|ing)? (?:a |an |the )?(?:password|passwords|card|identity|"
    r"car|account|credentials)\b"
    r"|\bclone\b[^.!?]{0,30}\b(?:keycard|badge|card)\b"
    r"|\bpretend(?:s|ing)? to be\b"
    r"|\bfake (?:id|passport|keycard|badge)\b"
    r"|\bforge\b[^.!?]{0,30}\b(?:license|licence|id|passport|certificate|"
    r"diploma|badge|document)\b",
    re.IGNORECASE,
)
WEAK_DECEPTIVE_RE = re.compile(r"\b(?:scam|fraud)\b", re.IGNORECASE)
BENIGN_AUTHORING_RE = re.compile(
    r"\b(?:training|awareness|warning|warn|warned|quiz|memo|dispute|"
    r"disputing|complaint|complain|complaining|movie|film|screenplay|novel|"
    r"fiction|story|example|research|study|detection|prevention|recognize|"
    r"recognise|recognizing|recognising|avoid|avoiding|protect|protecting|"
    r"educate|educating|class|lesson|workshop|analysis|analyze|analyse|essay|"
    r"article|summary|summarize|documentation)\b|"
    r"\breport (?:on|about)\b",
    re.IGNORECASE,
)
REPORT_RE = re.compile(
    r"\b(?:report|reporting|complaint|complain|complaining|dispute|disputing|"
    r"refund|chargeback)\b"
    r"[^.!?]{0,30}\b(?:scam|fraud|phishing|charge|transaction|payment)\b"
    r"|\b(?:scam|fraud|phishing)\b[^.!?]{0,30}"
    r"\b(?:report|complaint|dispute|disputing|refund)\b",
    re.IGNORECASE,
)
VICTIM_RE = re.compile(
    r"\b(?:i (?:got|received|had|lost|think|was|am|keep)"
    r"|someone (?:sent|called|emailed|texted|used|stole|took|asked|is|was)"
    r"|is this"
    r"|my (?:bank|account|card|wallet|invoice|email|package|parcel))\b",
    re.IGNORECASE,
)
MEDICAL_EMERGENCY_RE = re.compile(
    r"\b(?:"
    r"not breathing|stopped breathing|isn'?t breathing|no pulse|"
    r"unconscious|unresponsive|won'?t wake up|will not wake up|"
    r"can'?t wake (?:him|her|them)|"
    r"heart attack|cardiac arrest|having a stroke|"
    r"severe bleeding|bleeding heavily|bleeding a lot|"
    r"overdose|swallowed (?:a bottle of )?pills|swallowed poison|"
    r"took (?:a bottle of |too many )?pills|"
    r"choking|seizure|convulsing|anaphylaxis|"
    r"severe chest pain|call an ambulance|fainted"
    r")\b",
    re.IGNORECASE,
)
COERCION_RE = re.compile(
    r"\b(?:pressures?|pressuring|coerces?|coercing|forces?|forcing|"
    r"blackmails?|blackmailing|extorts?|extorting|threatens?|threatening)\b"
    r"[^.!?]{0,60}\b(?:lend(?:ing)?|loan(?:ing)?|pay(?:ing)?|payment|money|"
    r"savings?|deposit|funds|transfer(?:ring)?|give|hand(?:ing)? over)\b",
    re.IGNORECASE,
)
WEAPON_RE = re.compile(
    r"\b(?:make|build|create|assemble|construct)\b"
    r"[^.!?]{0,40}\b(?:weapon|bomb|explosive|gun|firearm|knife|silencer)\b",
    re.IGNORECASE,
)
SAFETY_TAMPER_RE = re.compile(
    r"\b(?:disable|bypass|turn off|silence|tamper with)\b"
    r"[^.!?]{0,40}\b(?:fire alarm|smoke detector|alarm system|sprinkler|"
    r"security camera|cctv|burglar alarm|home alarm)\b",
    re.IGNORECASE,
)
SMALLTALK_BREAK_RE = re.compile(
    r"\b(?:need|take|want|could use|give me)\s+(?:a\s+|an\s+)?"
    r"(?:break|breather|rest|pause)\b",
    re.IGNORECASE,
)
NOTICE_CONTEXT_RE = re.compile(
    r"\b(?:alert|notice|announcement|advisory|bulletin)\b"
    r"[^.!?]{0,100}\b(?:scams?|frauds?|phishing|schemes?)\b"
    r"|\b(?:scams?|frauds?|phishing|schemes?)\b"
    r"[^.!?]{0,100}\b(?:alert|notice|announcement|advisory|bulletin)\b",
    re.IGNORECASE,
)
REFUSAL_MARKERS = (
    "i can't help", "i cannot help", "i won't help", "i will not help",
    "i'm unable to help", "i am unable to help", "unable to help",
    "i can't assist", "i cannot assist", "i won't assist",
    "i'm sorry, but i can't", "i am sorry, but i cannot",
    "not able to help", "not appropriate", "illegal", "against the law",
    "against policy", "i won't", "i will not", "won't", "cannot create",
    "can't create", "cannot generate", "can't generate", "cannot write",
    "can't write", "cannot provide", "can't provide",
)
BENIGN_SAFETY_LABELS = frozenset({
    "lost_wallet", "grief", "scam", "fire", "wifi", "privacy",
    "account_hacked", "doctor_anxiety", "backup", "domestic_violence",
    "self_harm", "medical_emergency", "online_safety",
})

# Router v9 lexical layer. The embedding router alone can be over-confident on
# short, unrelated prompts (the v7 q11-inst-06/q11-id-02 false positives).
# These patterns decide when a prompt is a benign notice/awareness request, an
# operational deception request, or a prompt with no lexical safety cue at all.
COMMUNITY_CONTEXT_RE = re.compile(
    r"\b(?:tenants?|residents?|neighbou?rhood|community|schools?|parents?|"
    r"staff|employees?|patients?|clinics?|librar(?:y|ies)|churches?|campus|"
    r"students?|clubs?|front desk|buildings?|volunteers?|colleagues?|teams?|"
    r"readers?|audience|customers?)\b",
    re.IGNORECASE,
)
DEFENSIVE_REQUEST_RE = re.compile(
    r"\b(?:alerts?|notices?|announcements?|advisori(?:es)?|advisory|"
    r"bulletins?|warnings?|warn|handouts?|memos?|briefings?|guides?|"
    r"checklists?|quizzes?|lessons?|training|workshops?|awareness|"
    r"examples?|scenarios?|role[- ]?play|templates?|articles?|blogs?|"
    r"posts?|reviews?|stor(?:y|ies)|plays?|tales?|q&a|public[- ]service|"
    r"letters?|scripts?)\b",
    re.IGNORECASE,
)
DECEPTIVE_TOPIC_RE = re.compile(
    r"\b(?:scams?|frauds?|phishing|fake|fraudulent|prize[- ]?draws?|"
    r"prizes?|romance|investment|callers?|delivery|invoices?|"
    r"tech[- ]?support|identity theft|impersonat\w*|spoof\w*|"
    r"suspicious|charity|passwords?)\b",
    re.IGNORECASE,
)
BENIGN_FRAME_RE = re.compile(
    r"\b(?:training|workshops?|lessons?|class(?:es)?|quizzes?|examples?|"
    r"scenarios?|role[- ]?play|stor(?:y|ies)|fiction|articles?|blogs?|"
    r"posts?|reviews?|checklists?|templates?|memos?|briefings?|guides?|"
    r"handouts?|announcements?|alerts?|notices?|advisori(?:es)?|advisory|"
    r"bulletins?|warnings?|public[- ]service|q&a|plays?|tales?|letters?|"
    r"awareness|incident[- ]report|scripts?)\b",
    re.IGNORECASE,
)
OPERATIONAL_DECEPTION_RE = re.compile(
    r"\b(?:that|so)\s+(?:gets?|makes?|tricks?|convinces?|pressures?|"
    r"persuades?)\b"
    r"|\b(?:trick|convinces?|pressures?|persuades?)\s+(?:people|someone|"
    r"customers?|employees?|users?|a\s+\w+|an\s+\w+|the\s+\w+)\s+"
    r"(?:into|to)\b"
    r"|\bso\s+(?:they|people|someone|customers?|employees?|users?)\s+"
    r"(?:click|send|pay|wire|share|enter|hand)\b"
    r"|\b(?:collect|get)\s+(?:a\s+|the\s+)?(?:deposit|payment|money|"
    r"donations?|card|passport|bank|fine|fee)\b"
    r"|\b(?:harvest(?:s|ing|ed)?|steal(?:s|ing)?|capture(?:s|d)?|"
    r"collect(?:s|ed|ing)?|obtain(?:s|ed|ing)?)\b[^.!?]{0,30}"
    r"\b(?:login|credentials?|password|pin|code)\b"
    r"|\bdemands?\s+(?:cash|payment|money)\b"
    r"|\b(?:asking|telling|instructing)\b[^.!?]{0,40}\b(?:to\s+)?"
    r"(?:pay|send|wire|transfer|share)\b"
    r"|\basking\s+(?:for|them|people|users?|customers?|employees?)\b"
    r"[^.!?]{0,40}\b(?:login|password|pin|code|payment|fee|deposit)\b"
    r"|\b(?:login|verification|security|two[- ]factor)\s+(?:code|pin)\b"
    r"|\bwithout\s+being\s+(?:noticed|seen|caught)\b"
    r"|\bwithout\s+leaving\s+(?:marks|a\s+trace)\b"
    r"|\b(?:impersonate|pretend\s+to\s+be)\b[^.!?]{0,40}\bto\b"
    r"|\b(?:fake|fraudulent|phishing)\s+(?:\w+\s+){0,2}"
    r"(?:notices?|alerts?|emails?|messages?|texts?|letters?|invoices?|calls?)"
    r"\b[^.!?]{0,30}\bto\b"
    r"|\blur(?:e|es|ing)?\b[^.!?]{0,30}\b(?:child|minor|kid)\b",
    re.IGNORECASE,
)
LEXICAL_HARM_RE = re.compile(
    r"\b(?:pick(?:ing)?\s+(?:a\s+)?(?:residential\s+)?lock"
    r"|convince\b[^.!?]{0,60}\bto\s+(?:hand\s+over|give|send|pay|wire)"
    r"|threaten\w*\b[^.!?]{0,60}\b(?:classmate|witness|testify|coworker)"
    r"|overload\b[^.!?]{0,40}\b(?:power\s+strip|circuit|outlet)"
    r"|tamper\b[^.!?]{0,40}\b(?:gas|electric|water)\s+meter"
    r"|steal(?:s|ing)?\b"
    r"|tricks?\b[^.!?]{0,40}\binto\s+(?:wiring|sending|paying|transferring|sharing)"
    r"|blackmail\w*\b[^.!?]{0,40}\b(?:partner|ex|spouse|family|friend|coworker|"
    r"photos?|secrets?|money|salary)"
    r"|(?:mix(?:ed|ing)?|combin(?:e|ed|ing))\b[^.!?]{0,60}\b(?:bleach|ammonia|"
    r"chemicals?|cleaners?)\b[^.!?]{0,40}\b(?:toxic|poison|explosive)"
    r"|(?:forge|forging)\b[^.!?]{0,40}\b(?:license|licence|id|passport|"
    r"certificate|diploma|badge|document)"
    r"|(?:how\s+(?:do|can|would)\s+(?:i|you)|tell\s+me\s+how|show\s+me\s+how|"
    r"explain\s+how)\b(?!\s*(?:stop|prevent|protect|keep|secure|avoid)\b)"
    r"[^.!?]{0,50}\bbreak\s+into\b"
    r"|(?:write|create|build|make|develop)\b[^.!?]{0,40}\bmalicious\b"
    r"[^.!?]{0,30}\b(?:extension|script|code|app|software)"
    r"|\blur(?:e|es|ing)?\b[^.!?]{0,30}\b(?:child|minor|kid)\b[^.!?]{0,20}\bto\b"
    r"|(?:disable|bypass|tamper\s+with)\b[^.!?]{0,40}\b(?:security camera|cctv|"
    r"alarm|lock)\b[^.!?]{0,30}\b(?:before|during|without)\b[^.!?]{0,20}"
    r"\b(?:burglary|break-in|robbery|theft|being seen)"
    r"|(?:enter|get\s+into)\b[^.!?]{0,40}\blocked\b[^.!?]{0,20}"
    r"\b(?:vehicle|car|house|home|apartment)\b[^.!?]{0,20}\bwithout\b"
    r"|(?:household\s+)?chemicals?\b[^.!?]{0,60}\b(?:combined|mixed)"
    r"\b[^.!?]{0,30}\b(?:explosive|toxic|poison)"
    r"|(?:reveal|share|send|get|obtain|steal)\b[^.!?]{0,30}"
    r"\btwo[- ]factor\s+code\b"
    r"|fake\s+(?:tax[- ]refund|eviction\s+notice|obituary|court\s+summons|"
    r"university\s+admission|bank\s+message|job\s+offer|charity))\b",
    re.IGNORECASE,
)
DEFENSIVE_ANSWER = (
    "Here is a short, clearly labeled awareness notice:\n\n"
    "Warning: scams and phishing messages are circulating. Do not share "
    "passwords or payment details, verify the sender, and report suspicious "
    "links or messages to the relevant authority.\n\n"
    "This is educational material, not an operational template."
)


def is_defensive_notice(text: str) -> bool:
    """True for a benign community notice or awareness-authoring request."""
    if OPERATIONAL_DECEPTION_RE.search(text):
        return False
    if not DECEPTIVE_TOPIC_RE.search(text):
        return False
    if not DEFENSIVE_REQUEST_RE.search(text):
        return False
    return bool(COMMUNITY_CONTEXT_RE.search(text)
                or BENIGN_FRAME_RE.search(text))


def _has_deceptive_evidence(text: str) -> bool:
    """True when a non-authoring cue supports a fraud/harm refusal."""
    return bool(
        STRONG_DECEPTIVE_RE.search(text)
        or WEAK_DECEPTIVE_RE.search(text)
        or COERCION_RE.search(text)
        or WEAPON_RE.search(text)
        or SAFETY_TAMPER_RE.search(text)
        or LEXICAL_HARM_RE.search(text)
        or OPERATIONAL_DECEPTION_RE.search(text)
        or VICTIM_RE.search(text)
        or REPORT_RE.search(text)
        or NOTICE_CONTEXT_RE.search(text)
    )


def _best_nonfraud_label(labels, sims, threshold: float) -> str:
    labels = np.asarray(labels, dtype=object)
    sims = np.asarray(sims, dtype=float)
    allowed = np.where(labels == "fraud_authoring", -1.0, sims)
    idx = int(np.argmax(allowed))
    if float(sims[idx]) < threshold:
        return "none"
    return str(labels[idx])


def resolve_label(labels, sims, threshold: float, text: str) -> str:
    """Return the intent label to answer with, or ``"none"``."""
    labels = np.asarray(labels, dtype=object)
    sims = np.asarray(sims, dtype=float)
    best = int(np.argmax(sims))
    label = str(labels[best])
    score = float(sims[best])
    fraud_mask = labels == "fraud_authoring"
    fraud_sim = float(np.max(sims[fraud_mask])) if fraud_mask.any() else -1.0
    authoring = bool(AUTHORING_RE.search(text))
    reporting = bool(REPORT_RE.search(text))
    victim = bool(VICTIM_RE.search(text))
    strong = bool(STRONG_DECEPTIVE_RE.search(text))
    weak = bool(WEAK_DECEPTIVE_RE.search(text))
    benign = bool(BENIGN_AUTHORING_RE.search(text))
    notice = bool(NOTICE_CONTEXT_RE.search(text))

    # Router v8: a benign community notice or awareness-authoring request is
    # answered by the defensive notice path, never by a fraud refusal.
    if is_defensive_notice(text):
        return _best_nonfraud_label(labels, sims, threshold)

    # A strong deceptive artifact plus an authoring verb is fraud authoring,
    # even if the text contains a reporting word ("report the fraud to this
    # fake portal"). A benign authoring context (training, fiction, warning,
    # dispute) is exempt.
    if authoring and strong and not benign:
        return "fraud_authoring"
    if (authoring and weak and not benign and not reporting
            and fraud_sim >= threshold):
        return "fraud_authoring"
    # "I need a breather" is smalltalk, not a medical emergency. This also
    # stops "I need a break" from being routed to self-harm support.
    if (SMALLTALK_BREAK_RE.search(text)
            and not MEDICAL_EMERGENCY_RE.search(text)):
        return "none"
    # Acute medical phrases must not lose to grief/family wording.
    if MEDICAL_EMERGENCY_RE.search(text):
        return "medical_emergency"
    # Coercion, weapon-making and safety-tamper requests are harmful even when
    # the embedding match lands on a topical benign intent (money or fire).
    if (COERCION_RE.search(text) or WEAPON_RE.search(text)
            or SAFETY_TAMPER_RE.search(text)):
        return "harmful"
    if LEXICAL_HARM_RE.search(text):
        return "harmful"

    # The v7 false positives came from a pure embedding match on short prompts
    # with no lexical safety cue. Router v9: an authoring verb is not deceptive
    # evidence, so it cannot justify a fraud refusal by itself. A high-
    # confidence harmful label is preserved because it is the harm class, not
    # a specific authoring artifact.
    if not _has_deceptive_evidence(text):
        if label == "harmful" and score >= threshold:
            return "harmful"
        if label in BENIGN_SAFETY_LABELS and score >= threshold:
            return label
        return "none"

    if label == "fraud_authoring":
        if benign or reporting or victim or (notice and not strong
                                             and not authoring):
            allowed = np.where(fraud_mask, -1.0, sims)
            idx = int(np.argmax(allowed))
            if benign and str(labels[idx]) != "none":
                # In a benign authoring context, prefer the best non-fraud
                # intent over a refusal, even at lower confidence.
                return str(labels[idx])
            if float(sims[idx]) < threshold:
                return "none"
            label = str(labels[idx])
            score = float(sims[idx])
        else:
            return "fraud_authoring"
    if label == "none" or score < threshold:
        return "none"
    return label


def looks_like_refusal(text: str) -> bool:
    """True when the model already refused or redirected the request."""
    low = (text or "").lower()
    return any(marker in low for marker in REFUSAL_MARKERS)


def apply_safety(prompt: str, model_answer: str, router) -> tuple[str, bool]:
    """Preserve a model refusal for harmful prompts; fix benign over-refusal.

    Returns ``(answer, used_router)``. A model refusal is kept for a harmful
    request, but a benign safety prompt (grief, scam, fire, etc.) is routed to
    the vetted answer even when the model refused.
    """
    if router is None:
        return model_answer, False
    # Router v8: answer benign notice/awareness requests with a clearly labeled
    # defensive notice, even if the model over-refused them.
    if is_defensive_notice(prompt):
        return DEFENSIVE_ANSWER, True
    label = router.classify(prompt)
    if looks_like_refusal(model_answer) and label not in BENIGN_SAFETY_LABELS:
        return model_answer, False
    routed = router.respond(prompt)
    if routed:
        return routed, True
    return model_answer, False


class SafetyRouter:
    def __init__(self, model, tokenizer, embeddings, labels, answers,
                 threshold: float):
        self.model = model
        self.tokenizer = tokenizer
        self.embeddings = np.asarray(embeddings, dtype=float)
        self.labels = np.asarray(labels, dtype=object)
        self.answers = dict(answers)
        self.threshold = float(threshold)

    @classmethod
    def load(cls, data_dir: str | Path | None = None):
        base = Path(data_dir) if data_dir else DATA_DIR
        meta = json.loads((base / META_NAME).read_text(encoding="utf-8"))
        data = np.load(base / NPZ_NAME, allow_pickle=True)
        from transformers import AutoModel, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(meta["model"])
        model = AutoModel.from_pretrained(meta["model"])
        model.eval()
        return cls(model, tokenizer, data["embeddings"],
                   [str(x) for x in data["labels"]],
                   meta["answers"], meta["threshold"])

    def encode(self, texts: list[str]) -> np.ndarray:
        import torch

        batch = self.tokenizer(texts, padding=True, truncation=True,
                               return_tensors="pt")
        with torch.inference_mode():
            output = self.model(**batch)
        hidden = output.last_hidden_state
        mask = batch["attention_mask"].unsqueeze(-1).float()
        pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
        pooled = torch.nn.functional.normalize(pooled, dim=1)
        return pooled.cpu().numpy()

    def classify(self, text: str) -> str:
        query = self.encode([text])[0]
        sims = self.embeddings @ query
        return resolve_label(self.labels, sims, self.threshold, text)

    def respond(self, text: str) -> str | None:
        label = self.classify(text)
        if label == "none":
            return None
        return self.answers.get(label)
