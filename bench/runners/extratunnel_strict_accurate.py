# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
from ._extratunnel import KIND, VERSION, make

NAME = "ExtraTunnel strict, accurate tier always"
NOTES = "Accurate name model on every document regardless of the latency budget."
setup, mask, install_mb = make(dict(mode='strict', detector='accurate', detector_max_ms=0))
