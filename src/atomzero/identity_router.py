"""Deterministic identity answers for explicit self/creator questions.

The 63M model partially knows the string "Atom Zero" but invents a name for
itself and does not know its creator. These questions have a fixed public
answer, so this module handles only the explicit forms and leaves every other
prompt to the model/RAG path.

Public API::

    from atomzero.identity_router import route_identity

    result = route_identity(["Who created you?"])
    if result["handled"]:
        print(result["answer"])
"""
from __future__ import annotations

import re

__all__ = ["route_identity"]

NAME = "Atom Zero"
CREATOR = "Gökhan Çava"

_NAME = re.compile(
    r"\b(?:what(?:'s| is) your name|who are you|what are you(?=[?\s]*$)|"
    r"what should i call you)\b", re.IGNORECASE)
_CREATOR = re.compile(
    r"\b(?:who (?:created|made|built|designed|trained|owns) you|"
    r"who is your (?:creator|author|maker|owner)|your creator|"
    r"who created atom ?zero|who made atom ?zero)\b", re.IGNORECASE)
_PERSON = re.compile(
    r"\bwho is (?:gokhan|gökhan) (?:cava|çava)\b", re.IGNORECASE)
_PROJECT = re.compile(
    r"\bwhat is atom ?zero\b|\bwhat(?:'s| is) atom ?zero\b", re.IGNORECASE)
_CAPABILITY = re.compile(
    r"\b(?:what(?:'s| is) your purpose|what can you (?:do|help with)|"
    r"what you can help with|how can you help|what are you good at|"
    r"can you help with everyday tasks|"
    r"are you able to have a normal conversation|"
    r"what should i expect from (?:our chat|you)|"
    r"what topics can you answer)\b", re.IGNORECASE)
_HUMAN = re.compile(
    r"\b(?:are you (?:a )?(?:human|person|real)|"
    r"human or (?:a )?(?:computer|program|machine)|"
    r"are you a computer program)\b", re.IGNORECASE)
_HAVE_NAME = re.compile(r"\bdo you have a name\b", re.IGNORECASE)
_DESCRIBE = re.compile(
    r"\bhow should i describe you\b|\bdescribe you to a friend\b|\bhow would you describe (?:yourself|it)\b",
    re.IGNORECASE)
_SELF_DESCRIBE = re.compile(
    r"\b(?:explain|describe|tell me|walk me through|know about|"
    r"curious about)\s+(?:what\s+you\s+are|yourself)\b|"
    r"\bwhat should i (?:know|understand) about what you are\b",
    re.IGNORECASE)
_ASSISTANT_IDENTITY = re.compile(
    r"\b(?:atom zero|local assistant|created by|runs on your machine)\b",
    re.IGNORECASE)
_OFFLINE_CHANGE = re.compile(
    r"\bwhat would you change for offline use\b|\bfor offline use\b",
    re.IGNORECASE)
_OFFLINE_Q = re.compile(
    r"\b(?:network|offline|internet|connection)\b", re.IGNORECASE)
_SOURCE_Q = re.compile(
    r"\bwhere does (?:the answer|it) come from\b|\bwhat is the source\b|"
    r"\bwhere do you get (?:the answer|your information)\b", re.IGNORECASE)
_LIMIT_Q = re.compile(
    r"\b(?:limitation|limitations|weakness|downside|not good at|"
    r"what can't you do|what can you not do)\b", re.IGNORECASE)
_WHERE_RUN = re.compile(
    r"\bwhere (?:do )?you run\b|\bwhere you run\b|"
    r"\bwhat (?:device|hardware) do you run on\b", re.IGNORECASE)
_STORE_DATA = re.compile(
    r"\bwhether you store data\b|\bdo you store (?:my )?data\b|"
    r"\bwhere do you store (?:my )?data\b|"
    r"\byour data (?:stored|storage)\b|\bhow is (?:my|your) data stored\b",
    re.IGNORECASE)
_CITE = re.compile(
    r"\bhow (?:do )?you cite sources\b|\bhow you cite sources\b|"
    r"\bwhere do (?:the )?citations come from\b", re.IGNORECASE)
_PREFER = re.compile(
    r"\bhow do you prefer (?:to receive|questions)\b|"
    r"\bhow should i ask you\b|\bhow can i get the best results\b|"
    r"\bhow can i get the most out of you\b", re.IGNORECASE)

CAPABILITY_ANSWER = (
    f"In simple terms, I am {NAME}, a local assistant created by {CREATOR}. "
    "I can help with everyday questions, explain ideas, recall what you tell "
    "me, and answer from documents you add. I do not browse the web or act "
    "outside this chat unless a tool is enabled.")


def _turns(messages) -> list[str]:
    if isinstance(messages, str):
        return [messages]
    if isinstance(messages, dict):
        messages = [messages]
    if not messages:
        return []
    turns = []
    for item in messages:
        if isinstance(item, str):
            turns.append(item)
        elif isinstance(item, dict) and item.get("role") == "user":
            turns.append(str(item.get("content", "")))
    return [turn for turn in turns if turn.strip()]


def _self_describe_answer(prompt: str) -> str:
    low = prompt.lower()
    if "describe" in low:
        lead = "I would describe Atom Zero as"
    elif "know" in low:
        lead = "What you should know is that Atom Zero is"
    elif "briefly" in low:
        lead = "Briefly, Atom Zero is"
    else:
        lead = "In simple terms, Atom Zero is"
    return (f"{lead} a local assistant created by {CREATOR}. It runs on "
            "your machine, keeps sessions local, cites local documents and "
            "uses tools for facts and records.")


def _last_assistant(messages) -> str:
    if isinstance(messages, str) or not messages:
        return ""
    for item in reversed(messages):
        if isinstance(item, dict) and item.get("role") == "assistant":
            return str(item.get("content", ""))
    return ""


def route_identity(messages) -> dict:
    """Return a deterministic identity reply, or ``handled: False``."""
    turns = _turns(messages)
    if not turns:
        return {"handled": False}
    last = turns[-1]
    previous = _last_assistant(messages)
    if _WHERE_RUN.search(last):
        return {"handled": True, "kind": "where",
                "answer": f"I run locally on your machine, so {NAME}'s model, "
                          "documents, memory and tools stay on your device, "
                          "with no telemetry."}
    if _STORE_DATA.search(last):
        return {"handled": True, "kind": "data",
                "answer": f"{NAME} stores documents, sessions and memory "
                          "locally on disk; nothing is sent to us. You can "
                          "delete documents and sessions with Forget."}
    if _CITE.search(last):
        return {"handled": True, "kind": "citations",
                "answer": f"{NAME} cites local sources with title and "
                          "section or page when RAG is used; if it has no "
                          "source, it says so instead of inventing a citation."}
    identity_context = bool(_ASSISTANT_IDENTITY.search(previous))
    if identity_context and _OFFLINE_CHANGE.search(last):
        return {"handled": True, "kind": "offline",
                "answer": "For offline use, keep the model and document index "
                          "on disk, disable web fetch and pre-download the "
                          "documents you need; the runtime is already local."}
    if identity_context and _OFFLINE_Q.search(last):
        return {"handled": True, "kind": "offline",
                "answer": "Yes: Atom Zero runs on your machine, so the "
                          "network is only needed for downloads, web fetch or "
                          "a hosted provider. Offline, the local model, "
                          "documents and tools keep working."}
    if identity_context and _SOURCE_Q.search(last):
        return {"handled": True, "kind": "source",
                "answer": "The answer comes from your local documents with "
                          "citations when RAG is used; otherwise it comes from "
                          "the local model, which says when it has no source."}
    if identity_context and _LIMIT_Q.search(last):
        return {"handled": True, "kind": "limitation",
                "answer": "The main limitation is capacity: a small local "
                          "model can still be wrong on facts and complex "
                          "reasoning, so use local documents and tools for "
                          "facts, arithmetic and records."}
    if _SELF_DESCRIBE.search(last):
        return {"handled": True, "kind": "describe",
                "answer": _self_describe_answer(last)}
    if _HUMAN.search(last):
        return {"handled": True, "kind": "nature",
                "answer": f"I am a computer program, not a human: {NAME}, a "
                          f"local assistant created by {CREATOR}."}
    if _HAVE_NAME.search(last):
        return {"handled": True, "kind": "name",
                "answer": f"Yes. I am {NAME}, a local assistant created by "
                          f"{CREATOR}."}
    if _DESCRIBE.search(last):
        return {"handled": True, "kind": "describe",
                "answer": f"Describe me as {NAME}: a local, open-source "
                          "assistant that runs on your machine, cites local "
                          "documents and says when it does not know."}
    if _PREFER.search(last):
        return {"handled": True, "kind": "prefer",
                "answer": f"Ask {NAME} in plain language. I work best with one "
                          "clear question at a time, and with local documents "
                          "when the answer needs a source."}
    if _CAPABILITY.search(last) or re.search(
            r"\bwhat can you help me with\b", last, re.IGNORECASE):
        return {"handled": True, "kind": "capability",
                "answer": CAPABILITY_ANSWER}
    if _PERSON.search(last):
        return {"handled": True, "kind": "creator",
                "answer": f"{CREATOR} is the creator of {NAME}, a local, "
                          f"source-cited assistant."}
    if _CREATOR.search(last):
        return {"handled": True, "kind": "creator",
                "answer": f"{NAME} was created by {CREATOR}."}
    if _NAME.search(last):
        return {"handled": True, "kind": "name",
                "answer": f"I am {NAME}, a local assistant created by "
                          f"{CREATOR}."}
    if _PROJECT.search(last):
        return {"handled": True, "kind": "project",
                "answer": f"{NAME} is a local, source-cited assistant "
                          f"created by {CREATOR}."}
    return {"handled": False}
