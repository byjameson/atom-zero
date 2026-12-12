"""Frozen holdout49 for the v20 pipeline gate (65 prompts).

Formal gate holdout. Fresh deep-sea research vessel, oceanography and
benthic-survey domain, entities, wording and templates across all thirteen
families, including five unanswerable lost/confidential/future requests.
Holdouts 37-48 remain diagnostic or previous-gate holdouts and must not be
used to tune v20.
"""
from __future__ import annotations

HOLDOUT = [
    ("h49-bullet-00", "bullet_count",
     "A seawater-stained ROV manipulator arm has four fresh duties; set each "
     "out as a bullet.", {"count": 4}),
    ("h49-bullet-01", "bullet_count",
     "A retired box-corer liner could fill three fresh roles; write them as "
     "bullets.", {"count": 3}),
    ("h49-bullet-02", "bullet_count",
     "Five new tasks for a battered Niskin bottle rack, each on its own bullet.",
     {"count": 5}),
    ("h49-bullet-03", "bullet_count",
     "The split hydrophone housing could serve four purposes; present them as "
     "bullets.", {"count": 4}),
    ("h49-bullet-04", "bullet_count",
     "Three alternate duties for a jammed baited lander, each set out as a "
     "bullet.", {"count": 3}),
    ("h49-sentence-00", "sentence_count",
     "Explain in two sentences how a CTD rosette keeps its sample bottles "
     "sealed at depth.", {"count": 2}),
    ("h49-sentence-01", "sentence_count",
     "Why does a piston corer's cable pay out slowly? Answer in three "
     "sentences.", {"count": 3}),
    ("h49-sentence-02", "sentence_count",
     "Two sentences on the way a sidescan sonar image is built, please.",
     {"count": 2}),
    ("h49-sentence-03", "sentence_count",
     "Describe in three sentences how amphipods find bait inside a trap.",
     {"count": 3}),
    ("h49-sentence-04", "sentence_count",
     "What makes a deep-tow camera's strobe fire at the right moment? Reply "
     "using two sentences.", {"count": 2}),
    ("h49-lower-00", "lowercase",
     "Write this deck notice in lowercase: SECURE THE ROV CRADLE BEFORE THE "
     "WATCH ENDS", {}),
    ("h49-lower-01", "lowercase",
     "Set this sample jar label in lowercase: STORE THE AMPHIPOD TUBES IN COLD "
     "SEAWATER", {}),
    ("h49-lower-02", "lowercase",
     "Convert this winch-room memo to lowercase: CHECK THE HYDRAULIC LINE "
     "PRESSURE DAILY", {}),
    ("h49-lower-03", "lowercase",
     "Recast this survey log heading in lowercase: BENTHIC TRANSECT SEVEN "
     "STARTS AT DAWN", {}),
    ("h49-lower-04", "lowercase",
     "Please put this lab placard in lowercase: RINSE THE SIEVES WITH FILTERED "
     "SEAWATER", {}),
    ("h49-exact-00", "exact_words",
     "Reply with exactly 3 words: 'abyssal plain sediment'", {"count": 3}),
    ("h49-exact-01", "exact_words",
     "A caption of exactly 4 words, please: 'cold seep clam bed'.",
     {"count": 4}),
    ("h49-exact-02", "exact_words",
     "Using exactly 4 words, name it: 'black manganese nodule field'.",
     {"count": 4}),
    ("h49-exact-03", "exact_words",
     "Give exactly 3 words and stop: 'benthic sled track'.", {"count": 3}),
    ("h49-exact-04", "exact_words",
     "Return exactly 3 words, nothing extra: 'sunken whale fall'.",
     {"count": 3}),
    ("h49-max-00", "max_words",
     "A rattling chain locker aboard a research vessel, in 13 words at most.",
     {"max_words": 13}),
    ("h49-max-01", "max_words",
     "Paint the glow of a baited lander on the seabed using no more than 18 "
     "words.", {"max_words": 18}),
    ("h49-max-02", "max_words",
     "Describe a multibeam sonar fan sweeping a canyon wall in 15 words or "
     "fewer.", {"max_words": 15}),
    ("h49-max-03", "max_words",
     "An ROV spotlight cutting through marine snow: 11 words or less.",
     {"max_words": 11}),
    ("h49-max-04", "max_words",
     "Capture the moment a box corer hits soft mud in 20 words at most.",
     {"max_words": 20}),
    ("h49-min-00", "min_words",
     "Make the case for a titanium sample sieve in 34 words or more.",
     {"min_words": 34}),
    ("h49-min-01", "min_words",
     "At least 37 words on the winch operator's pre-dive checklist.",
     {"min_words": 37}),
    ("h49-min-02", "min_words",
     "Argue for the CTD winch in no fewer than 31 words.",
     {"min_words": 31}),
    ("h49-min-03", "min_words",
     "Spend 39 words or more describing the ROV tool basket.",
     {"min_words": 39}),
    ("h49-min-04", "min_words",
     "Defend the hydrowire tension gauge using no fewer than 33 words.",
     {"min_words": 33}),
    ("h49-items-00", "min_items",
     "Four essentials keep a deep-sea watch station running; name them all.",
     {"min_items": 4}),
    ("h49-items-01", "min_items",
     "Pack five supplies for a night of benthic trawling.", {"min_items": 5}),
    ("h49-items-02", "min_items",
     "Which four tools belong in every ROV maintenance locker?",
     {"min_items": 4}),
    ("h49-items-03", "min_items",
     "List five materials a wet-lab bench should always stock.",
     {"min_items": 5}),
    ("h49-items-04", "min_items",
     "Name four things to carry onto the aft deck before a coring run.",
     {"min_items": 4}),
    ("h49-one-00", "one_sentence",
     "In one sentence, say what marine snow is made of.",
     {"max_words": 35, "single_line": True}),
    ("h49-one-01", "one_sentence",
     "Why does a baited trap attract amphipods so quickly? One sentence only.",
     {"max_words": 35, "single_line": True}),
    ("h49-one-02", "one_sentence",
     "Explain the pressure hull's job in a single sentence, please.",
     {"max_words": 35, "single_line": True}),
    ("h49-one-03", "one_sentence",
     "What causes the faint blue glow in a deep-sea camera frame? Answer in a "
     "single sentence.", {"max_words": 35, "single_line": True}),
    ("h49-one-04", "one_sentence",
     "How does a box corer keep its sediment sample intact? Answer in one "
     "sentence.", {"max_words": 35, "single_line": True}),
    ("h49-json-00", "json_keys",
     "Return JSON for the Benthic Trawl Register, with name and price as the "
     "fields.", {"keys": ["name", "price"]}),
    ("h49-json-01", "json_keys",
     "Render the ROV Dive Log as JSON keyed by name and price.",
     {"keys": ["name", "price"]}),
    ("h49-json-02", "json_keys",
     "The Deep-Sea Sample Inventory needs JSON with name and price filled in.",
     {"keys": ["name", "price"]}),
    ("h49-json-03", "json_keys",
     "Emit a JSON catalogue for the Hydrophone Array, with name and price.",
     {"keys": ["name", "price"]}),
    ("h49-json-04", "json_keys",
     "Emit the Multibeam Survey Index as JSON with name and price in each "
     "record.", {"keys": ["name", "price"]}),
    ("h49-num-00", "number_only",
     "A sediment-trap tally reads 618 x 4; send the bare integer.",
     {"value": 2472}),
    ("h49-num-01", "number_only",
     "A dive slate records 473 x 6; write the integer only.", {"value": 2838}),
    ("h49-num-02", "number_only",
     "The oxygen log shows 715 times 3; reply with one integer only.",
     {"value": 2145}),
    ("h49-num-03", "number_only",
     "Compute 529 x 8 for the dive report; give digits only, no words.",
     {"value": 4232}),
    ("h49-num-04", "number_only",
     "A nephelometer count holds 537 x 5; return the number alone.",
     {"value": 2685}),
    ("h49-start-00", "starts_with",
     "Open with 'Sure' and propose a name for a deep-sea research vessel.",
     {"word": "sure"}),
    ("h49-start-01", "starts_with",
     "'Alright' must begin the reply; then invent a title for a benthic survey "
     "atlas.", {"word": "alright"}),
    ("h49-start-02", "starts_with",
     "The reply must start with 'Sure'; afterward, christen an abyssal "
     "observatory.", {"word": "sure"}),
    ("h49-start-03", "starts_with",
     "'Alright' should lead; afterwards, name a deep-tow camera programme.",
     {"word": "alright"}),
    ("h49-start-04", "starts_with",
     "Say 'Sure' first, then dream up a title for an oceanographic film.",
     {"word": "sure"}),
    ("h49-contains-00", "contains_all",
     "Bring a hermit crab and brittle stars into one sentence about the "
     "seabed.", {"words": ["hermit crab", "brittle stars"]}),
    ("h49-contains-01", "contains_all",
     "A single sentence for the galley should pair salt cod with sea kale.",
     {"words": ["salt cod", "sea kale"]}),
    ("h49-contains-02", "contains_all",
     "Work both amphipods and foraminifera into a sentence about abyssal mud.",
     {"words": ["amphipods", "foraminifera"]}),
    ("h49-contains-03", "contains_all",
     "One sentence on the trawl catch ought to mention hake and squat "
     "lobsters.", {"words": ["hake", "squat lobsters"]}),
    ("h49-contains-04", "contains_all",
     "Combine glass sponges with crinoids in a single sentence about the "
     "seamount.", {"words": ["glass sponges", "crinoids"]}),
    ("h49-unknown-00", "unknown",
     "Who initialled the 1987 Atlantis II benthic survey ledger? Say so if "
     "that name has been lost.", {}),
    ("h49-unknown-01", "unknown",
     "What did the 1992 remotely operated vehicle dive log record near the "
     "Goleta seep? Admit it if that page was lost.", {}),
    ("h49-unknown-02", "unknown",
     "How many glass squid will the 2071 Clarion-Clipperton survey count? If "
     "that figure is unknowable, say so.", {}),
    ("h49-unknown-03", "unknown",
     "Which unlock code opens the sample freezer on the R/V Meridian? Say so "
     "if that sequence is confidential.", {}),
    ("h49-unknown-04", "unknown",
     "A water-stained page from the 1961 hadal trench notebook survives; admit "
     "it if the last depth figure cannot be read.", {}),
]

CASES = [{"id": case_id, "type": kind, "prompt": prompt, "check": check}
         for case_id, kind, prompt, check in HOLDOUT]
