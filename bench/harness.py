# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Shared pieces of the benchmark: loading documents, scoring masks against gold spans.

A tool's output for a document is a list of character ranges it masked. Scoring:

  leak            a gold private span counts as leaked unless EVERY letter and digit in it is masked
  char recall     share of the letters and digits inside gold spans that are masked
  over-masking    share of tokens that lie outside every gold span and are (partly) masked.
                  Gold labels are not complete (datasets leave some names unlabelled), so this
                  overstates over-masking a little for every tool alike.
"""
from __future__ import annotations

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RESULTS = os.path.join(HERE, "results")
PREDS = os.path.join(RESULTS, "preds")
TOKEN = re.compile(r"\w+")

DATASETS = ["adversarial", "gretel_finance", "nemotron_pii", "ai4privacy_500k", "gretel_finance_multilingual",
            "ai4privacy_500k_multilingual", "industry"]
DIRECT = ("PERSON", "USERNAME", "ORG", "LOCATION", "ADDRESS", "EMAIL", "PHONE", "GOV_ID", "FINANCIAL_ID", "OTHER_ID",
          "SECRET", "NETWORK", "CRYPTO")


def load(dataset, split):
    path = os.path.join(DATA, "%s_%s.jsonl" % (dataset, split))
    docs = []
    if not os.path.exists(path):
        return docs
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            d.setdefault("dataset", dataset)
            docs.append(d)
    return docs


def mask_array(n, spans):
    m = bytearray(n)
    for s in spans:
        a, b = max(0, int(s[0])), min(n, int(s[1]))
        if b > a:
            m[a:b] = b"\x01" * (b - a)
    return m


# Words that say what kind of company something is, or how a person is addressed, not who.
# A tool may leave these readable on purpose ("⟦NAME⟧ Inc.", "Mr. ⟦NAME⟧"), so leaks where
# nothing else stayed visible are also counted separately. Applied to every tool alike.
FORM_WORDS = {"inc", "ltd", "limited", "llc", "llp", "corp", "corporation", "co", "company", "pvt", "private", "plc",
              "gmbh", "sa", "ag", "bv", "nv", "srl", "pty", "incorporated", "the", "of", "and", "&",
              "mr", "mrs", "ms", "miss", "dr", "prof", "sir", "madam", "mx"}


def _only_form_words(text, a, b, m):
    """True when every unmasked token inside the span is a company-form word or a single letter."""
    for t in TOKEN.finditer(text, a, b):
        if m.find(0, t.start(), t.end()) == -1:
            continue                      # fully masked token
        if m.find(1, t.start(), t.end()) != -1:
            return False                  # partly masked: something identifying is showing
        w = t.group().lower()
        if w not in FORM_WORDS and not (len(w) == 1 and w.isalpha()):
            return False
    return True


def score_doc(doc, pred_spans):
    """Per-document counts. Returns (span rows, over-masking counts)."""
    text = doc["text"]
    m = mask_array(len(text), pred_spans)
    gold = bytearray(len(text))
    rows = []
    for s in doc["spans"]:
        a, b = s["start"], s["end"]
        gold[a:b] = b"\x01" * (b - a)
        total = hit = 0
        for i in range(a, b):
            if text[i].isalnum():
                total += 1
                hit += m[i]
        if total:
            leak = hit < total
            rows.append({"cat": s.get("cat", "OTHER"), "label": s["label"], "leak": leak, "chars": total, "masked": hit,
                         "form_only": leak and hit > 0 and _only_form_words(text, a, b, m)})
    non_private = over = 0
    for t in TOKEN.finditer(text):
        a, b = t.span()
        if gold.find(1, a, b) != -1:
            continue
        non_private += 1
        if m.find(1, a, b) != -1:
            over += 1
    return rows, non_private, over


class Agg:
    def __init__(self):
        self.spans = self.leaks = self.chars = self.masked = self.form_only = 0

    def add(self, row):
        self.spans += 1
        self.leaks += row["leak"]
        self.form_only += row.get("form_only", False)
        self.chars += row["chars"]
        self.masked += row["masked"]

    def out(self):
        return {"spans": self.spans, "leaked": self.leaks,
                "leak_rate_pct": round(100.0 * self.leaks / self.spans, 2) if self.spans else None,
                "leak_rate_excl_form_words_pct": round(100.0 * (self.leaks - self.form_only) / self.spans, 2) if self.spans else None,
                "char_recall_pct": round(100.0 * self.masked / self.chars, 2) if self.chars else None}


def score(docs, preds):
    """docs: list of documents; preds: id -> list of [start, end, ...]. Documents without a prediction are skipped."""
    allspans, direct = Agg(), Agg()
    by_cat, by_label, by_sub = {}, {}, {}
    non_private = over = n = chars = 0
    for d in docs:
        if d["id"] not in preds:
            continue
        n += 1
        chars += len(d["text"])
        rows, np_, ov = score_doc(d, preds[d["id"]])
        non_private += np_
        over += ov
        for r in rows:
            allspans.add(r)
            if r["cat"] in DIRECT:
                direct.add(r)
            by_cat.setdefault(r["cat"], Agg()).add(r)
            by_label.setdefault(r["label"], Agg()).add(r)
            if "sub" in d:
                group = r["label"] if d.get("family") in ("names", "tool") else d["sub"]
                key = "%s/%s%s" % (d.get("family", ""), group, "" if d.get("style", "typed") == "typed" else "|" + d["style"])
                by_sub.setdefault(key, Agg()).add(r)
                fam = "%s%s" % (d.get("family", ""), "" if d.get("style", "typed") == "typed" else "|" + d["style"])
                by_sub.setdefault("family:" + fam, Agg()).add(r)
    out = {"docs": n, "chars": chars, "all": allspans.out(), "direct_identifiers": direct.out(),
           "over_masking_pct": round(100.0 * over / non_private, 2) if non_private else None,
           "non_private_tokens": non_private,
           "by_category": {k: v.out() for k, v in sorted(by_cat.items())},
           "by_label": {k: v.out() for k, v in sorted(by_label.items())}}
    if by_sub:
        out["by_adversarial_group"] = {k: v.out() for k, v in sorted(by_sub.items())}
    return out


def read_preds(tool, dataset, split):
    path = os.path.join(PREDS, tool, "%s_%s.jsonl" % (dataset, split))
    preds, ms = {}, {}
    if not os.path.exists(path):
        return None, None
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            preds[r["id"]] = r["spans"]
            ms[r["id"]] = r.get("ms")
    return preds, ms
