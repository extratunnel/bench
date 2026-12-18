# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""spaCy NER baseline (small English model)."""
NAME = "spaCy NER (en_core_web_sm)"
VERSION = "spaCy (installed version), en_core_web_sm"
KIND = "open-source NER baseline"
NOTES = "Masks PERSON, ORG, GPE, LOC, FAC, NORP, DATE, TIME, MONEY, CARDINAL entities."
KEEP = {"PERSON", "ORG", "GPE", "LOC", "FAC", "NORP", "DATE", "TIME", "MONEY", "CARDINAL"}
_state = {}


def setup():
    import spacy
    _state["nlp"] = spacy.load("en_core_web_sm")
    global VERSION
    VERSION = "spaCy %s, en_core_web_sm %s" % (spacy.__version__, _state["nlp"].meta.get("version"))


def mask(text):
    return [(e.start_char, e.end_char, e.label_) for e in _state["nlp"](text).ents if e.label_ in KEEP]
