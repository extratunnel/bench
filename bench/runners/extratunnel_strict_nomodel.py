# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
from ._extratunnel import KIND, VERSION, make

NAME = "ExtraTunnel strict, name model off"
NOTES = "Ablation: rules and pattern detectors only, as when the model is not installed."
setup, mask, install_mb = make(dict(mode='strict', detector='off'))
