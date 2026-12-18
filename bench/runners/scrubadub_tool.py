# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""scrubadub with its default detectors. NOT RUN on the test machine (see bench/RESULTS.md)."""
NAME = "scrubadub"
VERSION = "scrubadub (installed version), default detectors"
KIND = "open-source PII scrubber"
NOTES = "Scrubber() defaults, locale en_US."
_state = {}


def setup():
    import scrubadub
    _state["s"] = scrubadub.Scrubber()
    global VERSION
    VERSION = "scrubadub %s" % scrubadub.__version__


def mask(text):
    return [(f.beg, f.end, f.type) for f in _state["s"].iter_filth(text)]
