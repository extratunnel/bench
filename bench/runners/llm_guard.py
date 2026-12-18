# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""LLM Guard, Anonymize input scanner. NOT RUN on the test machine (see bench/RESULTS.md)."""
NAME = "LLM Guard (Anonymize)"
VERSION = "llm-guard (installed version), default Anonymize configuration"
KIND = "open-source LLM guardrail"
NOTES = "Anonymize(Vault()) defaults; masked ranges recovered by locating each vaulted original in the text."
_state = {}


def setup():
    from llm_guard.input_scanners import Anonymize
    from llm_guard.vault import Vault
    _state["Vault"], _state["Anonymize"] = Vault, Anonymize
    _state["scanner_factory"] = lambda v: Anonymize(v)
    _state["vault"] = Vault()
    _state["scanner"] = Anonymize(_state["vault"])


def mask(text):
    vault = _state["vault"]
    before = len(vault.get())
    _state["scanner"].scan(text)
    spans, pos = [], 0
    for placeholder, original in vault.get()[before:]:
        i = text.find(original, pos)
        if i < 0:
            i = text.find(original)
        if i >= 0:
            spans.append((i, i + len(original), placeholder.strip("[]").rsplit("_", 1)[0]))
            pos = i + len(original)
    return spans
