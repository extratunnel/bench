# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Shared code for the ExtraTunnel runners (product engine in app/)."""
import os
import sys

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "app")
sys.path.insert(0, APP)

from extratunnel.engine.sealer import Policy, Sealer     # noqa: E402

KIND = "privacy tunnel (this project)"
VERSION = "engine in app/ (working tree, Nov 2026)"


def make(policy_kwargs):
    state = {}

    def setup():
        s = Sealer(Policy(**policy_kwargs))
        s.seal("Warm up: ask mark rose at blue star about the loan.")
        state["ok"] = True

    def mask(text):
        r = Sealer(Policy(**policy_kwargs)).seal(text)      # a fresh vault per document
        return [(a, b, h.rsplit("_", 1)[0]) for a, b, h in r.spans]

    def install_mb():
        total = 0
        root = os.path.join(APP, "extratunnel")
        for sub in ("engine", "data"):
            for base, _, files in os.walk(os.path.join(root, sub)):
                if "__pycache__" in base:
                    continue
                total += sum(os.path.getsize(os.path.join(base, f)) for f in files)
        models = os.path.join(os.path.expanduser("~"), ".extratunnel", "models")
        if policy_kwargs.get("detector") != "off":
            for base, _, files in os.walk(models):
                total += sum(os.path.getsize(os.path.join(base, f)) for f in files)
        return round(total / 1e6, 1)

    return setup, mask, install_mb
