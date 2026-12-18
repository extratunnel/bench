# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""The accurate name model on its own (no rules): dslim/bert-base-NER-uncased, int8 ONNX. Baseline."""
import os

from ._onnx import HOME_MODELS, TokenClassifier

NAME = "BERT-base uncased NER alone"
VERSION = "Xenova/bert-base-NER-uncased, model_quantized.onnx"
KIND = "open-source NER model (baseline)"
NOTES = "CoNLL-03 labels (person, organisation, location, misc). The same file ExtraTunnel uses as its accurate tier, with no rules around it."
_state = {}
DIR = os.path.join(HOME_MODELS, "accurate")


def setup():
    _state["m"] = TokenClassifier(DIR)


def mask(text):
    return _state["m"].mask(text)


def install_mb():
    return round(sum(os.path.getsize(os.path.join(DIR, f)) for f in os.listdir(DIR)) / 1e6, 1)
