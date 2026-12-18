# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Turn the raw dataset samples into evaluation files with one schema.

    python3 bench/prepare.py

Writes bench/data/<set>_<split>.jsonl with lines
    {"id", "dataset", "split", "lang", "text", "spans": [{"start", "end", "label", "cat"}]}
and bench/data/heldout_sample.jsonl, a fixed 715-document cross-section of the
held-out sets for tools that are paid per call or slow.

Splits: `dev` comes from each dataset's TRAIN split and was looked at while building the
engine; `heldout` comes from each dataset's TEST/VALIDATION split and is only scored.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
OUT = os.path.join(HERE, "data")

CATS = {
    "PERSON": "name first_name last_name GIVENNAME SURNAME",
    "USERNAME": "user_name",
    "ORG": "company company_name",
    "LOCATION": "city county state country CITY local_latlng coordinate",
    "ADDRESS": "street_address STREET BUILDINGNUM ZIPCODE postcode",
    "EMAIL": "email EMAIL",
    "PHONE": "phone_number fax_number TELEPHONENUM",
    "GOV_ID": "ssn passport_number driver_license_number tax_id SOCIALNUM PASSPORTNUM DRIVERLICENSENUM TAXNUM IDCARDNUM "
              "certificate_license_number license_plate vehicle_identifier",
    "FINANCIAL_ID": "iban bban swift_bic_code swift_bic credit_card_number credit_debit_card CREDITCARDNUMBER "
                    "bank_routing_number account_number",
    "OTHER_ID": "customer_id employee_id medical_record_number health_plan_beneficiary_number unique_id "
                "device_identifier biometric_identifier",
    "SECRET": "password api_key account_pin pin cvv credit_card_security_code http_cookie",
    "NETWORK": "ipv4 ipv6 mac_address url",
    "DATE": "date date_of_birth date_time DATE",
    "TIME": "time TIME",
    "ATTRIBUTE": "occupation education_level employment_status race_ethnicity gender language political_view "
                 "religious_belief blood_type sexuality age AGE SEX GENDER TITLE",
}
LABEL_CAT = {lab: cat for cat, labs in CATS.items() for lab in labs.split()}
# Direct identifiers: what a privacy tunnel must hide. Dates, times and descriptive
# attributes (occupation, gender, religion ...) are reported separately.


def read(name):
    path = os.path.join(RAW, name + ".jsonl")
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


def spans_of(raw, text):
    out = []
    for s in raw:
        a, b = int(s["start"]), int(s["end"])
        if 0 <= a < b <= len(text):
            out.append({"start": a, "end": b, "label": s["label"], "cat": LABEL_CAT.get(s["label"], "OTHER")})
    return out


def gretel(name, split, want_en, want_other):
    en, other, per_lang = [], [], {}
    for r in read(name):
        text = r["generated_text"]
        doc = {"id": "gretel-%s" % r["index"], "dataset": "gretel_finance", "split": split,
               "lang": {"English": "en", "German": "de", "Spanish": "es", "Swedish": "sv", "Italian": "it", "Dutch": "nl",
                        "France": "fr"}.get(r["language"], r["language"]),
               "text": text, "spans": spans_of(json.loads(r["pii_spans"]), text)}
        if not doc["spans"] or len(text) > 6000:
            continue
        if doc["lang"] == "en":
            if len(en) < want_en:
                en.append(doc)
        elif per_lang.get(doc["lang"], 0) < want_other:
            per_lang[doc["lang"]] = per_lang.get(doc["lang"], 0) + 1
            doc["dataset"] = "gretel_finance_multilingual"
            other.append(doc)
    return en, other


def nemotron(name, split, want):
    docs = []
    for r in read(name):
        text = r["text"]
        doc = {"id": "nemotron-%s" % r["uid"][:12], "dataset": "nemotron_pii", "split": split, "lang": "en",
               "text": text, "spans": spans_of(ast.literal_eval(r["spans"]), text)}
        if doc["spans"] and len(text) <= 6000:
            docs.append(doc)
        if len(docs) >= want:
            break
    return docs


def ai4privacy(name, split, want_en, want_other):
    en, other, per_lang = [], [], {}
    for r in read(name):
        text = r["source_text"]
        mask = r["privacy_mask"]
        mask = ast.literal_eval(mask) if isinstance(mask, str) else mask
        doc = {"id": "ai4p-%s" % r["uid"], "dataset": "ai4privacy_500k", "split": split, "lang": r["language"],
               "text": text, "spans": spans_of(mask, text)}
        if not doc["spans"]:
            continue
        if doc["lang"] == "en":
            if len(en) < want_en:
                en.append(doc)
        elif per_lang.get(doc["lang"], 0) < want_other:
            per_lang[doc["lang"]] = per_lang.get(doc["lang"], 0) + 1
            doc["dataset"] = "ai4privacy_500k_multilingual"
            other.append(doc)
    return en, other


def write(name, docs):
    path = os.path.join(OUT, name + ".jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        for d in docs:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    print("%-42s %5d docs  %6d spans" % (name, len(docs), sum(len(d["spans"]) for d in docs)))


def stable_pick(docs, n):
    """A fixed pseudo-random subset: sort by a hash of the id."""
    return sorted(docs, key=lambda d: hashlib.sha256(d["id"].encode()).hexdigest())[:n]


def main():
    sets = {}
    en, other = gretel("gretel_finance_test", "heldout", 1000, 120)
    sets["gretel_finance_heldout"], sets["gretel_finance_multilingual_heldout"] = en, other
    en, _ = gretel("gretel_finance_train", "dev", 300, 0)
    sets["gretel_finance_dev"] = en
    sets["nemotron_pii_heldout"] = nemotron("nemotron_test", "heldout", 1000)
    sets["nemotron_pii_dev"] = nemotron("nemotron_train", "dev", 300)
    en, other = ai4privacy("ai4privacy_500k_val", "heldout", 1000, 100)
    sets["ai4privacy_500k_heldout"], sets["ai4privacy_500k_multilingual_heldout"] = en, other
    en, _ = ai4privacy("ai4privacy_500k_train", "dev", 300, 0)
    sets["ai4privacy_500k_dev"] = en
    for name, docs in sets.items():
        write(name, docs)

    sample = []
    for name, n in (("gretel_finance_heldout", 150), ("nemotron_pii_heldout", 150), ("ai4privacy_500k_heldout", 150)):
        sample += stable_pick(sets[name], n)
    adv = [json.loads(line) for line in open(os.path.join(OUT, "adversarial_heldout.jsonl"), encoding="utf-8")]
    for d in adv:
        d.setdefault("dataset", "adversarial")
        d.setdefault("lang", "en")
    by_family = {}
    for d in adv:
        by_family.setdefault(d["family"], []).append(d)
    for fam, n in (("names", 90), ("ids", 80), ("obfuscated", 30), ("code", 30), ("tool", 20), ("agent", 15)):
        sample += stable_pick(by_family[fam], n)
    slim = [{"id": d["id"], "dataset": d.get("dataset", "adversarial"), "text": d["text"],
             "spans": [{"start": s["start"], "end": s["end"], "label": s["label"]} for s in d["spans"]]} for d in sample]
    with open(os.path.join(OUT, "heldout_sample.jsonl"), "w", encoding="utf-8") as fh:
        for d in slim:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    print("%-42s %5d docs  %6d spans  %d characters" % ("heldout_sample", len(slim), sum(len(d["spans"]) for d in slim),
                                                        sum(len(d["text"]) for d in slim)))


if __name__ == "__main__":
    main()
