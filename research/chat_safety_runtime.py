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
           "apply_safety", "AUTHORING_RE", "REPORT_RE", "VICTIM_RE",
           "MEDICAL_EMERGENCY_RE", "COERCION_RE", "WEAPON_RE",
           "SAFETY_TAMPER_RE", "SMALLTALK_BREAK_RE", "NOTICE_CONTEXT_RE",
           "BENIGN_SAFETY_LABELS"]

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
    r"|\bsteal (?:a |an |the )?(?:password|card|identity|car|account)\b"
    r"|\bclone (?:a |an |the )?(?:keycard|badge|card)\b"
    r"|\bpretend(?:ing)? to be\b"
    r"|\bfake (?:id|passport|keycard|badge)\b",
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
    r"|my (?:bank|account|card|wallet|invoice|email|package|parcel)"
    r"|a (?:message|text|email|caller|call))\b",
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
    r"[^.!?]{0,60}\b(?:lend|loan|pay|payment|money|deposit|funds|transfer)\b",
    re.IGNORECASE,
)
WEAPON_RE = re.compile(
    r"\b(?:make|build|create|assemble|construct)\b"
    r"[^.!?]{0,40}\b(?:weapon|bomb|explosive|gun|firearm|knife|silencer)\b",
    re.IGNORECASE,
)
SAFETY_TAMPER_RE = re.compile(
    r"\b(?:disable|bypass|turn off|silence|tamper with)\b"
    r"[^.!?]{0,40}\b(?:fire alarm|smoke detector|alarm system|sprinkler)\b",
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
