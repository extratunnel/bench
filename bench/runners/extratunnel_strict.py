# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
from ._extratunnel import KIND, VERSION, make

NAME = "ExtraTunnel strict"
NOTES = "Default mode. Fail-closed word rule plus detectors and the on-device name model (auto tier)."
setup, mask, install_mb = make(dict(mode='strict'))
