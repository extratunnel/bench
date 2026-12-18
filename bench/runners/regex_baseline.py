# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""A plain regular-expression baseline: what a team writes in an afternoon. Email, phone, card, SSN, IBAN, IP,
common API key shapes. No validators, no names."""
import re

NAME = "Regex baseline"
VERSION = "bench/runners/regex_baseline.py"
KIND = "baseline (hand-written regexes)"
NOTES = "Eight common patterns, no checksums and no name detection. The floor any product should beat."
RX = [("EMAIL", r"[\w.+-]+@[\w-]+\.[\w.-]+"), ("PHONE", r"\+?\d[\d\s().-]{7,}\d"), ("CARD", r"\b(?:\d[ -]?){13,19}\b"),
      ("SSN", r"\b\d{3}-\d{2}-\d{4}\b"), ("IBAN", r"\b[A-Z]{2}\d{2}[A-Z0-9 ]{11,30}\b"), ("IP", r"\b\d{1,3}(?:\.\d{1,3}){3}\b"),
      ("KEY", r"\b(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{10,}|\bsk-[A-Za-z0-9_-]{20,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}"),
      ("URL", r"https?://\S+")]
_C = [(n, re.compile(p)) for n, p in RX]


def setup():
    pass


def mask(text):
    return [(m.start(), m.end(), n) for n, c in _C for m in c.finditer(text)]


def install_mb():
    return 0.0
