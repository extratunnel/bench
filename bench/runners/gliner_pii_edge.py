# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""GLiNER PII model (knowledgator/gliner-pii-edge-v1.0, Apache-2.0), int8 ONNX export, with the label
list from its model card and the card's example threshold of 0.3."""
import os

from ._onnx import CACHE, Gliner

NAME = "GLiNER PII edge (knowledgator)"
VERSION = "knowledgator/gliner-pii-edge-v1.0, onnx/model_quint8.onnx"
KIND = "open-source PII model (zero-shot NER)"
NOTES = ("Run from the published ONNX export with our own 80-line decoder, not through the gliner Python package "
         "(which needs PyTorch and did not fit on the test machine). Labels and threshold from the model card.")
LABELS = ["name", "first name", "last name", "dob", "email address", "phone number", "ip address", "url", "location address",
          "location street", "location city", "location state", "location country", "location zip", "account number",
          "bank account", "routing number", "credit card", "credit card expiration", "cvv", "ssn", "money",
          "passport number", "driver license", "username", "password", "organization", "date", "healthcare number",
          "vehicle id", "api key", "tax id"]
_state = {}
DIR = os.path.join(CACHE, "knowledgator", "gliner-pii-edge-v1.0")


def setup():
    _state["m"] = Gliner(DIR, "onnx/model_quint8.onnx", LABELS, threshold=0.3)


def mask(text):
    return _state["m"].mask(text)


def install_mb():
    return round(sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(DIR) for f in fs) / 1e6, 1)
