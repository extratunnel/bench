# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""The fast name model on its own with ALL its PII labels: gravitee-io/bert-small-pii-detection, int8 ONNX. Baseline."""
import os

from ._onnx import HOME_MODELS, TokenClassifier

NAME = "BERT-small PII tagger alone (gravitee)"
VERSION = "gravitee-io/bert-small-pii-detection, model.quant.onnx"
KIND = "open-source PII model (baseline)"
NOTES = "All 25 labels of the model. The same file ExtraTunnel uses as its fast tier (for names only), with no rules around it."
_state = {}
DIR = os.path.join(HOME_MODELS, "fast")


def setup():
    _state["m"] = TokenClassifier(DIR)


def mask(text):
    return _state["m"].mask(text)


def install_mb():
    return round(sum(os.path.getsize(os.path.join(DIR, f)) for f in os.listdir(DIR)) / 1e6, 1)
