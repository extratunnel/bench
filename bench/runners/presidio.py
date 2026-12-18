# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Microsoft Presidio analyzer with its default recognisers.
    PRESIDIO_SPACY_MODEL=en_core_web_md bench/.venv/bin/python bench/run_tool.py --tool presidio
Presidio's default spaCy model is en_core_web_lg (about 400 MB). On the test machine the smaller
en_core_web_md was used because of disk space; say so wherever the numbers are quoted."""
NAME = "Microsoft Presidio"
VERSION = "presidio-analyzer (installed version), spaCy model from PRESIDIO_SPACY_MODEL or en_core_web_lg"
KIND = "open-source PII detector"
NOTES = ("AnalyzerEngine defaults, language en, every entity type, no score threshold, with Presidio's default spaCy model "
         "en_core_web_lg (re-run 15 Dec 2026; the November run used en_core_web_md for lack of disk).")
_state = {}


def setup():
    import os

    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    model = os.environ.get("PRESIDIO_SPACY_MODEL", "en_core_web_lg")
    provider = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": model}]})
    _state["a"] = AnalyzerEngine(nlp_engine=provider.create_engine(), supported_languages=["en"])
    global VERSION
    from importlib.metadata import version
    VERSION = "presidio-analyzer %s, spaCy model %s" % (version("presidio-analyzer"), model)


def mask(text):
    return [(r.start, r.end, r.entity_type) for r in _state["a"].analyze(text=text, language="en")]
