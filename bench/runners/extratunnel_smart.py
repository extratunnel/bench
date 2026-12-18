# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
from ._extratunnel import KIND, VERSION, make

NAME = "ExtraTunnel smart"
NOTES = "Mode for code and agent traffic: detectors, name lists and the name model; unknown tokens pass."
setup, mask, install_mb = make(dict(mode='smart'))
